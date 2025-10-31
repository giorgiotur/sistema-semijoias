# ============================================================
# 🧾 TESTE LOCAL — Geração de Promissória Personalizada
# ============================================================
from app.utils.integracao_clicksign import gerar_promissoria_pdf
from datetime import datetime

# 🔹 Simula dados de venda e cliente
class VendaFake:
    numero_venda = "VENDA-000001"
    valor_liquido = 450.75
    criado_em = datetime.now()

class ClienteFake:
    nome = "Maria Oliveira"
    cpf = "123.456.789-00"
    email = "maria.oliveira@email.com"

# 🔹 Instancia objetos simulados
venda = VendaFake()
cliente = ClienteFake()

# 🔹 Gera o PDF
pdf_path = gerar_promissoria_pdf(venda, cliente)
print(f"✅ PDF gerado com sucesso: {pdf_path}")
