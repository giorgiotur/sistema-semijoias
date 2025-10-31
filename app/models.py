# ============================================================
# 🧱 MODELS COMPLETO — SISTEMA SEMIJOIAS
# ============================================================

from datetime import datetime, date
from sqlalchemy import (
    Column, Integer, Numeric, SmallInteger, String, Float, Date, DateTime,
    Boolean, ForeignKey, Text, UniqueConstraint, func
)
from sqlalchemy.orm import relationship
from app.database import Base
import sqlalchemy as sa

# ============================================================
# 🏢 EMPRESA
# ============================================================
class Empresa(Base):
    __tablename__ = "empresas"

    id = Column(Integer, primary_key=True, index=True)
    tipo_pessoa = Column(String(10), nullable=False, default="juridica")  # fisica | juridica
    nome = Column(String(150), nullable=False)
    email = Column(String(120), nullable=False)
    telefone = Column(String(20), nullable=True)
    cpf = Column(String(14), nullable=True, unique=True, index=True)
    cnpj = Column(String(18), nullable=True, unique=True, index=True)

    # Endereço
    logradouro = Column(String(120), nullable=True)
    numero = Column(String(10), nullable=True)
    bairro = Column(String(80), nullable=True)
    municipio = Column(String(80), nullable=True)
    uf = Column(String(2), nullable=True)
    cep = Column(String(10), nullable=True)

    # Datas
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # 🔗 Relacionamentos
    usuarios = relationship("Usuario", back_populates="empresa", lazy="selectin")
    clientes = relationship("Cliente", back_populates="empresa", lazy="selectin")
    produtos = relationship(
        "Produto",
        back_populates="empresa",
        lazy="selectin",
        cascade="all, delete-orphan"
    )


# ============================================================
# 👤 USUÁRIO
# ============================================================
class Usuario(Base):
    __tablename__ = "usuarios"

    id = Column(Integer, primary_key=True, index=True)
    nome = Column(String(120), nullable=False)
    email = Column(String(120), unique=True, nullable=False, index=True)
    senha_hash = Column(String(255), nullable=False)

    perfil = Column(String(20), nullable=False, default="Vendedor", index=True)  # Master | Admin | Vendedor | Cliente
    precisa_trocar_senha = Column(Boolean, default=True)
    ativo = Column(Boolean, default=True)

    empresa_id = Column(Integer, ForeignKey("empresas.id", ondelete="SET NULL"), nullable=True)
    empresa = relationship("Empresa", back_populates="usuarios")

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())


# ============================================================
# 🧍 CLIENTE
# ============================================================
class Cliente(Base):
    __tablename__ = "clientes"

    id = Column(Integer, primary_key=True, index=True)
    empresa_id = Column(Integer, ForeignKey("empresas.id"), nullable=False)

    # Dados pessoais
    nome = Column(String(120), nullable=False)
    cpf = Column(String(14), nullable=False, unique=True, index=True)
    data_nascimento = Column(Date, nullable=True)
    email = Column(String(120), nullable=False)
    telefone = Column(String(20), nullable=True)

    # Endereço
    cep = Column(String(10), nullable=True)
    logradouro = Column(String(120), nullable=True)
    numero = Column(String(10), nullable=True)
    bairro = Column(String(80), nullable=True)
    cidade = Column(String(80), nullable=True)
    uf = Column(String(2), nullable=True)

    # Integração Asaas
    cus_id = Column(String(64), nullable=True, index=True)  # 🧩 customer_id Asaas
    sincronizado_asaas = Column(Boolean, default=False)
    data_sincronizacao = Column(Date, nullable=True)

    ativo = Column(Boolean, default=True)

    # 🔗 Relacionamentos
    empresa = relationship("Empresa", back_populates="clientes")
    vendas = relationship("Venda", back_populates="cliente", lazy="selectin")


# ============================================================
# 💎 PRODUTO — versão final alinhada com schemas e rotas
# ============================================================
class Produto(Base):
    __tablename__ = "produtos"
    __table_args__ = (
        sa.UniqueConstraint("empresa_id", name="uq_sequencias_empresa"),
    )

    # 🔑 Identificador
    id = Column(Integer, primary_key=True, index=True)

    # 🔢 Código interno sequencial da empresa
    codigo_interno = Column(String(20), nullable=False, index=True)

    # 🏷️ Dados principais
    nome = Column(String(150), nullable=False)
    descricao = Column(Text, nullable=True)
    categoria = Column(String(80), nullable=True)

    # 🧾 Código de barras (EAN / QR)
    codigo_barras = Column(String(64), nullable=True, unique=True, index=True)

    # 💰 Preço de venda e estoque
    preco_venda = Column(Float, nullable=False, default=0.0)
    estoque_atual = Column(Integer, nullable=False, default=0)

    # 🟢 Status do produto (ativo/inativo)
    ativo = Column(Boolean, default=True)

    # 🖼️ Imagem principal (opcional)
    imagem_url = Column(String(300), nullable=True)

    # 💳 Parcelamento
    parcelas_sem_juros = Column(Integer, default=1)
    valor_parcela = Column(Numeric(10, 2), nullable=True)
    texto_parcelamento = Column(String(255), nullable=True)
    a_vista = Column(Boolean, default=False)

    # 🤝 Relacionamentos principais
    fornecedor_id = Column(Integer, ForeignKey("fornecedores.id"), nullable=True)
    fornecedor = relationship("Fornecedor", back_populates="produtos")

    empresa_id = Column(Integer, ForeignKey("empresas.id"), nullable=False)
    empresa = relationship("Empresa", back_populates="produtos")

    # 🔗 Relacionamentos adicionais
    itens_venda = relationship("ItemVenda", back_populates="produto")
    estoque = relationship(
        "Estoque",
        back_populates="produto",
        uselist=False,
        cascade="all, delete-orphan"
    )
    movimentacoes = relationship(
        "MovimentacaoEstoque",
        back_populates="produto",
        cascade="all, delete-orphan"
    )

    # 🎠 Relacionamento com imagens do carrossel
    imagens = relationship(
        "ProdutoImagem",
        back_populates="produto",
        cascade="all, delete-orphan",
        lazy="joined"
    )

    # 🕓 Controle de datas
    criado_em = Column(DateTime(timezone=True), server_default=func.now())
    atualizado_em = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


# ============================================================
# 🖼️ PRODUTO IMAGEM — imagens adicionais para o carrossel
# ============================================================
class ProdutoImagem(Base):
    __tablename__ = "produto_imagens"

    id = Column(Integer, primary_key=True, index=True)
    produto_id = Column(Integer, ForeignKey("produtos.id", ondelete="CASCADE"))
    # 🖼️ Armazena apenas o nome do arquivo físico (ex: "abc123.jpg")
    url_imagem = Column(String(255), nullable=False)
    ordem = Column(SmallInteger, default=0)
    destino_id = Column(Integer, index=True, nullable=True)
    created_by_user_id = Column(Integer, index=True, nullable=True)
    criado_em = Column(DateTime(timezone=True), server_default=func.now())

    # 🔗 Relacionamento reverso
    produto = relationship("Produto", back_populates="imagens")

    # 💡 Propriedade utilitária para obter a URL pública
    @property
    def url_publica(self) -> str:
        """Retorna o caminho público completo para servir a imagem."""
        if not self.url_imagem:
            return "/static/img/sem-foto.png"
        if self.url_imagem.startswith("/static/"):
            return self.url_imagem
        return f"/static/uploads/produtos/{self.url_imagem}"
    
# ============================================================
# 🧾 MODELO: AuditoriaProduto
# ============================================================
class AuditoriaProduto(Base):
    __tablename__ = "auditoria_produto"

    id = Column(Integer, primary_key=True, index=True)
    usuario_id = Column(Integer, ForeignKey("usuarios.id"), nullable=True)
    empresa_id = Column(Integer, ForeignKey("empresas.id"), nullable=False)
    produto_id = Column(Integer, ForeignKey("produtos.id"), nullable=True)
    acao = Column(String(50), nullable=False)
    descricao = Column(Text, nullable=True)
    data_hora = Column(DateTime, default=datetime.utcnow)


# ============================================================
# 🧾 FORNECEDOR
# ============================================================
class Fornecedor(Base):
    __tablename__ = "fornecedores"

    id = Column(Integer, primary_key=True, index=True)

    # 🏢 Empresa relacionada
    empresa_id = Column(Integer, ForeignKey("empresas.id"), nullable=False)

    # 📇 Dados principais
    nome_fantasia = Column(String(150), nullable=False)
    razao_social = Column(String(150), nullable=True)
    cnpj_cpf = Column(String(20), nullable=True, index=True)
    telefone = Column(String(20), nullable=True)
    email = Column(String(120), nullable=True)

    # 💰 Faixas de comissão (limite e percentual)
    faixa_1_limite = Column(Float, nullable=False, default=1000)
    faixa_1_comissao = Column(Float, nullable=False, default=20)
    faixa_2_limite = Column(Float, nullable=False, default=5000)
    faixa_2_comissao = Column(Float, nullable=False, default=25)
    faixa_3_comissao = Column(Float, nullable=False, default=30)

    # 🗒️ Informações adicionais
    observacoes = Column(Text, nullable=True)
    ativo = Column(Boolean, nullable=False, default=True)

    # 🕒 Controle de tempo
    criado_em = Column(DateTime(timezone=True), server_default=func.now())
    atualizado_em = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    # 🔗 Relacionamentos
    produtos = relationship("Produto", back_populates="fornecedor")

# ============================================================
# 📦 ESTOQUE
# ============================================================
class Estoque(Base):
    __tablename__ = "estoques"

    id = Column(Integer, primary_key=True, index=True)
    produto_id = Column(Integer, ForeignKey("produtos.id", ondelete="CASCADE"), nullable=False, unique=True)
    quantidade_atual = Column(Integer, nullable=False, default=0)
    quantidade_minima = Column(Integer, nullable=False, default=0)
    ultima_movimentacao = Column(DateTime(timezone=True), server_default=func.now())

    empresa_id = Column(Integer, ForeignKey("empresas.id"), nullable=False)

    produto = relationship("Produto", back_populates="estoque")


# ============================================================
# 🔁 MOVIMENTAÇÃO DE ESTOQUE
# ============================================================
class MovimentacaoEstoque(Base):
    __tablename__ = "movimentacoes_estoque"

    id = Column(Integer, primary_key=True, index=True)
    produto_id = Column(Integer, ForeignKey("produtos.id", ondelete="CASCADE"), nullable=False)
    tipo = Column(String(10), nullable=False)  # entrada | saida | ajuste
    quantidade = Column(Integer, nullable=False, default=0)
    motivo = Column(String(255), nullable=True)

    estoque_antes = Column(Integer, nullable=False, default=0)
    estoque_depois = Column(Integer, nullable=False, default=0)

    data = Column(DateTime(timezone=True), server_default=func.now())
    usuario_id = Column(Integer, ForeignKey("usuarios.id"), nullable=True)
    empresa_id = Column(Integer, ForeignKey("empresas.id"), nullable=False)

    produto = relationship("Produto", back_populates="movimentacoes")


# ============================================================
# 💎 VENDA — modelo completo com integração Asaas + Clicksign
# ============================================================
from decimal import Decimal
from sqlalchemy import Enum as SqlEnum, CheckConstraint

StatusVendaEnum = SqlEnum(
    "rascunho",
    "aguardando_pagamento",
    "pago_parcial",
    "pago",
    "cancelado",
    name="status_venda_enum"
)

# ============================================================
# 💳 Enum — Tipos de Pagamento Padronizados
# ============================================================
TipoPagamentoEnum = SqlEnum(
    "boleto_asaas",   # cobrança parcelada ou à vista via Asaas (BOLETO)
    "cartao_asaas",   # cobrança via Asaas (CREDIT_CARD)
    "pix_asaas",      # cobrança à vista via Asaas (PIX)
    "avista",         # pagamento direto local (pix ou dinheiro)
    "permuta",        # sem integração Asaas
    name="tipo_pagamento_enum"
)

class Venda(Base):
    __tablename__ = "vendas"

    id = Column(Integer, primary_key=True, index=True)
    numero_venda = Column(String(30), unique=True, index=True, nullable=False)

    empresa_id = Column(Integer, ForeignKey("empresas.id"), nullable=False, index=True)
    cliente_id = Column(Integer, ForeignKey("clientes.id"), nullable=False, index=True)
    usuario_id = Column(Integer, ForeignKey("usuarios.id"), nullable=True)

    # 💰 Totais
    valor_bruto = Column(Numeric(12, 2), nullable=False, default=0)
    desconto_valor = Column(Numeric(12, 2), nullable=False, default=0)
    desconto_percentual = Column(Numeric(5, 2), nullable=True, default=0)
    valor_liquido = Column(Numeric(12, 2), nullable=False, default=0)

    # 💳 Pagamento
    tipo_pagamento = Column(TipoPagamentoEnum, nullable=False, index=True)
    status = Column(StatusVendaEnum, nullable=False, default="rascunho", index=True)

    # 🧩 Integração Asaas
    asaas_customer_id = Column(String(80), nullable=True)
    asaas_payment_id = Column(String(80), nullable=True, index=True)
    asaas_invoice_url = Column(Text, nullable=True)
    asaas_qr_code = Column(Text, nullable=True)               # Código PIX em texto/base64
    asaas_qr_code_url = Column(String(255), nullable=True)    # URL da imagem QRCode (API Asaas)
    asaas_qr_code_img = Column(Text, nullable=True)           # Imagem base64 opcional

    # 💠 Campos complementares — Entrada e Saldo (Asaas)
    valor_entrada = Column(Numeric(12, 2), nullable=True)
    tipo_entrada = Column(String(20), nullable=True)  # pix, dinheiro, boleto
    asaas_entrada_id = Column(String(100), nullable=True)

    # 🔹 Dados PIX / QR da entrada
    asaas_qr_code_entrada = Column(Text, nullable=True)
    asaas_qr_code_url_entrada = Column(String(255), nullable=True)
    asaas_qr_code_img_entrada = Column(Text, nullable=True)

    # 🔹 Dados PIX / QR do saldo
    asaas_qr_code_saldo = Column(Text, nullable=True)
    asaas_qr_code_url_saldo = Column(String(255), nullable=True)
    asaas_qr_code_img_saldo = Column(Text, nullable=True)


    # 💳 Controle de Parcelamento Asaas (Etapa 4.1)
    parcelas_count = Column(Integer, nullable=True)
    valor_parcela = Column(Float, nullable=True)
    installment_link = Column(String(255), nullable=True)

    # 📝 Promissória / Clicksign
    gerar_promissoria = Column(Boolean, nullable=False, default=False)
    clicksign_document_id = Column(String(80), nullable=True, index=True)
    promissoria_pdf_path = Column(Text, nullable=True)
    promissoria_assinatura_url = Column(Text, nullable=True)
    # 🔽 define 'pendente_envio' como padrão para auditoria/fluxo
    promissoria_status = Column(String(30), nullable=False, server_default="pendente_envio")

    # 📧 Auditoria de envio de e-mail da promissória
    promissoria_email_enviado = Column(Boolean, nullable=False, default=False)
    promissoria_email_status = Column(String(50), nullable=True)

    observacoes = Column(Text, nullable=True)
    criado_em = Column(DateTime(timezone=True), server_default=func.now())
    atualizado_em = Column(DateTime(timezone=True), onupdate=func.now())

    # 🔗 Relacionamentos
    cliente = relationship("Cliente", back_populates="vendas")
    empresa = relationship("Empresa")
    usuario = relationship("Usuario")
    itens = relationship("ItemVenda", back_populates="venda", cascade="all, delete-orphan")

    # -----------------------------
    # 🧮 Utilitário de cálculo
    # -----------------------------
    def recalcular_totais(self):
        bruto = Decimal("0.00")
        for it in self.itens or []:
            bruto += (Decimal(it.valor_unitario) or 0) * (it.quantidade or 0)
        self.valor_bruto = bruto
        self.valor_liquido = max(bruto - (self.desconto_valor or 0), 0)

    __table_args__ = (
        CheckConstraint("valor_bruto >= 0", name="ck_vendas_valor_bruto_nonneg"),
        CheckConstraint("desconto_valor >= 0", name="ck_vendas_desconto_nonneg"),
        CheckConstraint("valor_liquido >= 0", name="ck_vendas_valor_liquido_nonneg"),
    )


# ============================================================
# 📦 ITEM DA VENDA — versão integrada
# ============================================================
class ItemVenda(Base):
    __tablename__ = "itens_venda"

    id = Column(Integer, primary_key=True, index=True)
    venda_id = Column(Integer, ForeignKey("vendas.id", ondelete="CASCADE"), nullable=False, index=True)
    produto_id = Column(Integer, ForeignKey("produtos.id"), nullable=False, index=True)
    fornecedor_id = Column(Integer, ForeignKey("fornecedores.id"), nullable=True)

    nome_produto = Column(String(150), nullable=True)
    quantidade = Column(Integer, nullable=False, default=1)
    valor_unitario = Column(Numeric(12, 2), nullable=False, default=0)
    subtotal = Column(Numeric(12, 2), nullable=False, default=0)

    comissao = Column(Float, nullable=True)
    lucro_liquido = Column(Float, nullable=True)
    criado_em = Column(DateTime(timezone=True), server_default=func.now())

    # 🔗 Relacionamentos
    venda = relationship("Venda", back_populates="itens")
    produto = relationship("Produto", back_populates="itens_venda")
    fornecedor = relationship("Fornecedor")

    def sync_subtotal(self):
        self.subtotal = (self.valor_unitario or 0) * (self.quantidade or 0)

    __table_args__ = (
        CheckConstraint("quantidade > 0", name="ck_itens_quantidade_pos"),
        CheckConstraint("valor_unitario >= 0", name="ck_itens_valor_unit_nonneg"),
        CheckConstraint("subtotal >= 0", name="ck_itens_subtotal_nonneg"),
    )


# ============================================================
# 🔢 SEQUÊNCIA DE CÓDIGOS INTERNOS (por empresa)
# ============================================================

class SequenciaProduto(Base):
    __tablename__ = "sequencias_produto"

    id = Column(Integer, primary_key=True, index=True)
    empresa_id = Column(Integer, ForeignKey("empresas.id"), nullable=False)
    ultimo_numero = Column(Integer, nullable=False, default=0)