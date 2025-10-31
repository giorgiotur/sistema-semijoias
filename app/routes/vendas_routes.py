# ============================================================
# 🧾 VENDAS ROUTES — Controle de vendas e pagamentos
# ============================================================
from fastapi import APIRouter, Depends, HTTPException, requests, status
from sqlalchemy.orm import Session
from decimal import Decimal
from app.database import get_db
from app.models import Venda, Cliente, Produto, ItemVenda, Empresa, Usuario
from app.auth.dependencies import get_current_user
from app.utils.gerar_codigo_interno import gerar_numero_venda
from app.utils.integracao_asaas import criar_pagamento_asaas as asaas_criar_pagamento
from app.utils.integracao_clicksign import gerar_promissoria_clicksign

# ============================================================
# ⚙️ Configuração do router
# ============================================================
router = APIRouter(prefix="/api/vendas", tags=["Vendas"])


# ============================================================
# 🧩 Função utilitária — Normalização de tipo_pagamento
# ============================================================
def normalizar_tipo_pagamento(payload: dict) -> dict:
  
    tipo_pagamento = (payload.get("tipo_pagamento") or "").strip().lower()

    # 1️⃣ Converte avista_pix e avista_dinheiro
    if tipo_pagamento in ("avista_pix", "avista_dinheiro"):
        payload["tipo_pagamento"] = "avista"
        payload["tipo_entrada"] = "pix" if "pix" in tipo_pagamento else "dinheiro"
        return payload

    # 2️⃣ Mapeia alias para os tipos Asaas
    map_tipos = {
        "boleto": "boleto_asaas",
        "cartao": "cartao_asaas",
        "pix": "pix_asaas",
    }
    if tipo_pagamento in map_tipos:
        payload["tipo_pagamento"] = map_tipos[tipo_pagamento]

    # 3️⃣ Se vier vazio, define padrão como "avista"
    if not payload.get("tipo_pagamento"):
        payload["tipo_pagamento"] = "avista"

    return payload

# ============================================================
# 🧾 POST /api/vendas/ — criar nova venda
# ============================================================
@router.post("/", status_code=status.HTTP_201_CREATED)
def criar_venda(
    payload: dict,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    """
    Novo fluxo:
      • Cria venda inicialmente como 'pendente_pagamento'
      • Cobrança depende do tipo:
          - À vista (PIX/DINHEIRO): BLOQUEANTE (só conclui se der certo)
          - Boleto/Cartão: NÃO bloqueante (se falhar, mantém pendente)
      • Baixa estoque:
          - À vista: após gerar cobrança (pix) ou confirmar dinheiro
          - Boleto/Cartão: somente se link/cobrança for criada com sucesso
      • Promissória: só após etapa de cobrança (quando houver)
    """
    # 🔐 Autenticação & multiempresa
    if not usuario:
        raise HTTPException(status_code=401, detail="Usuário não autenticado.")
    empresa_id_payload = payload.get("empresa_id")
    if usuario.perfil.lower() != "master":
        if not usuario.empresa_id:
            raise HTTPException(status_code=403, detail="Usuário sem empresa vinculada.")
        if empresa_id_payload and usuario.empresa_id != empresa_id_payload:
            raise HTTPException(status_code=403, detail="Acesso negado para esta empresa.")

    # 🔧 Normalização de tipos
    payload = normalizar_tipo_pagamento(payload)

    # 🔎 Entidades base
    empresa = db.get(Empresa, payload.get("empresa_id"))
    cliente = db.get(Cliente, payload.get("cliente_id"))
    if not empresa or not cliente:
        raise HTTPException(status_code=400, detail="Empresa ou cliente inválido.")

    # 🪪 Garante cus_id no Asaas (CPF limpo válido)
    if not getattr(cliente, "cus_id", None):
        from app.utils.integracao_asaas import criar_cliente_asaas
        import re
        cpf_limpo = re.sub(r"\D", "", getattr(cliente, "cpf", "") or "")
        if not cpf_limpo or len(cpf_limpo) != 11:
            raise HTTPException(status_code=400, detail="CPF do cliente ausente/ inválido para cobrança Asaas.")
        cliente.cpf = cpf_limpo
        db.add(cliente); db.commit()
        try:
            r = criar_cliente_asaas(cliente)
            if r and r.get("id"):
                cliente.cus_id = r["id"]
                db.add(cliente); db.commit()
        except Exception as e:
            print(f"⚠️ Erro ao criar cliente no Asaas: {e}")

    # 🧾 Itens & valores
    itens_payload = payload.get("itens", [])
    if not itens_payload:
        raise HTTPException(status_code=400, detail="Nenhum item informado.")

    valor_bruto_front = Decimal(str(payload.get("valor_bruto") or 0))
    desconto_valor_front = Decimal(str(payload.get("desconto_valor") or 0))
    desconto_percentual_front = Decimal(str(payload.get("desconto_percentual") or 0))
    valor_liquido_front = payload.get("valor_liquido")
    valor_liquido_calc = (
        valor_bruto_front - desconto_valor_front
        if not valor_liquido_front or Decimal(str(valor_liquido_front)) <= 0
        else Decimal(str(valor_liquido_front))
    )
    if valor_liquido_calc < 0:
        valor_liquido_calc = Decimal("0.00")

    numero_venda = gerar_numero_venda(db, empresa_id=usuario.empresa_id or empresa.id)

    # 🏷️ Sinalizadores de comportamento
    tipo_pgto = (payload.get("tipo_pagamento") or "").lower()
    tipo_entrada = (payload.get("tipo_entrada") or "").lower() if payload.get("tipo_entrada") else None
    valor_entrada_num = float(payload.get("valor_entrada") or 0)

    is_avista_pix = (tipo_pgto == "avista" and tipo_entrada == "pix")
    is_avista_dinheiro = (tipo_pgto == "avista" and tipo_entrada == "dinheiro")
    is_boleto = (tipo_pgto == "boleto_asaas")
    is_cartao = (tipo_pgto == "cartao_asaas")
    is_permuta = (tipo_pgto == "permuta")

    is_bloqueante = is_avista_pix or is_avista_dinheiro  # só à vista bloqueia o fluxo

    # 🧱 Monta objeto Venda (status inicial = pendente_pagamento)
    venda = Venda(
        numero_venda=numero_venda,
        empresa_id=empresa.id,
        cliente_id=cliente.id,
        usuario_id=usuario.id,
        tipo_pagamento=tipo_pgto or "avista",
        tipo_entrada=tipo_entrada,
        valor_entrada=Decimal(str(valor_entrada_num or 0)),
        valor_bruto=valor_bruto_front,
        desconto_valor=desconto_valor_front,
        desconto_percentual=desconto_percentual_front,
        valor_liquido=valor_liquido_calc,
        observacoes=payload.get("observacoes"),
        gerar_promissoria=payload.get("gerar_promissoria", False),
        status="pendente_pagamento",
    )

    # 🔢 Itens (sem baixa ainda)
    valor_total_calc = Decimal("0.00")
    for item_data in itens_payload:
        produto = db.get(Produto, item_data["produto_id"])
        if not produto:
            raise HTTPException(status_code=400, detail=f"Produto ID {item_data['produto_id']} não encontrado.")
        qtd = int(item_data.get("quantidade", 1))
        valor_unit = Decimal(str(item_data.get("valor_unitario", produto.preco_venda or 0)))
        subtotal = qtd * valor_unit
        venda.itens.append(ItemVenda(
            produto_id=produto.id,
            nome_produto=produto.nome,
            quantidade=qtd,
            valor_unitario=valor_unit,
            subtotal=subtotal,
        ))
        valor_total_calc += subtotal

    if not valor_bruto_front:
        venda.valor_bruto = valor_total_calc
    if not valor_liquido_front or Decimal(str(valor_liquido_front)) <= 0:
        venda.valor_liquido = valor_total_calc - venda.desconto_valor

    # 🧮 Parcelamento (mantém compatibilidade vinda do front)
    parcelas_front = payload.get("parcelas")
    if parcelas_front:
        try:
            venda.parcelas_count = int(parcelas_front)
            if venda.parcelas_count > 1 and venda.valor_liquido:
                venda.valor_parcela = float(venda.valor_liquido) / venda.parcelas_count
        except Exception as e:
            print(f"⚠️ Erro ao registrar parcelamento: {e}")

    # 🧾 Persistência inicial (gera ID / número visível no Asaas)
    db.add(venda); db.commit(); db.refresh(venda)

    # 🔗 Links auxiliares
    link_pix_entrada: str | None = None
    link_saldo: str | None = None

    # ======================================================
    # 🧠 FASE DE COBRANÇA (condicional por tipo)
    # ======================================================
    try:
        # 1) À VISTA — DINHEIRO (bloqueante, sem Asaas)
        if is_avista_dinheiro:
            # Considera pago no ato: status final = 'aguardando_pagamento' ou 'pago'
            venda.status = "aguardando_pagamento"
            db.add(venda); db.commit(); db.refresh(venda)
            # ↓ Baixa de estoque imediata (conclui a venda à vista)
            _baixar_estoque_pos_venda(db, venda, empresa_id=empresa.id, usuario_id=usuario.id)
            db.commit()
            mensagem_fluxo = "Venda à vista em dinheiro registrada com sucesso."

        # 2) À VISTA — PIX (bloqueante: precisa gerar cobrança com link/QR)
        elif is_avista_pix:
            print("💠 Gerando PIX à vista (total) via Asaas...")
            resultado_pix = asaas_criar_pagamento(
                cliente=cliente,
                venda=venda,
                tipo_pagamento="pix_asaas",
                valor_customizado=float(venda.valor_liquido or 0),
                entrada=False,
            )
            if not resultado_pix or resultado_pix.get("erro"):
                # BLOQUEANTE → desfaz venda
                raise HTTPException(status_code=502, detail=f"Falha ao gerar PIX à vista: {resultado_pix}")

            # Salva dados do PIX
            venda.asaas_payment_id = resultado_pix.get("id_pagamento")
            venda.asaas_qr_code = resultado_pix.get("qr_code")
            venda.asaas_qr_code_img = resultado_pix.get("qr_code_img")
            venda.asaas_invoice_url = (
                resultado_pix.get("invoiceUrl")
                or resultado_pix.get("invoice_url")
                or resultado_pix.get("link")
            )
            venda.status = "aguardando_pagamento"
            db.add(venda); db.commit(); db.refresh(venda)
            link_saldo = venda.asaas_invoice_url

            # ↓ Baixa de estoque após gerar cobrança
            _baixar_estoque_pos_venda(db, venda, empresa_id=empresa.id, usuario_id=usuario.id)
            db.commit()
            mensagem_fluxo = "PIX à vista gerado com sucesso."

        # 3) BOLETO — não bloqueante (se falhar, mantém pendente)
        elif is_boleto:
            print("💠 Gerando BOLETO Asaas para a venda ...")
            resultado_bol = asaas_criar_pagamento(
                cliente=cliente,
                venda=venda,
                tipo_pagamento="boleto_asaas",
                valor_customizado=float(venda.valor_liquido or 0),
            )
            if resultado_bol and not resultado_bol.get("erro"):
                venda.asaas_payment_id = resultado_bol.get("id_pagamento")
                venda.asaas_invoice_url = (
                    resultado_bol.get("invoiceUrl")
                    or resultado_bol.get("invoice_url")
                    or resultado_bol.get("link")
                )
                venda.status = "aguardando_pagamento"
                db.add(venda); db.commit(); db.refresh(venda)
                link_saldo = venda.asaas_invoice_url

                # ↓ Baixa estoque pois a cobrança (link) foi emitida
                _baixar_estoque_pos_venda(db, venda, empresa_id=empresa.id, usuario_id=usuario.id)
                db.commit()
                mensagem_fluxo = "Boleto gerado. Aguardando pagamento."
            else:
                # Falha → mantém pendente, sem baixar estoque
                mensagem_fluxo = "Falha ao gerar boleto; venda mantida como pendente."

        # 4) CARTÃO — PaymentLink (não bloqueante)
        elif is_cartao:
            try:
                from app.utils.integracao_asaas import criar_pagamento_asaas_cartao_link
                resultado_link = criar_pagamento_asaas_cartao_link(
                    db=db,
                    cliente=cliente,
                    venda=venda,
                    valor_override=float(venda.valor_liquido or 0)
                )
            except Exception as e:
                resultado_link = {"erro": True, "mensagem": str(e)}

            if resultado_link and not resultado_link.get("erro"):
                venda.asaas_payment_link_id = resultado_link.get("id_pagamento")
                venda.asaas_invoice_url = resultado_link.get("checkout_url")
                venda.status = "aguardando_pagamento"
                db.add(venda); db.commit(); db.refresh(venda)
                link_saldo = venda.asaas_invoice_url

                # ↓ Baixa estoque pois o link foi emitido
                _baixar_estoque_pos_venda(db, venda, empresa_id=empresa.id, usuario_id=usuario.id)
                db.commit()
                mensagem_fluxo = "Link de cartão gerado. Aguardando pagamento."
            else:
                mensagem_fluxo = "Falha ao gerar link de cartão; venda mantida como pendente."

        # 5) PERMUTA (sem Asaas) — não bloqueante
        elif is_permuta:
            venda.status = "aguardando_pagamento"
            db.add(venda); db.commit(); db.refresh(venda)
            # ↓ Baixa estoque (troca/permuta efetiva a saída do produto)
            _baixar_estoque_pos_venda(db, venda, empresa_id=empresa.id, usuario_id=usuario.id)
            db.commit()
            mensagem_fluxo = "Permuta registrada. Aguardando acerto."

        # 6) Outros tipos (fallback)
        else:
            mensagem_fluxo = "Venda registrada. Defina a forma de cobrança."
            # Mantém pendente até gerar uma cobrança

    except HTTPException:
        # Para cenários bloqueantes (ex.: PIX à vista falhou) → desfaz a venda
        db.rollback()
        try:
            # Remove venda criada (soft) para não deixar sujeira
            venda_db = db.get(Venda, venda.id)
            if venda_db:
                db.delete(venda_db); db.commit()
        except Exception as e:
            print(f"⚠️ Falha ao limpar venda após erro bloqueante: {e}")
        raise
    except Exception as e:
        db.rollback()
        print(f"❌ Erro inesperado na etapa de cobrança: {e}")
        raise HTTPException(status_code=500, detail="Erro ao processar cobrança.")

    # ======================================================
    # 🧾 PROMISSÓRIA (após etapa de cobrança, quando desejado)
    # ======================================================
    try:
        if payload.get("gerar_promissoria") or getattr(venda, "gerar_promissoria", False):
            resultado_clicksign = gerar_promissoria_clicksign(venda, cliente, db=db)
            if resultado_clicksign and resultado_clicksign.get("status") not in ("erro", "erro_http"):
                venda.promissoria_pdf_path = resultado_clicksign.get("pdf_path")
                venda.clicksign_document_id = resultado_clicksign.get("document_id")
                venda.promissoria_assinatura_url = resultado_clicksign.get("assinatura_url")
                venda.promissoria_status = resultado_clicksign.get("status", "enviado")
            else:
                venda.promissoria_status = "erro_envio"
        db.add(venda); db.commit(); db.refresh(venda)
    except Exception as e:
        print(f"⚠️ Erro ao gerar promissória: {e}")
        venda.promissoria_status = "erro_execucao"
        db.add(venda); db.commit(); db.refresh(venda)

    # 🔗 Consolida retorno (URL universal de pagamento como referência principal)
    asaas_link_principal = link_saldo or venda.asaas_invoice_url

    return {
        "id": venda.id,
        "numero_venda": venda.numero_venda,
        "cliente_id": venda.cliente_id,
        "empresa_id": venda.empresa_id,
        "valor_total": float(venda.valor_liquido or 0),
        "valor_liquido": float(venda.valor_liquido or 0),
        "tipo_pagamento": venda.tipo_pagamento,
        "tipo_entrada": venda.tipo_entrada,
        "valor_entrada": float(venda.valor_entrada or 0),
        "status": venda.status,  # 'pendente_pagamento' | 'aguardando_pagamento'
        "asaas_payment_id": getattr(venda, "asaas_payment_id", None),
        "asaas_payment_link_id": getattr(venda, "asaas_payment_link_id", None),
        "pagamento_url": asaas_link_principal,   # ✅ referência universal (sandbox-friendly)
        "links": {
            "pix_entrada": None,                  # reservado p/ futura entrada parcial
            "saldo": link_saldo or None,
            "principal": asaas_link_principal,
        },
        "assinatura_url": getattr(venda, "promissoria_assinatura_url", None),
        "mensagem": mensagem_fluxo,
        "status_retorno": "sucesso",
    }


# ======================================================
# 🔧 Helper interno — baixa de estoque pós-cobrança
# ======================================================
def _baixar_estoque_pos_venda(db: Session, venda: Venda, *, empresa_id: int, usuario_id: int) -> None:
    """
    Gera saídas de estoque para todos os itens da venda.
    Lança HTTPException 400/500 em caso de saldo insuficiente ou erro.
    """
    from app import models
    for item in venda.itens:
        produto = db.get(models.Produto, item.produto_id)
        if not produto:
            raise HTTPException(status_code=400, detail=f"Produto ID {item.produto_id} não encontrado.")

        estoque_registro = (
            db.query(models.Estoque)
            .filter(models.Estoque.produto_id == produto.id, models.Estoque.empresa_id == empresa_id)
            .first()
        )
        if not estoque_registro:
            raise HTTPException(status_code=404, detail=f"Estoque não encontrado para o produto {produto.nome}.")
        if estoque_registro.quantidade_atual < item.quantidade:
            raise HTTPException(status_code=400, detail=f"Estoque insuficiente para '{produto.nome}'.")

        antes = estoque_registro.quantidade_atual
        estoque_registro.quantidade_atual = antes - item.quantidade

        mov = models.MovimentacaoEstoque(
            produto_id=produto.id,
            tipo="saida",
            quantidade=item.quantidade,
            motivo=f"Venda Nº {venda.numero_venda}",
            estoque_antes=antes,
            estoque_depois=estoque_registro.quantidade_atual,
            empresa_id=empresa_id,
            usuario_id=usuario_id,
        )
        # Persistências
        produto.estoque_atual = estoque_registro.quantidade_atual
        db.add(mov); db.add(estoque_registro); db.add(produto)



# ============================================================
# 📄 POST /api/vendas/{id}/promissoria — gerar promissória Clicksign
# ============================================================

@router.post("/{venda_id}/promissoria", status_code=status.HTTP_201_CREATED)
def gerar_promissoria(
    venda_id: int,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    """
    Gera uma promissória digital via Clicksign para a venda informada.
    """
    venda = db.get(Venda, venda_id)
    if not venda:
        raise HTTPException(status_code=404, detail="Venda não encontrada.")

    # 🔐 Valida permissão multiempresa
    if usuario.perfil.lower() != "master" and usuario.empresa_id != venda.empresa_id:
        raise HTTPException(status_code=403, detail="Acesso negado a esta venda.")

    cliente = db.get(Cliente, venda.cliente_id)
    try:
        resultado = gerar_promissoria_clicksign(venda, cliente, db=db)
        print(f"🧾 Promissória gerada com sucesso via Clicksign para {venda.numero_venda}")
        return resultado
    except Exception as e:
        print(f"❌ Erro ao gerar promissória: {e}")
        raise HTTPException(status_code=500, detail=f"Erro ao gerar promissória: {e}")


# ============================================================
# 🔁 ATUALIZAR COBRANÇA ASAAS (Pix / Boleto / Cartão Checkout)
# ============================================================
@router.get("/{venda_id}/atualizar-asaas")
def atualizar_dados_pagamento_asaas(
    venda_id: int,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    """
    Atualiza os dados da cobrança Asaas para a venda informada.
    Agora cobre:
      - PIX / BOLETO via /payments
      - Cartão (Checkout PaymentLink) via /paymentLinks
    """
    import requests
    from app.models import Venda
    from app.config import ASAAS_API_KEY, ASAAS_API_BASE

    venda = db.get(Venda, venda_id)
    if not venda:
        raise HTTPException(status_code=404, detail="Venda não encontrada.")

    # 🔐 Multiempresa — valida acesso
    if usuario.perfil.lower() != "master" and usuario.empresa_id != venda.empresa_id:
        raise HTTPException(status_code=403, detail="Acesso negado a esta venda.")

    # ------------------------------------------------------------
    # 1️⃣ Verifica o tipo de pagamento e ID correspondente
    # ------------------------------------------------------------
    tipo_pgto = venda.tipo_pagamento
    payment_id = venda.asaas_payment_id
    link_id = getattr(venda, "asaas_payment_link_id", None)

    if not (payment_id or link_id):
        raise HTTPException(
            status_code=400,
            detail="Venda não possui cobrança Asaas vinculada (nem payment_id nem link_id).",
        )

    headers = {
        "accept": "application/json",
        "content-type": "application/json",
        "access_token": ASAAS_API_KEY,
    }

    dados = {}
    try:
        # ------------------------------------------------------------
        # 2️⃣ Cartão (Checkout PaymentLink)
        # ------------------------------------------------------------
        if tipo_pgto == "cartao_asaas" and link_id:
            url = f"{ASAAS_API_BASE}/paymentLinks/{link_id}"
            resp = requests.get(url, headers=headers, timeout=10)
            if resp.status_code == 200:
                dados = resp.json()
                venda.asaas_invoice_url = dados.get("url")
                venda.status_pagamento = dados.get("status", "PENDING")
                db.add(venda)
                db.commit()
                db.refresh(venda)
            else:
                print(f"⚠️ Erro ao atualizar PaymentLink Asaas: {resp.text}")

        # ------------------------------------------------------------
        # 3️⃣ PIX / BOLETO tradicionais
        # ------------------------------------------------------------
        elif tipo_pgto in ["pix_asaas", "boleto_asaas"] and payment_id:
            url = f"{ASAAS_API_BASE}/payments/{payment_id}"
            resp = requests.get(url, headers=headers, timeout=10)
            if resp.status_code == 200:
                dados = resp.json()
                venda.asaas_invoice_url = dados.get("invoiceUrl") or venda.asaas_invoice_url
                venda.asaas_qr_code_url = dados.get("pixQrCode") or venda.asaas_qr_code_url
                venda.status_pagamento = dados.get("status", "PENDING")
                db.add(venda)
                db.commit()
                db.refresh(venda)
            else:
                print(f"⚠️ Erro ao atualizar pagamento Asaas: {resp.text}")

        # ------------------------------------------------------------
        # 4️⃣ Tipos não integráveis (permuta / dinheiro)
        # ------------------------------------------------------------
        else:
            return {"mensagem": "Tipo de pagamento não requer atualização no Asaas."}

    except Exception as e:
        print(f"❌ Erro ao consultar o Asaas: {e}")
        raise HTTPException(status_code=500, detail="Falha na comunicação com o Asaas.")

    # ------------------------------------------------------------
    # 5️⃣ Retorno final padronizado
    # ------------------------------------------------------------
    return {
        "mensagem": "Cobrança Asaas atualizada com sucesso!",
        "tipo_pagamento": tipo_pgto,
        "asaas_payment_id": venda.asaas_payment_id,
        "asaas_payment_link_id": getattr(venda, "asaas_payment_link_id", None),
        "asaas_invoice_url": venda.asaas_invoice_url,
        "asaas_qr_code_url": venda.asaas_qr_code_url,
        "status_pagamento": venda.status_pagamento,
        "dados_brutos": dados,  # opcional para debug
    }

