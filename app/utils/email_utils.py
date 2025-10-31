# ============================================================
# 💌 EMAIL_UTILS.PY — Envio de e-mails personalizados (Gmail SMTP)
# ============================================================
import os
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from dotenv import load_dotenv

load_dotenv()

SMTP_SERVER = os.getenv("SMTP_SERVER", "smtp.gmail.com")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_USER = os.getenv("SMTP_USER")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD")

def enviar_email_promissoria(destinatario: str, nome_cliente: str, link_assinatura: str):
    """
    Envia e-mail personalizado com link de assinatura da promissória via Gmail SMTP.
    """
    try:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = "Assine sua Promissória Digital 💎"
        msg["From"] = f"Rafaela Giorgio Acessórios <{SMTP_USER}>"
        msg["To"] = destinatario

        corpo_html = f"""
        <html>
          <body style="font-family:Arial, sans-serif; color:#333;">
            <h2 style="color:#6f42c1;">Olá, {nome_cliente}!</h2>
            <p>Segue o link para assinatura da sua <strong>Promissória Digital</strong>:</p>
            <p style="margin:20px 0;">
              <a href="{link_assinatura}" style="background-color:#6f42c1;color:#fff;padding:10px 20px;border-radius:8px;text-decoration:none;">
                ✍️ Assinar Documento
              </a>
            </p>
            <p>Este documento foi gerado pela Rafaela Giorgio Acessórios – Sistema SemiJoias.</p>
            <hr>
            <small>Se tiver dúvidas, fale conosco pelo WhatsApp.</small>
          </body>
        </html>
        """

        msg.attach(MIMEText(corpo_html, "html"))

        with smtplib.SMTP(SMTP_SERVER, SMTP_PORT) as server:
            server.starttls()
            server.login(SMTP_USER, SMTP_PASSWORD)
            server.send_message(msg)

        print(f"✅ E-mail enviado com sucesso para {destinatario}")
        return {"status": "enviado", "mensagem": f"E-mail enviado para {destinatario}"}

    except Exception as e:
        print(f"⚠️ Erro ao enviar e-mail: {e}")
        return {"status": "erro", "mensagem": str(e)}
