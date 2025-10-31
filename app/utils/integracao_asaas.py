import json
import os
import requests
from datetime import date, datetime
from dotenv import load_dotenv

# Carrega variáveis do .env
load_dotenv()

ASAAS_API_KEY = os.getenv("ASAAS_API_KEY")
ASAAS_API_BASE = os.getenv("ASAAS_API_BASE", "https://sandbox.asaas.com/api/v3")


# ============================================================
# 💳 Função utilitária — Mapeia tipo_pagamento interno → billingType Asaas
# ============================================================
def mapear_billing_type(tipo_pagamento: str) -> str | None:
    """
    Converte o tipo_pagamento interno do sistema para o formato esperado pelo Asaas.
    Retorna None se o tipo não gerar cobrança (ex: permuta, avista_dinheiro).
    """
    mapa = {
        "boleto_asaas": "BOLETO",
        "cartao_asaas": "CREDIT_CARD",
        "cartao_link": "CREDIT_CARD",   # 🆕 Novo tipo — link de pagamento Asaas
        "pix_asaas": "PIX",
        "avista": "PIX",
    }
    return mapa.get(tipo_pagamento)


# ============================================================
# 👤 CRIAR CLIENTE ASAAS — Nova versão completa
# ============================================================
def criar_cliente_asaas(cliente) -> dict:
    """
    Cria um cliente no Asaas com base no modelo Cliente do banco.
    Retorna o JSON de resposta do Asaas (com 'id', 'name', etc.).
    """
    url = f"{ASAAS_API_BASE}/customers"
    headers = {
        "Content-Type": "application/json",
        "access_token": ASAAS_API_KEY,
    }

    # 🧩 Monta o payload do cliente
    dados = {
        "name": cliente.nome,
        "email": cliente.email or None,
        "cpfCnpj": (cliente.cpf or "").replace(".", "").replace("-", ""),
        "phone": cliente.telefone or None,
        "mobilePhone": cliente.telefone or None,
        "postalCode": (cliente.cep or "").replace("-", "") if getattr(cliente, "cep", None) else None,
        "address": getattr(cliente, "logradouro", None),
        "addressNumber": getattr(cliente, "numero", None),
        "complement": getattr(cliente, "complemento", None),
        "province": getattr(cliente, "bairro", None),
        "city": getattr(cliente, "municipio", None),
        "state": getattr(cliente, "uf", None),
        "notificationDisabled": False,
    }

    # Remove chaves com valor None
    dados = {k: v for k, v in dados.items() if v}

    try:
        resp = requests.post(url, json=dados, headers=headers, timeout=15)
        data = resp.json()

        if resp.status_code in (200, 201) and not data.get("errors"):
            print(f"✅ Cliente criado com sucesso no Asaas → {data.get('id')} ({data.get('name')})")
            return data
        else:
            print(f"❌ Erro ao criar cliente no Asaas: {data}")
            return {}
    except requests.exceptions.RequestException as e:
        print(f"⚠️ Erro na integração com Asaas: {e}")
        return {}


# ============================================================
# 💳 CRIAR PAGAMENTO ASAAS — Fluxo oficial (PIX / BOLETO)
# ============================================================
def criar_pagamento_asaas(
    cliente,
    venda,
    tipo_pagamento: str,
    valor_customizado: float | None = None,
    entrada: bool = False
):
    """
    Cria uma cobrança no Asaas para a venda informada.
    🔹 Mantém o fluxo original com logs e suporte a PIX/BOLETO.
    🔹 Remove o fluxo antigo de cartão de crédito (agora via PaymentLink).
    """

    try:
        # ------------------------------------------------------------
        # 💳 1️⃣ Mapeia o tipo_pagamento interno → billingType Asaas
        # ------------------------------------------------------------
        billing_type = mapear_billing_type(tipo_pagamento)

        # 💠 Ajuste adicional: só usa "PIX" real se o tipo_pagamento for realmente PIX
        # Evita erro em fluxos com entrada PIX + saldo Boleto (mantém cada um correto)
        if tipo_pagamento in ("pix_asaas", "avista_pix"):
            billing_type = "PIX"

        if not billing_type:
            print(f"⚠️ Tipo de pagamento '{tipo_pagamento}' não gera cobrança Asaas.")
            return {"erro": True, "mensagem": f"Tipo de pagamento '{tipo_pagamento}' inválido para Asaas."}

        print(f"💳 Tipo de cobrança Asaas definido: {billing_type}")

        # ------------------------------------------------------------
        # 🧩 2️⃣ Garante cliente válido e CPF/CNPJ antes da cobrança
        # ------------------------------------------------------------
        customer_id = getattr(cliente, "cus_id", None)
        cpf_cliente = getattr(cliente, "cpf", None)

        if not cpf_cliente:
            print(f"⚠️ Cliente '{cliente.nome}' sem CPF — cobrança Asaas não pode ser criada.")
            return {"erro": True, "mensagem": "Cliente sem CPF — não é possível gerar cobrança Asaas."}

        if not customer_id:
            try:
                from app.utils.integracao_asaas import criar_cliente_asaas
                novo_cliente = criar_cliente_asaas(cliente)
                if novo_cliente and novo_cliente.get("id"):
                    customer_id = novo_cliente["id"]
                    cliente.cus_id = customer_id
                    try:
                        from app.database import get_db
                        db = next(get_db())
                        db.add(cliente)
                        db.commit()
                    except Exception:
                        pass
                    print(f"✅ Cliente criado automaticamente no Asaas: {customer_id}")
                else:
                    print(f"⚠️ Falha ao criar cliente no Asaas — resposta vazia: {novo_cliente}")
            except Exception as e:
                print(f"⚠️ Erro ao criar cliente Asaas dentro da cobrança: {e}")
                return {"erro": True, "mensagem": "Falha ao criar cliente no Asaas (CPF obrigatório)."}

        # ------------------------------------------------------------
        # 🔁 Atualiza CPF no Asaas se cliente já existir sem CPF
        # ------------------------------------------------------------
        if customer_id and cpf_cliente:
            try:
                cpf_limpo = str(cpf_cliente).replace(".", "").replace("-", "")
                url_update = f"{ASAAS_API_BASE}/customers/{customer_id}"
                headers_update = {"Content-Type": "application/json", "access_token": ASAAS_API_KEY}
                payload_update = {"cpfCnpj": cpf_limpo}
                resp_upd = requests.post(url_update, json=payload_update, headers=headers_update, timeout=10)
                if resp_upd.status_code in (200, 201):
                    print(f"🔄 CPF atualizado no Asaas para cliente existente ({cliente.nome}): {cpf_limpo}")
            except Exception as e:
                print(f"⚠️ Erro ao atualizar CPF no Asaas: {e}")

        # ------------------------------------------------------------
        # 💰 3️⃣ Define valor da cobrança
        # ------------------------------------------------------------
        valor_cobrado = float(valor_customizado or venda.valor_liquido or 0)
        if valor_cobrado <= 0:
            print("⚠️ Valor da cobrança é zero — nenhuma cobrança será criada.")
            return None

        # ------------------------------------------------------------
        # 🧾 4️⃣ Montagem do payload base com customer validado
        # ------------------------------------------------------------
        from datetime import datetime, timedelta
        due_date = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")

        payload = {
            "customer": customer_id,
            "billingType": billing_type,
            "value": round(valor_cobrado, 2),
            "description": f"Venda Nº {venda.numero_venda} — {getattr(venda.empresa, 'nome', 'Minha Empresa')}",
            "externalReference": str(venda.numero_venda),
            "dueDate": due_date,
        }
        if entrada:
            payload["description"] = f"Entrada - Venda Nº {venda.numero_venda} (boleto/pix)"

        # ------------------------------------------------------------
        # 🚀 5️⃣ Envio da cobrança ao Asaas (sem suporte a cartão direto)
        # ------------------------------------------------------------
        url = f"{ASAAS_API_BASE}/payments"  # endpoint tradicional para PIX e BOLETO
        headers = {
            "accept": "application/json",
            "content-type": "application/json",
            "access_token": ASAAS_API_KEY,
        }

        try:
            # 🧩 Define número de parcelas
            installment_count = getattr(venda, "parcelas_count", None) or payload.get("parcelas") or 1

            # ============================================================
            # 💠 BOLETO / PIX — Carnê tradicional (com correção de entrada)
            # ============================================================
            # 🔧 Correção: se for ENTRADA PIX, sempre gera cobrança única (1x)
            if entrada and billing_type == "PIX":
                payload_unico = {
                    "customer": customer_id,
                    "billingType": "PIX",
                    "value": round(float(valor_cobrado), 2),
                    "dueDate": due_date,
                    "description": f"Entrada - Venda Nº {venda.numero_venda} (PIX único)",
                    "externalReference": f"VENDA_{venda.numero_venda}",
                }
                print(f"⚙️ Entrada PIX detectada — criando cobrança única de R$ {valor_cobrado:.2f}")
                print(f"🔍 Payload enviado ao Asaas (PIX único): {json.dumps(payload_unico, indent=2, ensure_ascii=False)}")
                response = requests.post(url, json=payload_unico, headers=headers, timeout=15)

            else:
                # 🔹 Mantém comportamento padrão (parcelado ou simples)
                if int(installment_count) > 1:
                    installment_value = round(float(valor_cobrado) / int(installment_count), 2)
                    payload_parcelado = {
                        "customer": customer_id,
                        "billingType": billing_type,
                        "installmentCount": int(installment_count),
                        "installmentValue": installment_value,
                        "dueDate": due_date,
                        "description": payload["description"],
                        "externalReference": f"VENDA_{venda.numero_venda}",
                    }
                    print(f"💠 Gerando carnê parcelado Asaas ({billing_type}) → {installment_count}x de R$ {installment_value}")
                    print(f"🔍 Payload enviado ao Asaas ({billing_type}): {json.dumps(payload_parcelado, indent=2, ensure_ascii=False)}")
                    response = requests.post(url, json=payload_parcelado, headers=headers, timeout=15)

                else:
                    # 💵 Pagamento à vista (boleto, pix, dinheiro)
                    print(f"💠 Criando cobrança simples {billing_type} → {payload}")
                    print(f"🔍 URL usada: {url}")
                    response = requests.post(url, json=payload, headers=headers, timeout=15)

        except Exception as e:
            print(f"⚠️ Erro ao tentar gerar cobrança automática: {e}")
            return {"erro": True, "mensagem": str(e)}

        # ------------------------------------------------------------
        # ✅ Processa resposta e retorna dados principais
        # ------------------------------------------------------------
        if not response:
            print("⚠️ Nenhuma resposta recebida do Asaas (response é None).")
            return {"erro": True, "mensagem": "Sem resposta do Asaas."}

        print(f"🔍 Asaas resposta bruta ({response.status_code}): {response.text}")
        data = response.json() if response.content else {}
        if not isinstance(data, dict):
            print(f"⚠️ Retorno inesperado do Asaas: {type(data)} → {data}")
            return {"erro": True, "mensagem": "Retorno inesperado do Asaas."}

        # ✅ Caso sucesso
        if response.status_code in (200, 201) and not data.get("errors"):
            print(f"✅ Cobrança criada com sucesso no Asaas → {data.get('id')}")

            # 🔁 Busca detalhes atualizados (garante QR Code em sandbox)
            try:
                payment_id = data.get("id")
                if payment_id:
                    url_get = f"{ASAAS_API_BASE}/payments/{payment_id}"
                    headers_get = {"Content-Type": "application/json", "access_token": ASAAS_API_KEY}
                    resp_get = requests.get(url_get, headers=headers_get, timeout=10)
                    if resp_get.status_code == 200:
                        dados_atualizados = resp_get.json()
                        data["pixQrCode"] = dados_atualizados.get("pixQrCode") or data.get("pixQrCode")
                        data["pixQrCodeImage"] = dados_atualizados.get("pixQrCodeImage") or data.get("pixQrCodeImage")
                        print(f"🔁 Dados PIX atualizados — QR disponível: {bool(data.get('pixQrCode'))}")
            except Exception as e:
                print(f"⚠️ Falha ao atualizar QR Code PIX: {e}")

            return {
                "id_pagamento": data.get("id"),
                "link": data.get("invoiceUrl"),
                "qr_code": data.get("pixQrCode"),
                "qr_code_img": data.get("pixQrCodeImage"),
                "status": data.get("status"),
                "billingType": data.get("billingType"),
                "erro": None,
            }

        # ⚠️ Caso erro conhecido
        print(f"❌ Erro ao criar cobrança no Asaas: {data}")
        return {"erro": True, "mensagem": data.get("errors") or f"Erro {response.status_code}: {data}"}

    except Exception as e:
        print(f"❌ Erro inesperado na integração Asaas: {e}")
        return {"erro": True, "mensagem": str(e)}

    
# ============================================================
# 💳 CRIAR CHECKOUT PAYMENTLINK (CARTÃO ASAAS)
# ============================================================
def criar_pagamento_asaas_cartao_link(db, cliente, venda, valor_override: float | None = None):
    """
    Cria um Checkout PaymentLink no Asaas para pagamento via cartão de crédito.
    Pode receber um valor customizado (ex: saldo restante a cobrar).
    Compatível com ambiente sandbox e domínio configurável.
    """
    import os
    import json
    import requests

    try:
        print(f"\n🧩 Iniciando criação de Checkout PaymentLink para venda {venda.numero_venda}...")

        # ------------------------------------------------------------
        # 1️⃣ Define domínio de retorno seguro (sandbox → produção)
        # ------------------------------------------------------------
        # Detecta ambiente e aplica domínio válido automaticamente
        app_env = os.getenv("APP_ENV", "sandbox")
        if app_env == "production":
            success_url = os.getenv("ASAAS_SUCCESS_URL", "https://sistemajoias.com/pagamento-concluido")
        else:
            success_url = os.getenv("ASAAS_SUCCESS_URL", "https://meusistema-teste.com/pagamento-concluido")


        # ------------------------------------------------------------
        # 2️⃣ Define o valor do pagamento (total ou override)
        # ------------------------------------------------------------
        valor_pagamento = float(valor_override) if valor_override else float(venda.valor_liquido or 0)

        # ------------------------------------------------------------
        # 3️⃣ Monta payload do PaymentLink
        # ------------------------------------------------------------
        payload = {
            "name": f"Venda Nº {venda.numero_venda} — {cliente.nome}",
            "description": f"Pagamento da venda {venda.numero_venda}",
            "billingType": "CREDIT_CARD",
            "chargeType": "INSTALLMENT",
            "value": valor_pagamento,
            "maxInstallmentCount": int(getattr(venda, "parcelas_count", 1) or 1),
            "dueDateLimitDays": 7,
            "externalReference": f"VENDA_{venda.numero_venda}",
            "customer": getattr(cliente, "cus_id", None) or getattr(cliente, "asaas_id", None),
            "callback": {
                "successUrl": success_url,
                "autoRedirect": True
            }
        }

        # ------------------------------------------------------------
        # 4️⃣ Envia requisição ao Asaas
        # ------------------------------------------------------------
        url = f"{ASAAS_API_BASE}/paymentLinks"
        headers = {"Content-Type": "application/json", "access_token": ASAAS_API_KEY}

        print(f"💳 Criando Checkout PaymentLink — até {payload['maxInstallmentCount']}x | Total R$ {valor_pagamento:.2f}")
        print(f"🔍 Payload enviado ao Asaas (/paymentLinks):\n{json.dumps(payload, indent=2, ensure_ascii=False)}")

        response = requests.post(url, headers=headers, json=payload, timeout=15)
        data = response.json()

        # ------------------------------------------------------------
        # 5️⃣ Trata resposta do Asaas
        # ------------------------------------------------------------
        if response.status_code in [200, 201] and data.get("id"):
            print(f"✅ Checkout PaymentLink criado com sucesso — ID: {data.get('id')}")
            print(f"🔗 URL de pagamento: {data.get('url')}")

            venda.asaas_payment_link_id = data.get("id")
            venda.asaas_invoice_url = data.get("url")
            venda.status_pagamento = data.get("status", "PENDING")

            db.add(venda)
            db.commit()
            db.refresh(venda)

            return {
                "id_pagamento": data.get("id"),
                "checkout_url": data.get("url"),
                "status": data.get("status"),
                "valor": valor_pagamento,
                "max_parcelas": payload["maxInstallmentCount"]
            }

        else:
            print(f"⚠️ Falha ao gerar Checkout PaymentLink: {data}")
            return {
                "erro": True,
                "mensagem": f"Erro {response.status_code}: {response.text}",
            }

    except Exception as e:
        print(f"❌ Erro inesperado ao gerar Checkout PaymentLink: {e}")
        return {"erro": True, "mensagem": str(e)}



# ============================================================
# 🔁 ATUALIZAR PAGAMENTO ASAAS — Universal (Pix / Boleto / Cartão)
# ============================================================
def atualizar_pagamento_asaas(db, venda, payment_id: str | None = None):
    """
    Atualiza os dados de uma cobrança existente no Asaas (unificado).
    - Detecta automaticamente o endpoint correto (/payments ou /paymentLinks)
    - Atualiza campos da venda: link, QR Code, status
    - Retorna os dados atualizados ou None em caso de erro
    """

    try:
        # ------------------------------------------------------------
        # 1️⃣ Identifica o tipo de cobrança e ID correto
        # ------------------------------------------------------------
        tipo_pgto = getattr(venda, "tipo_pagamento", None)
        payment_id = payment_id or getattr(venda, "asaas_payment_id", None)
        link_id = getattr(venda, "asaas_payment_link_id", None)

        if not payment_id and not link_id:
            print(f"⚠️ Venda {venda.numero_venda} não possui nenhum ID Asaas vinculado.")
            return None

        # ------------------------------------------------------------
        # 2️⃣ Define endpoint conforme tipo
        # ------------------------------------------------------------
        if tipo_pgto == "cartao_asaas" and link_id:
            endpoint = f"{ASAAS_API_BASE}/paymentLinks/{link_id}"
        else:
            endpoint = f"{ASAAS_API_BASE}/payments/{payment_id}"

        headers = {"Content-Type": "application/json", "access_token": ASAAS_API_KEY}
        print(f"🔁 Consultando cobrança Asaas → {endpoint}")

        response = requests.get(endpoint, headers=headers, timeout=15)
        if response.status_code != 200:
            print(f"⚠️ Falha ao consultar cobrança Asaas ({response.status_code}): {response.text}")
            return None

        data = response.json()
        print(f"✅ Consulta Asaas bem-sucedida → ID: {data.get('id')} | Status: {data.get('status')}")

        # ------------------------------------------------------------
        # 3️⃣ Atualiza campos conforme tipo
        # ------------------------------------------------------------
        if tipo_pgto == "cartao_asaas":
            venda.asaas_invoice_url = data.get("url") or venda.asaas_invoice_url
        else:
            venda.asaas_invoice_url = data.get("invoiceUrl") or venda.asaas_invoice_url
            venda.asaas_qr_code_url = data.get("pixQrCode") or venda.asaas_qr_code_url
            venda.asaas_qr_code_img_entrada = (
                data.get("pixQrCodeImage") or venda.asaas_qr_code_img_entrada
            )

        venda.status_pagamento = data.get("status") or venda.status_pagamento

        # ------------------------------------------------------------
        # 4️⃣ Salva no banco
        # ------------------------------------------------------------
        db.add(venda)
        db.commit()
        db.refresh(venda)

        print(
            f"✅ Venda {venda.numero_venda} atualizada com sucesso — "
            f"Status: {venda.status_pagamento}, Link: {venda.asaas_invoice_url}"
        )
        return data

    except Exception as e:
        print(f"❌ Erro ao atualizar pagamento Asaas: {e}")
        return None


# ============================================================
# ✉️ ENVIO CONTROLADO DE NOTIFICAÇÃO (Asaas)
# ============================================================
def enviar_notificacao_pagamento_asaas(payment_id: str, canais: dict = None):
    """
    Envia manualmente a notificação de pagamento (boleto, PIX ou cartão)
    para o cliente via e-mail, SMS ou WhatsApp.

    canais: dict opcional, exemplo:
        {"email": True, "sms": True, "whatsapp": False}
    """
    if not payment_id:
        return {"erro": True, "mensagem": "ID de pagamento inválido."}

    url = f"{ASAAS_API_BASE}/payments/{payment_id}/notifications"
    headers = {
        "accept": "application/json",
        "content-type": "application/json",
        "access_token": ASAAS_API_KEY,
    }

    canais = canais or {"email": True, "sms": False, "whatsapp": False}
    payload = {
        "enabled": True,
        "sendMail": canais.get("email", True),
        "sendSms": canais.get("sms", False),
        "sendWhatsApp": canais.get("whatsapp", False),
    }

    try:
        resp = requests.post(url, json=payload, headers=headers, timeout=20)
        resp.raise_for_status()
        dados = resp.json()
        return {"sucesso": True, "dados": dados}
    except requests.exceptions.RequestException as e:
        print(f"⚠️ Erro ao enviar notificação Asaas: {e}")
        return {"erro": True, "mensagem": str(e)}
