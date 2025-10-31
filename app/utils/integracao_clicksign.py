# ============================================================
# 🧾 INTEGRAÇÃO CLICKSIGN — Geração e Assinatura de Promissórias
# ============================================================
import os
import requests
from datetime import datetime
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.pdfgen import canvas
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph
from reportlab.lib.styles import ParagraphStyle
from dotenv import load_dotenv
from app.utils.email_utils import enviar_email_promissoria

load_dotenv()

CLICKSIGN_API_KEY = os.getenv("CLICKSIGN_API_KEY")
CLICKSIGN_API_BASE = os.getenv("CLICKSIGN_API_BASE", "https://sandbox.clicksign.com/api/v1")

# ============================================================
# 1️⃣ GERAÇÃO DO PDF LOCAL DA PROMISSÓRIA
# ============================================================

def gerar_promissoria_pdf(venda, cliente, parcelas=None):
    """
    Gera o PDF da promissória com identidade visual Rafaela Giorgio Acessórios.
    Inclui cabeçalho com logo, título visível, condições de pagamento,
    texto jurídico e assinatura com local e data.
    """
    # 🔹 Diretório de saída
    output_dir = os.path.join(os.getcwd(), "app", "static", "pdf", "promissorias")
    os.makedirs(output_dir, exist_ok=True)

    # 🔹 Nome do arquivo com timestamp
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    pdf_filename = f"promissoria_{venda.numero_venda}_{timestamp}.pdf"
    pdf_path = os.path.join(output_dir, pdf_filename)

    # 🔹 Caminho da logo
    logo_path = os.path.join(os.getcwd(), "app", "static", "img", "logo.png")

    c = canvas.Canvas(pdf_path, pagesize=A4)
    width, height = A4

    # 🔹 Paleta de cores
    violeta = colors.HexColor("#6f42c1")
    dourado = colors.HexColor("#c49b63")

    # --------------------------------------------------------
    # 🔹 Cabeçalho com faixa violeta e logo
    # --------------------------------------------------------
    faixa_altura = 4.2 * cm
    c.setFillColor(violeta)
    c.rect(0, height - faixa_altura, width, faixa_altura, fill=True, stroke=False)

    # 🖼️ Logo centralizada
    if os.path.exists(logo_path):
        logo_width = 3.5 * cm
        logo_height = 3.5 * cm
        c.drawImage(
            logo_path,
            (width - logo_width) / 2,
            height - 3.8 * cm,
            width=logo_width,
            height=logo_height,
            preserveAspectRatio=True,
            mask='auto'
        )

    # 🔸 Título da empresa e subtítulo visíveis abaixo da faixa
    c.setFillColor(colors.black)
    c.setFont("Helvetica-Bold", 18)
    c.drawCentredString(width / 2, height - faixa_altura - 1.2 * cm, "Rafaela Giorgio Acessórios")

    c.setFont("Helvetica", 12)
    c.setFillColor(colors.black)
    c.drawCentredString(width / 2, height - faixa_altura - 2 * cm, "Promissória Digital – Sistema SemiJoias")

    # --------------------------------------------------------
    # 🔸 Dados do Cliente
    # --------------------------------------------------------
    c.setFillColor(colors.black)
    c.setFont("Helvetica-Bold", 14)
    c.drawString(2 * cm, height - 7.8 * cm, "Dados do Cliente")
    c.line(2 * cm, height - 8.0 * cm, 19 * cm, height - 8.0 * cm)

    c.setFont("Helvetica", 11)
    y = height - 9.0 * cm
    linhas_cliente = [
        f"Nome: {cliente.nome}",
        f"CPF: {cliente.cpf}",
        f"E-mail: {cliente.email}",
        f"Valor Total: R$ {venda.valor_liquido:,.2f}",
        f"Número da Venda: {venda.numero_venda}",
        f"Data de Emissão: {venda.criado_em.strftime('%d/%m/%Y')}"
    ]
    for linha in linhas_cliente:
        c.drawString(2 * cm, y, linha)
        y -= 0.6 * cm

    # --------------------------------------------------------
    # 💰 Condições de Pagamento
    # --------------------------------------------------------
    y -= 0.6 * cm
    c.setFont("Helvetica-Bold", 13)
    c.setFillColor(dourado)
    c.drawString(2 * cm, y, "Condições de Pagamento")
    c.setFillColor(colors.black)
    y -= 0.8 * cm

    c.setFont("Helvetica", 11)
    if parcelas and isinstance(parcelas, list) and len(parcelas) > 0:
        for p in parcelas:
            texto = f"Parcela {p.get('numero')} – Vencimento: {p.get('vencimento')} – R$ {p.get('valor', 0):,.2f}"
            c.drawString(2 * cm, y, texto)
            y -= 0.6 * cm
    else:
        c.drawString(2 * cm, y, "Forma de pagamento: 3x de R$ 150,25 (exemplo ilustrativo)")
        y -= 1.2 * cm

    # --------------------------------------------------------
    # 📝 Declaração de Reconhecimento de Dívida
    # --------------------------------------------------------
    c.setFont("Helvetica-Bold", 13)
    c.setFillColor(dourado)
    c.drawString(2 * cm, y, "Declaração de Reconhecimento de Dívida")
    y -= 0.6 * cm
    c.setFillColor(colors.black)

    style = ParagraphStyle(
        name="Normal",
        fontName="Helvetica",
        fontSize=11,
        leading=14,  # espaçamento entre linhas
    )

    # 🧾 Texto jurídico revisado (sem contrato, com aviso de restrição)
    produto_nome = getattr(venda.itens[0], "nome_produto", "produto adquirido") if getattr(venda, "itens", None) else "produto adquirido"

    texto = (
        f"Declaro que reconheço a dívida referente à compra de semijoias — especificamente do produto {produto_nome} —, "
        "comprometendo-me a quitar o valor conforme as condições acordadas com o vendedor. "
        "Estou ciente de que, em caso de atraso no pagamento, poderão ser adotadas medidas administrativas, "
        "incluindo a inscrição do débito em órgãos de proteção ao crédito."
    )

    p = Paragraph(texto, style)
    p_width, p_height = p.wrap(width - 4 * cm, 5 * cm)
    p.drawOn(c, 2 * cm, y - p_height)
    y -= (p_height + 2.5 * cm)


    # --------------------------------------------------------
    # ✍️ Assinatura + Local e Data
    # --------------------------------------------------------
    c.setFont("Helvetica", 11)
    linha_texto = "_________________________________________"
    assinatura_texto = f"Assinatura do Cliente: {cliente.nome}"

    c.drawCentredString(width / 2, y, linha_texto)
    c.drawCentredString(width / 2, y - 0.7 * cm, assinatura_texto)

    # Local e data (jurídico)
    # 🔠 Tradução automática do mês para português
    meses_pt = {
        "January": "janeiro", "February": "fevereiro", "March": "março",
        "April": "abril", "May": "maio", "June": "junho",
        "July": "julho", "August": "agosto", "September": "setembro",
        "October": "outubro", "November": "novembro", "December": "dezembro"
    }
    mes_en = datetime.now().strftime("%B")
    mes_pt = meses_pt.get(mes_en, mes_en)
    local_assinatura = f"Campo Grande/MS, {datetime.now().strftime('%d de')} {mes_pt} de {datetime.now().strftime('%Y')}"

    c.setFont("Helvetica-Oblique", 10)
    c.setFillColor(colors.black)
    c.drawCentredString(width / 2, y - 1.8 * cm, local_assinatura)

    # --------------------------------------------------------
    # 🕒 Rodapé
    # --------------------------------------------------------
    c.setFillColor(violeta)
    c.rect(0, 0, width, 1.3 * cm, fill=True, stroke=False)
    c.setFillColor(colors.white)
    c.setFont("Helvetica", 10)
    c.drawCentredString(width / 2, 0.5 * cm, "Documento gerado por Rafaela Giorgio Acessórios – Sistema SemiJoias")

    c.showPage()
    try:
        c.save()
    except PermissionError:
        novo_pdf = pdf_path.replace(".pdf", "_copy.pdf")
        print(f"⚠️ Arquivo em uso. Salvando como: {novo_pdf}")
        c.save()

    return pdf_path


# ============================================================
# 2️⃣ ENVIO PARA A API DA CLICKSIGN
# ============================================================

def enviar_para_clicksign(pdf_path: str, venda, cliente, db=None):
    """
    Envia o PDF da promissória para assinatura via Clicksign.
    Faz upload, cria o signatário, vincula ao documento e retorna o link de assinatura.
    """
    try:
        if not CLICKSIGN_API_KEY:
            print("⚠️ API KEY da Clicksign não configurada (.env).")
            return {"assinatura_url": None, "status": "pendente_envio"}

        arquivo_absoluto = os.path.abspath(pdf_path)

        # 1️⃣ Upload do documento (PDF)
        with open(arquivo_absoluto, "rb") as f:
            files = {"document[file]": f}
            data = {
                "access_token": CLICKSIGN_API_KEY,
                "document[auto_close]": True,
                "document[name]": f"Promissória - {cliente.nome}",
                "document[path]": f"/promissorias/{venda.numero_venda}.pdf",
            }
            resp_doc = requests.post(f"{CLICKSIGN_API_BASE}/documents", data=data, files=files)
            resp_doc.raise_for_status()
            document = resp_doc.json().get("document", {})
            document_key = document.get("key")

        if not document_key:
            raise ValueError("Não foi possível obter o document_key da Clicksign.")

        # 2️⃣ Criação (ou busca) do signatário
        signer_data = {
            "access_token": CLICKSIGN_API_KEY,
            "signer[name]": cliente.nome,
            "signer[email]": cliente.email,
            "signer[documentation]": cliente.cpf,
            "signer[has_documentation]": True,
        }
        resp_signer = requests.post(f"{CLICKSIGN_API_BASE}/signers", data=signer_data)
        resp_signer.raise_for_status()
        signer_key = resp_signer.json().get("signer", {}).get("key")

        if not signer_key:
            raise ValueError("Não foi possível criar o signatário na Clicksign.")

        # 3️⃣ Vincular signatário ao documento
        list_data = {
            "access_token": CLICKSIGN_API_KEY,
            "list[document_key]": document_key,
            "list[signer_key]": signer_key,
            "list[sign_as]": "sign",
            "list[message]": f"Olá {cliente.nome}, por favor assine sua promissória digital referente à venda {venda.numero_venda}.",
            "list[send_email]": False,
        }
        resp_list = requests.post(f"{CLICKSIGN_API_BASE}/lists", data=list_data)
        resp_list.raise_for_status()

        # 🔹 Envio do e-mail personalizado com sua marca + auditoria no banco
        try:
            if cliente.email:
                resultado_email = enviar_email_promissoria(
                    cliente.email,
                    cliente.nome,
                    f"https://sandbox.clicksign.com/sign/{document_key}"
                )

                if db:
                    venda.promissoria_email_enviado = resultado_email.get("status") == "enviado"
                    venda.promissoria_email_status = resultado_email.get("status")
                    db.add(venda)
                    db.commit()
        except Exception as e:
            print(f"⚠️ Falha ao registrar auditoria de e-mail: {e}")
            if db:
                venda.promissoria_email_enviado = False
                venda.promissoria_email_status = "erro"
                db.add(venda)
                db.commit()

        # 4️⃣ Geração do link de assinatura (forma moderna)
        resp_link = requests.post(
            f"{CLICKSIGN_API_BASE}/documents/{document_key}/actions",
            json={
                "access_token": CLICKSIGN_API_KEY,
                "action": {"type": "request_signature"},
            },
        )
        resp_link.raise_for_status()

        assinatura_url = f"https://sandbox.clicksign.com/sign/{document_key}"

        print(f"✅ Documento enviado com sucesso para assinatura Clicksign ({document_key})")

        return {
            "document_id": document_key,
            "assinatura_url": assinatura_url,
            "status": "enviado"
        }

    except requests.RequestException as e:
        print(f"⚠️ Erro na requisição Clicksign: {e}")
        return {"assinatura_url": None, "status": "erro_http", "mensagem": str(e)}

    except Exception as e:
        print(f"⚠️ Erro inesperado ao enviar para Clicksign: {e}")
        return {"assinatura_url": None, "status": "erro", "mensagem": str(e)}


# ============================================================
# 3️⃣ FUNÇÃO PRINCIPAL — GERAÇÃO + ENVIO COMPLETO
# ============================================================
def gerar_promissoria_clicksign(venda, cliente, db: requests.Session = None):
    """
    Gera o PDF da promissória, envia à Clicksign e salva os dados na tabela de vendas.
    Retorna dict com caminho do PDF, URL de assinatura, ID do documento e status.
    """
    try:
        # 1️⃣ Gera o PDF localmente
        pdf_path = gerar_promissoria_pdf(venda, cliente)

        # 2️⃣ Envia para Clicksign e obtém link de assinatura
        envio = enviar_para_clicksign(pdf_path, venda, cliente)

        # 3️⃣ Atualiza o registro da venda, se houver sessão ativa
        if db and hasattr(venda, "id"):
            venda.promissoria_pdf_path = pdf_path
            venda.clicksign_document_id = envio.get("document_id")
            venda.promissoria_assinatura_url = envio.get("assinatura_url")
            venda.promissoria_status = envio.get("status", "erro")

            db.add(venda)
            db.commit()
            db.refresh(venda)

        # 4️⃣ Retorno consolidado
        return {
            "pdf_path": pdf_path,
            "document_id": envio.get("document_id"),
            "assinatura_url": envio.get("assinatura_url"),
            "status": envio.get("status", "erro"),
        }

    except Exception as e:
        print(f"⚠️ Erro ao gerar promissória Clicksign: {e}")

        # Marca a venda como erro no envio, se possível
        if db and hasattr(venda, "id"):
            venda.promissoria_status = "erro"
            db.commit()

        return {
            "pdf_path": None,
            "document_id": None,
            "assinatura_url": None,
            "status": "erro",
            "mensagem": str(e),
        }