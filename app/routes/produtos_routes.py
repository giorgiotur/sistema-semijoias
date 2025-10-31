# ============================================================
# 🛍️ ROTAS DE PRODUTOS — VERSÃO FINAL (corrigida e comentada)
# ============================================================
from math import ceil
import os
import uuid
from datetime import datetime
from typing import List, Optional

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
    status,
    Form,
    File,
    UploadFile,
)
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from fastapi.templating import Jinja2Templates
from app import models, schemas
from app.database import get_db
from app.auth.dependencies import get_current_user, get_current_user_optional
from app.utils.permissoes import verificar_permissao, PERFIS_AUTORIZADOS
from app.utils.gerar_codigo_interno import gerar_codigo_interno

# ============================================================
# 🔧 CONFIGURAÇÕES GERAIS
# ============================================================
router = APIRouter(prefix="/api/produtos", tags=["Produtos"])
templates = Jinja2Templates(directory="app/templates")

UPLOAD_DIR = "app/static/uploads/produtos"


# ============================================================
# 📥 CRIAR PRODUTO — com suporte a upload de imagem
# ============================================================
@router.post("/", response_model=schemas.ProdutoResponse, status_code=status.HTTP_201_CREATED)
async def criar_produto(
    nome: str = Form(...),
    categoria: str = Form(...),
    preco_venda: float = Form(...),
    parcelas_sem_juros: int = Form(1),  # 💳 novo campo vindo do formulário
    estoque_atual: int = Form(...),
    fornecedor_id: Optional[str] = Form(None),  # aceita string vazia
    codigo_barras: Optional[str] = Form(None),
    descricao: Optional[str] = Form(None),
    foto_produto: Optional[UploadFile] = File(None),
    db: Session = Depends(get_db),
    usuario=Depends(get_current_user_optional),
):
    """Cria um novo produto com suporte a upload de imagem."""
    verificar_permissao(usuario, PERFIS_AUTORIZADOS)
    empresa_id = usuario.empresa_id

    # 🚫 Verifica duplicidade de código de barras
    if codigo_barras:
        produto_existente = (
            db.query(models.Produto)
            .filter(
                models.Produto.codigo_barras == codigo_barras,
                models.Produto.empresa_id == empresa_id,
            )
            .first()
        )
        if produto_existente:
            raise HTTPException(
                status_code=400,
                detail="Já existe um produto cadastrado com esse código de barras.",
            )

    # 🖼️ Salvar imagem (se enviada)
    imagem_url = None
    if foto_produto:
        try:
            os.makedirs(UPLOAD_DIR, exist_ok=True)
            ext = os.path.splitext(foto_produto.filename)[1]
            nome_arquivo = f"{uuid.uuid4().hex}{ext}"
            caminho_arquivo = os.path.join(UPLOAD_DIR, nome_arquivo)
            with open(caminho_arquivo, "wb") as buffer:
                buffer.write(await foto_produto.read())
            imagem_url = f"/static/uploads/produtos/{nome_arquivo}"

        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Erro ao salvar imagem: {str(e)}")

    # 🆕 Gera código interno sequencial por empresa
    try:
        codigo_interno = gerar_codigo_interno(db, empresa_id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Falha ao gerar código interno: {str(e)}")

    # 🧩 Sanitiza o fornecedor_id
    fornecedor_id = int(fornecedor_id) if fornecedor_id and str(fornecedor_id).isdigit() else None

    # 🆕 Cria o produto
    produto = models.Produto(
        nome=nome,
        descricao=descricao,
        categoria=categoria,
        codigo_barras=codigo_barras or None,
        preco_venda=preco_venda,
        parcelas_sem_juros=int(parcelas_sem_juros or 1),  # 💳 já define no momento da criação
        estoque_atual=estoque_atual,
        imagem_url=imagem_url,
        fornecedor_id=fornecedor_id,
        empresa_id=empresa_id,
        codigo_interno=codigo_interno,
    )

    # 💳 Calcula parcelamento automaticamente (igual ao PUT)
    if produto.parcelas_sem_juros == 1:
        produto.a_vista = True
        produto.valor_parcela = produto.preco_venda
        produto.texto_parcelamento = f"À vista R$ {produto.preco_venda:.2f}"
    else:
        produto.a_vista = False
        produto.valor_parcela = round(produto.preco_venda / produto.parcelas_sem_juros, 2)
        produto.texto_parcelamento = (
            f"{produto.parcelas_sem_juros}x de R$ {produto.valor_parcela:.2f} sem juros"
        )

    # 🧷 Commit com tratamento de integridade
    try:
        db.add(produto)
        db.commit()
        db.refresh(produto)
    except IntegrityError as e:
        db.rollback()
        texto = str(e.orig).lower() if e.orig else ""
        msg = "Erro ao salvar produto."
        if "codigo_interno" in texto:
            msg = "Falha ao gerar código interno. Tente novamente."
        elif "codigo_barras" in texto:
            msg = "Já existe um produto com este código de barras."
        raise HTTPException(status_code=400, detail=msg)

    # ======================================================
    # 📦 ETAPA 4 — Integração de Estoque e Movimentação Inicial
    # ======================================================

    # 📦 ETAPA 1 — Cria registro de estoque vinculado ao produto
    try:
        estoque_inicial = models.Estoque(
            produto_id=produto.id,
            quantidade_atual=produto.estoque_atual,
            quantidade_minima=0,
            empresa_id=produto.empresa_id,
        )
        db.add(estoque_inicial)
        db.commit()
        db.refresh(estoque_inicial)

    except Exception as e:
        db.rollback()
        # Se falhar ao criar estoque, remove o produto recém-criado
        db.delete(produto)
        db.commit()
        raise HTTPException(status_code=500, detail=f"Erro ao criar registro de estoque: {e}")

    # 🔁 ETAPA 2 — Cria movimentação inicial de entrada
    try:
        if produto.estoque_atual > 0:
            movimentacao_inicial = models.MovimentacaoEstoque(
                produto_id=produto.id,
                tipo="entrada",
                quantidade=produto.estoque_atual,
                motivo="Entrada inicial de estoque",
                estoque_antes=0,
                estoque_depois=produto.estoque_atual,
                empresa_id=produto.empresa_id,
                usuario_id=getattr(usuario, "id", None),
            )
            db.add(movimentacao_inicial)
            db.commit()
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Erro ao registrar movimentação inicial: {e}")

    # ✅ ETAPA 3 — Commit final e sincronização
    db.refresh(produto)

    # ✅ Adiciona nome do fornecedor ao retorno
    fornecedor_nome = None
    if produto.fornecedor_id:
        fornecedor_nome = (
            db.query(models.Fornecedor.nome_fantasia)
            .filter(models.Fornecedor.id == produto.fornecedor_id)
            .scalar()
        )

    # 🧾 Monta retorno
    produto_dict = schemas.ProdutoOut.model_validate(produto).model_dump()
    produto_dict["fornecedor_nome"] = fornecedor_nome or "-"
    if produto_dict.get("imagem_url") and not produto_dict["imagem_url"].startswith("/static/"):
        produto_dict["imagem_url"] = f"/static/uploads/produtos/{produto_dict['imagem_url']}"
    
    # 🧾 Log de auditoria — criação
    registrar_auditoria_produto(
        db, usuario, produto.id, "criação", f"Produto '{produto.nome}' criado com sucesso."
    )

    return {"mensagem": "Produto cadastrado com sucesso! 🎉", "produto": produto_dict}


# ============================================================
# 📤 LISTAR PRODUTOS
# ============================================================
@router.get("/", response_model=dict)
def listar_produtos(
    busca: Optional[str] = None,
    page: int = Query(1, ge=1),
    per_page: int = Query(10, ge=1, le=100),
    db: Session = Depends(get_db),
    usuario=Depends(get_current_user_optional),
):
    """Lista produtos com o nome do fornecedor incluso."""
    if not usuario or not getattr(usuario, "empresa_id", None):
        return {"total": 0, "pagina_atual": 1, "por_pagina": per_page, "total_paginas": 0, "produtos": []}

    query = (
        db.query(models.Produto, models.Fornecedor.nome_fantasia.label("fornecedor_nome"))
        .join(models.Fornecedor, models.Fornecedor.id == models.Produto.fornecedor_id, isouter=True)
        .filter(models.Produto.empresa_id == usuario.empresa_id)
    )

    if busca:
        from sqlalchemy import or_
        termo = f"%{busca.strip()}%"
        query = query.filter(
            or_(
                models.Produto.nome.ilike(termo),
                models.Produto.categoria.ilike(termo),
                models.Produto.descricao.ilike(termo),
                models.Produto.codigo_interno.ilike(termo),
            )
        )

    total = query.count()
    registros = (
        query.order_by(models.Produto.id.desc())
        .offset((page - 1) * per_page)
        .limit(per_page)
        .all()
    )

    produtos = []
    for produto, fornecedor_nome in registros:
        p = schemas.ProdutoOut.model_validate(produto).model_dump()
        p["fornecedor_nome"] = fornecedor_nome or "-"
        if p.get("imagem_url") and not p["imagem_url"].startswith("/static/"):
            p["imagem_url"] = f"/static/uploads/produtos/{p['imagem_url']}"
        produtos.append(p)

    return {
        "total": total,
        "pagina_atual": page,
        "por_pagina": per_page,
        "total_paginas": ceil(total / per_page) if total > 0 else 1,
        "produtos": produtos,
    }


# ============================================================
# ✏️ ATUALIZAR PRODUTO (com integração total ao estoque)
# ============================================================
@router.put("/{produto_id}")
async def atualizar_produto(
    produto_id: int,
    nome: str = Form(...),
    descricao: Optional[str] = Form(None),
    categoria: Optional[str] = Form(None),
    codigo_barras: Optional[str] = Form(None),
    preco_venda: float = Form(0.0),
    parcelas_sem_juros: int = Form(1),
    estoque_atual: int = Form(0),
    fornecedor_id: Optional[int] = Form(None),
    ativo: Optional[bool] = Form(True),
    foto_produto: Optional[UploadFile] = File(None),
    db: Session = Depends(get_db),
    usuario=Depends(get_current_user),
):
    """
    Atualiza um produto existente da empresa.
    Integra com o estoque e gera movimentação automática quando a quantidade muda.
    """

    # 1️⃣ Busca o produto
    produto = (
        db.query(models.Produto)
        .filter(
            models.Produto.id == produto_id,
            models.Produto.empresa_id == usuario.empresa_id,
        )
        .first()
    )
    if not produto:
        raise HTTPException(status_code=404, detail="Produto não encontrado.")

    # 2️⃣ Captura o estoque anterior (para cálculo da diferença)
    estoque_registro = (
        db.query(models.Estoque)
        .filter(
            models.Estoque.produto_id == produto.id,
            models.Estoque.empresa_id == usuario.empresa_id,
        )
        .first()
    )
    estoque_anterior_qtd = estoque_registro.quantidade_atual if estoque_registro else 0

    # 3️⃣ Atualiza campos do produto
    produto.nome = nome.strip()
    produto.descricao = descricao.strip() if descricao else None
    produto.categoria = categoria.strip() if categoria else None
    produto.codigo_barras = codigo_barras.strip() if codigo_barras else None
    produto.preco_venda = float(preco_venda or 0)
    produto.estoque_atual = int(estoque_atual or 0)
    produto.fornecedor_id = fornecedor_id
    produto.ativo = ativo

    # 4️⃣ Atualiza imagem (se nova for enviada)
    if foto_produto and hasattr(foto_produto, "filename") and foto_produto.filename:
        import uuid, os
        from app.config import UPLOAD_DIR_PRODUTOS

        nome_arquivo = f"{uuid.uuid4().hex}.png"
        caminho_arquivo = os.path.join(UPLOAD_DIR_PRODUTOS, nome_arquivo)
        conteudo = await foto_produto.read()
        if conteudo:
            with open(caminho_arquivo, "wb") as f:
                f.write(conteudo)
            produto.imagem_url = f"/static/uploads/produtos/{nome_arquivo}"

    # 💳 5️⃣ Atualiza cálculo de parcelamento
    produto.parcelas_sem_juros = int(parcelas_sem_juros or 1)
    if produto.parcelas_sem_juros == 1:
        produto.a_vista = True
        produto.valor_parcela = produto.preco_venda
        produto.texto_parcelamento = f"À vista R$ {produto.preco_venda:.2f}"
    else:
        produto.a_vista = False
        produto.valor_parcela = round(produto.preco_venda / produto.parcelas_sem_juros, 2)
        produto.texto_parcelamento = (
            f"{produto.parcelas_sem_juros}x de R$ {produto.valor_parcela:.2f} sem juros"
        )

    # 6️⃣ Commit inicial do produto
    db.commit()
    db.refresh(produto)

    # 7️⃣ Atualiza estoque vinculado
    try:
        novo_estoque = int(estoque_atual or 0)
        diferenca = novo_estoque - estoque_anterior_qtd

        if estoque_registro:
            estoque_registro.quantidade_atual = novo_estoque
            db.commit()
            db.refresh(estoque_registro)
        else:
            # Se não existir (produtos antigos)
            novo_registro = models.Estoque(
                produto_id=produto.id,
                quantidade_atual=novo_estoque,
                quantidade_minima=0,
                empresa_id=produto.empresa_id,
            )
            db.add(novo_registro)
            db.commit()
            db.refresh(novo_registro)

        # 8️⃣ Cria movimentação automática se houve alteração
        if diferenca != 0:
            tipo_mov = "entrada" if diferenca > 0 else "saida"
            movimentacao = models.MovimentacaoEstoque(
                produto_id=produto.id,
                tipo=tipo_mov,
                quantidade=abs(diferenca),
                motivo="Ajuste manual de estoque via edição de produto",
                estoque_antes=estoque_anterior_qtd,
                estoque_depois=novo_estoque,
                empresa_id=produto.empresa_id,
                usuario_id=usuario.id,
            )
            db.add(movimentacao)
            db.commit()

    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Erro ao atualizar estoque: {e}")
    
    # 🧾 Log de auditoria — atualização
    registrar_auditoria_produto(
        db, usuario, produto.id, "atualização", f"Produto '{produto.nome}' atualizado com sucesso."
    )

    # 9️⃣ Retorna dados atualizados
    return {
        "message": "Produto atualizado com sucesso ✅",
        "produto": {
            "id": produto.id,
            "codigo_interno": produto.codigo_interno,
            "nome": produto.nome,
            "descricao": produto.descricao,
            "categoria": produto.categoria,
            "codigo_barras": produto.codigo_barras,
            "preco_venda": produto.preco_venda,
            "parcelas_sem_juros": produto.parcelas_sem_juros,
            "valor_parcela": float(produto.valor_parcela or 0),
            "texto_parcelamento": produto.texto_parcelamento,
            "a_vista": produto.a_vista,
            "estoque_atual": produto.estoque_atual,
            "imagem_url": produto.imagem_url,
            "fornecedor_id": produto.fornecedor_id,
            "fornecedor_nome": (
                produto.fornecedor.nome_fantasia
                if produto.fornecedor and hasattr(produto.fornecedor, "nome_fantasia")
                else getattr(produto.fornecedor, "razao_social", None)
                if produto.fornecedor
                else None
            ),
            "empresa_id": produto.empresa_id,
            "ativo": produto.ativo,
        },
    }



# ============================================================
# 🗑️ EXCLUIR PRODUTO
# ============================================================
@router.delete("/{produto_id}", status_code=status.HTTP_200_OK)
def excluir_produto(
    produto_id: int,
    db: Session = Depends(get_db),
    usuario=Depends(get_current_user_optional),
):
    """
    Exclui um produto da empresa com segurança.
    - Remove movimentações e estoque vinculados.
    - Bloqueia exclusão se o produto já foi utilizado em alguma venda.
    - Remove imagem física (se houver).
    - Usa rollback em caso de erro.
    """
    verificar_permissao(usuario, PERFIS_AUTORIZADOS)

    # 🔍 Busca o produto
    produto = (
        db.query(models.Produto)
        .filter(
            models.Produto.id == produto_id,
            models.Produto.empresa_id == usuario.empresa_id
        )
        .first()
    )
    if not produto:
        raise HTTPException(status_code=404, detail="Produto não encontrado.")

    try:
        # ======================================================
        # 🚫 ETAPA 1 — Verifica se o produto já foi usado em vendas
        # ======================================================
        vendas_associadas = (
            db.query(models.ItemVenda)
            .join(models.Venda)
            .filter(
                models.ItemVenda.produto_id == produto.id,
                models.Venda.empresa_id == usuario.empresa_id,
            )
            .count()
        )

        if vendas_associadas > 0:
            raise HTTPException(
                status_code=400,
                detail=(
                    f"Não é possível excluir o produto '{produto.nome}', "
                    "pois ele já foi utilizado em uma ou mais vendas."
                ),
            )

        # ======================================================
        # 🧹 ETAPA 2 — Excluir movimentações de estoque vinculadas
        # ======================================================
        movimentacoes = (
            db.query(models.MovimentacaoEstoque)
            .filter(
                models.MovimentacaoEstoque.produto_id == produto.id,
                models.MovimentacaoEstoque.empresa_id == usuario.empresa_id
            )
            .all()
        )
        for mov in movimentacoes:
            db.delete(mov)

        # ======================================================
        # 📦 ETAPA 3 — Excluir registro de estoque vinculado
        # ======================================================
        estoque = (
            db.query(models.Estoque)
            .filter(
                models.Estoque.produto_id == produto.id,
                models.Estoque.empresa_id == usuario.empresa_id
            )
            .first()
        )
        if estoque:
            db.delete(estoque)

        # ======================================================
        # 🖼️ ETAPA 4 — Remover imagem física do produto (se existir)
        # ======================================================
        if produto.imagem_url:
            caminho_relativo = produto.imagem_url.lstrip("/")
            caminho_absoluto = os.path.join("app", caminho_relativo)
            if os.path.exists(caminho_absoluto):
                os.remove(caminho_absoluto)

        # ======================================================
        # 🧾 ETAPA 5 — Excluir o produto
        # ======================================================
        db.delete(produto)
        db.commit()

        # 🧾 Log de auditoria — exclusão
        registrar_auditoria_produto(
            db, usuario, produto.id, "exclusão", f"Produto '{produto.nome}' excluído do sistema."
        )

        return {
            "status": "sucesso",
            "mensagem": f"Produto '{produto.nome}' e registros vinculados excluídos com sucesso."
        }

    except HTTPException as e:
        raise e  # mantém mensagens específicas (ex: bloqueio de vendas)
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Erro ao excluir produto: {e}")



# ============================================================
# 🔎 BUSCAR POR CÓDIGO DE BARRAS
# ============================================================
@router.get("/por-codigo/{codigo}", response_model=schemas.ProdutoOut)
def buscar_por_codigo(
    codigo: str,
    db: Session = Depends(get_db),
    usuario=Depends(get_current_user_optional),
):
    verificar_permissao(usuario, PERFIS_AUTORIZADOS)
    produto = (
        db.query(models.Produto)
        .filter(models.Produto.codigo_barras == codigo, models.Produto.empresa_id == usuario.empresa_id)
        .first()
    )
    if not produto:
        raise HTTPException(status_code=404, detail="Produto não encontrado para o código informado.")

    fornecedor_nome = (
        db.query(models.Fornecedor.nome_fantasia)
        .filter(models.Fornecedor.id == produto.fornecedor_id)
        .scalar()
    )

    produto_dict = schemas.ProdutoOut.model_validate(produto).model_dump()
    produto_dict["fornecedor_nome"] = fornecedor_nome or "-"
    if produto_dict.get("imagem_url") and not produto_dict["imagem_url"].startswith("/static/"):
        produto_dict["imagem_url"] = f"/static/uploads/produtos/{produto_dict['imagem_url']}"

    return produto_dict


# ============================================================
# 🔎 FILTRO DE PRODUTOS
# ============================================================
@router.get("/filtros", response_model=dict)
def listar_produtos_filtrados(
    nome: Optional[str] = Query(None),
    categoria: Optional[str] = Query(None),
    fornecedor_id: Optional[int] = Query(None),
    preco_min: Optional[float] = Query(None),
    preco_max: Optional[float] = Query(None),
    page: int = Query(1, ge=1),
    per_page: int = Query(10, ge=1, le=100),
    db: Session = Depends(get_db),
    usuario=Depends(get_current_user_optional),
):
    """Lista produtos filtrando por vários campos, incluindo fornecedor."""
    if not usuario or not getattr(usuario, "empresa_id", None):
        return {"total": 0, "pagina_atual": 1, "por_pagina": per_page, "total_paginas": 0, "produtos": []}

    query = (
        db.query(models.Produto, models.Fornecedor.nome_fantasia.label("fornecedor_nome"))
        .join(models.Fornecedor, models.Fornecedor.id == models.Produto.fornecedor_id, isouter=True)
        .filter(models.Produto.empresa_id == usuario.empresa_id)
    )

    if nome:
        query = query.filter(models.Produto.nome.ilike(f"%{nome}%"))
    if categoria:
        query = query.filter(models.Produto.categoria.ilike(f"%{categoria}%"))
    if fornecedor_id:
        query = query.filter(models.Produto.fornecedor_id == fornecedor_id)
    if preco_min is not None:
        query = query.filter(models.Produto.preco_venda >= preco_min)
    if preco_max is not None:
        query = query.filter(models.Produto.preco_venda <= preco_max)

    total = query.count()
    registros = (
        query.order_by(models.Produto.id.desc())
        .offset((page - 1) * per_page)
        .limit(per_page)
        .all()
    )

    produtos = []
    for produto, fornecedor_nome in registros:
        p = schemas.ProdutoOut.model_validate(produto).model_dump()
        p["fornecedor_nome"] = fornecedor_nome or "-"
        if p.get("imagem_url") and not p["imagem_url"].startswith("/static/"):
            p["imagem_url"] = f"/static/uploads/produtos/{p['imagem_url']}"
        produtos.append(p)

    return {
        "total": total,
        "pagina_atual": page,
        "por_pagina": per_page,
        "total_paginas": ceil(total / per_page) if total > 0 else 1,
        "produtos": produtos,
    }


# ============================================================
# 🧾 DETALHAR PRODUTO
# ============================================================
@router.get("/{produto_id}", response_model=dict)
def obter_produto(
    produto_id: int,
    db: Session = Depends(get_db),
    usuario=Depends(get_current_user_optional),
):
    """Retorna os detalhes de um produto, incluindo o nome do fornecedor."""
    if not usuario or not getattr(usuario, "empresa_id", None):
        raise HTTPException(status_code=401, detail="Usuário não autenticado ou sem empresa vinculada.")

    produto = (
        db.query(models.Produto)
        .filter(models.Produto.id == produto_id, models.Produto.empresa_id == usuario.empresa_id)
        .first()
    )
    if not produto:
        raise HTTPException(status_code=404, detail="Produto não encontrado.")

    fornecedor_nome = (
        db.query(models.Fornecedor.nome_fantasia)
        .filter(models.Fornecedor.id == produto.fornecedor_id)
        .scalar()
    )

    produto_dict = schemas.ProdutoOut.model_validate(produto).model_dump()
    produto_dict["fornecedor_nome"] = fornecedor_nome or "-"
    if produto_dict.get("imagem_url") and not produto_dict["imagem_url"].startswith("/static/"):
        produto_dict["imagem_url"] = f"/static/uploads/produtos/{produto_dict['imagem_url']}"

    return produto_dict

# ============================================================
# 🖼️ IMAGENS ADICIONAIS DO PRODUTO (galeria)
# ============================================================

@router.post("/{produto_id}/imagens", response_model=List[schemas.ProdutoImagemOut])
async def adicionar_imagens_produto(
    produto_id: int,
    arquivos: List[UploadFile] = File(...),
    destino_id: Optional[int] = Form(None),
    db: Session = Depends(get_db),
    usuario=Depends(get_current_user),
):
    """
    Faz upload físico de múltiplas imagens para a galeria do produto.
    - Salva cada arquivo em /static/uploads/produtos/
    - Registra o caminho no banco
    """
    verificar_permissao(usuario, PERFIS_AUTORIZADOS)

    # 🔍 Verifica se o produto existe e pertence à empresa
    produto = (
        db.query(models.Produto)
        .filter(models.Produto.id == produto_id, models.Produto.empresa_id == usuario.empresa_id)
        .first()
    )
    if not produto:
        raise HTTPException(status_code=404, detail="Produto não encontrado para esta empresa.")

    # 🧾 Cria pasta se não existir
    os.makedirs(UPLOAD_DIR, exist_ok=True)

    novas_imagens = []
    for arquivo in arquivos:
        if not arquivo.filename:
            continue

        try:
            # 🔹 Gera nome único e salva fisicamente
            ext = os.path.splitext(arquivo.filename)[1]
            nome_arquivo = f"{uuid.uuid4().hex}{ext}"
            caminho = os.path.join(UPLOAD_DIR, nome_arquivo)

            with open(caminho, "wb") as f:
                conteudo = await arquivo.read()
                f.write(conteudo)

            # Caminho público
            url_publica = f"/static/uploads/produtos/{nome_arquivo}"

            nova = models.ProdutoImagem(
                produto_id=produto_id,
                url_imagem=url_publica,
                ordem=0,
                created_by_user_id=usuario.id,
                destino_id=destino_id,
            )
            db.add(nova)
            novas_imagens.append(nova)

        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Erro ao salvar imagem: {e}")

    db.commit()
    for n in novas_imagens:
        db.refresh(n)

    return novas_imagens


@router.get("/{produto_id}/imagens", response_model=List[schemas.ProdutoImagemOut])
def listar_imagens_produto(
    produto_id: int,
    db: Session = Depends(get_db),
    usuario=Depends(get_current_user_optional),
):
    """
    Retorna todas as imagens adicionais vinculadas a um produto.
    """
    if not usuario or not getattr(usuario, "empresa_id", None):
        raise HTTPException(status_code=401, detail="Usuário não autenticado ou sem empresa vinculada.")

    produto = (
        db.query(models.Produto)
        .filter(models.Produto.id == produto_id, models.Produto.empresa_id == usuario.empresa_id)
        .first()
    )
    if not produto:
        raise HTTPException(status_code=404, detail="Produto não encontrado.")

    imagens = (
        db.query(models.ProdutoImagem)
        .filter(models.ProdutoImagem.produto_id == produto_id)
        .order_by(models.ProdutoImagem.ordem.asc().nullsfirst(), models.ProdutoImagem.id.asc())
        .all()
    )
    return imagens


@router.delete("/imagens/{imagem_id}", status_code=status.HTTP_204_NO_CONTENT)
def excluir_imagem_produto(
    imagem_id: int,
    db: Session = Depends(get_db),
    usuario=Depends(get_current_user),
):
    """
    Exclui uma imagem adicional de um produto.
    """
    verificar_permissao(usuario, PERFIS_AUTORIZADOS)

    imagem = db.query(models.ProdutoImagem).get(imagem_id)
    if not imagem:
        raise HTTPException(status_code=404, detail="Imagem não encontrada.")

    # Verifica se o produto pertence à empresa do usuário
    produto = (
        db.query(models.Produto)
        .filter(models.Produto.id == imagem.produto_id, models.Produto.empresa_id == usuario.empresa_id)
        .first()
    )
    if not produto:
        raise HTTPException(status_code=403, detail="Acesso negado a este produto.")

    db.delete(imagem)
    db.commit()

def registrar_auditoria_produto(db: Session, usuario, produto_id: int, acao: str, descricao: str = ""):
    """Registra ações realizadas em produtos."""
    try:
        log = models.AuditoriaProduto(
            usuario_id=getattr(usuario, "id", None),
            empresa_id=getattr(usuario, "empresa_id", None),
            produto_id=produto_id,
            acao=acao,
            descricao=descricao,
        )
        db.add(log)
        db.commit()
    except Exception as e:
        db.rollback()
        print(f"⚠️ Erro ao registrar auditoria de produto: {e}")

# ============================================================
# 🧾 ENDPOINT: Listar Auditoria de Produtos
# ============================================================
from datetime import date
from fastapi import Query

@router.get("/auditoria-produtos/")
def listar_auditoria_produtos(
    empresa_id: Optional[int] = Query(None, description="Filtrar por empresa"),
    usuario_id: Optional[int] = Query(None, description="Filtrar por usuário"),
    acao: Optional[str] = Query(None, description="Filtrar por tipo de ação (criação, atualização, exclusão)"),
    data_inicio: Optional[date] = Query(None, description="Data inicial do filtro"),
    data_fim: Optional[date] = Query(None, description="Data final do filtro"),
    limite: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
    usuario=Depends(get_current_user),
):
    """
    Retorna registros de auditoria de produtos com filtros opcionais.
    - Filtra por empresa, usuário, ação e intervalo de datas.
    - Ordena do mais recente para o mais antigo.
    """
    # 🔒 Multiempresa: restringe por empresa do usuário, exceto master
    query = db.query(models.AuditoriaProduto).join(models.Produto, isouter=True)

    if usuario.tipo != "master":
        query = query.filter(models.AuditoriaProduto.empresa_id == usuario.empresa_id)
    elif empresa_id:
        query = query.filter(models.AuditoriaProduto.empresa_id == empresa_id)

    if usuario_id:
        query = query.filter(models.AuditoriaProduto.usuario_id == usuario_id)

    if acao:
        query = query.filter(models.AuditoriaProduto.acao.ilike(f"%{acao}%"))

    if data_inicio:
        query = query.filter(models.AuditoriaProduto.data_hora >= data_inicio)
    if data_fim:
        query = query.filter(models.AuditoriaProduto.data_hora <= data_fim)

    logs = (
        query.order_by(models.AuditoriaProduto.data_hora.desc())
        .limit(limite)
        .all()
    )

    resultado = []
    for log in logs:
        usuario_nome = (
            db.query(models.Usuario.nome)
            .filter(models.Usuario.id == log.usuario_id)
            .scalar()
            if log.usuario_id
            else None
        )
        empresa_nome = (
            db.query(models.Empresa.nome)
            .filter(models.Empresa.id == log.empresa_id)
            .scalar()
        )
        produto_nome = (
            db.query(models.Produto.nome)
            .filter(models.Produto.id == log.produto_id)
            .scalar()
            if log.produto_id
            else None
        )

        resultado.append({
            "id": log.id,
            "data_hora": log.data_hora.strftime("%Y-%m-%d %H:%M:%S"),
            "acao": log.acao,
            "descricao": log.descricao or "-",
            "usuario": usuario_nome or "-",
            "empresa": empresa_nome or "-",
            "produto": produto_nome or "-",
        })

    return {"total": len(resultado), "logs": resultado}
