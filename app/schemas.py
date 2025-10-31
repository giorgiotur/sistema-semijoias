from datetime import date, datetime
from typing import List, Optional, Literal
from pydantic import BaseModel, EmailStr, Field, ConfigDict


# =====================================================
# 🏢 EMPRESA
# =====================================================
class EmpresaBase(BaseModel):
    tipo_pessoa: Literal["fisica", "juridica"] = "juridica"
    nome: str
    email: EmailStr
    telefone: Optional[str] = None
    cpf: Optional[str] = None
    cnpj: Optional[str] = None
    logradouro: Optional[str] = None
    numero: Optional[str] = None
    bairro: Optional[str] = None
    municipio: Optional[str] = None
    uf: Optional[str] = None
    cep: Optional[str] = None


class EmpresaCreate(EmpresaBase):
    pass


class EmpresaOut(EmpresaBase):
    id: int
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


# =====================================================
# 👤 USUÁRIO
# =====================================================
class UsuarioBase(BaseModel):
    nome: str
    email: EmailStr
    perfil: Literal["Master", "Admin", "Vendedor", "Cliente"] = "Vendedor"
    empresa_id: Optional[int] = None
    ativo: bool = True


class UsuarioCreate(UsuarioBase):
    senha: str = Field(default="123456", description="Senha padrão inicial")
    precisa_trocar_senha: bool = True


class AlterarSenha(BaseModel):
    senha_atual: str
    nova_senha: str
    confirmar_senha: str


class UsuarioOut(UsuarioBase):
    id: int
    precisa_trocar_senha: bool
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


# =====================================================
# 🧍 CLIENTE
# =====================================================
class ClienteBase(BaseModel):
    nome: str
    cpf: str
    data_nascimento: Optional[date] = None
    email: EmailStr
    telefone: Optional[str] = None
    cep: Optional[str] = None
    logradouro: Optional[str] = None     # usado no banco
    endereco: Optional[str] = None       # alias usado no frontend
    numero: Optional[str] = None
    bairro: Optional[str] = None
    cidade: Optional[str] = None
    uf: Optional[str] = None


class ClienteCreate(BaseModel):
    nome: str
    cpf: str
    email: EmailStr
    telefone: str
    cep: str
    logradouro: str
    numero: str
    bairro: Optional[str] = None
    cidade: str
    uf: str
    data_nascimento: Optional[date] = None  # ← tipo date
    empresa_id: Optional[int] = None


class ClienteUpdate(ClienteBase):
    ativo: Optional[bool] = True


class ClienteOut(ClienteBase):
    id: int
    empresa_id: int
    cus_id: Optional[str] = None
    sincronizado_asaas: bool
    data_sincronizacao: Optional[date] = None
    ativo: bool

    model_config = ConfigDict(from_attributes=True)


# ============================================================
# 💎 PRODUTO — versão atualizada com parcelamento e carrossel
# ============================================================
class ProdutoImagemBase(BaseModel):
    """Schema base para imagens adicionais do produto (carrossel)."""
    url_imagem: str
    ordem: Optional[int] = None


class ProdutoImagemOut(ProdutoImagemBase):
    """Retorno de imagens vinculadas ao produto."""
    id: int
    produto_id: int
    criado_em: Optional[datetime] = None

    # 🧾 Campos adicionais de auditoria e contexto
    created_by_user_id: Optional[int] = None
    destino_id: Optional[int] = None

    model_config = ConfigDict(from_attributes=True)


class ProdutoBase(BaseModel):
    """Campos compartilhados entre criação e leitura."""
    codigo_interno: Optional[str] = Field(
        None,
        example="00027",
        description="Código interno sequencial gerado automaticamente pelo sistema."
    )
    nome: str = Field(..., example="Brinco dourado folheado 18k")
    descricao: Optional[str] = Field(None, example="Peça antialérgica com pedras de zircônia")
    categoria: Optional[str] = Field(None, example="Brincos")
    codigo_barras: Optional[str] = Field(None, example="7891234567890")
    preco_venda: float = Field(0.0, example=79.90)
    estoque_atual: Optional[int] = Field(0, example=10)
    imagem_url: Optional[str] = None
    fornecedor_id: Optional[int] = None
    ativo: Optional[bool] = True
    empresa_id: Optional[int] = None

    # 💳 Campos de parcelamento
    parcelas_sem_juros: Optional[int] = Field(1, example=12)
    valor_parcela: Optional[float] = Field(None, example=7.49)
    texto_parcelamento: Optional[str] = Field(None, example="12x de R$ 7,49 sem juros")
    a_vista: Optional[bool] = Field(False, example=False)


class ProdutoCreate(ProdutoBase):
    """Schema usado para cadastrar novo produto."""
    pass


class ProdutoUpdate(ProdutoBase):
    """Schema usado para atualizar produto."""
    pass


class ProdutoOut(ProdutoBase):
    """Schema de retorno completo com fornecedor e imagens."""
    id: int
    empresa_id: int
    fornecedor_nome: Optional[str] = None
    criado_em: Optional[datetime] = None
    atualizado_em: Optional[datetime] = None

    # 🎠 Lista de imagens vinculadas
    imagens: List[ProdutoImagemOut] = Field(default_factory=list)

    model_config = ConfigDict(from_attributes=True)


class ProdutoResponse(BaseModel):
    """Schema usado apenas para resposta tipada do Swagger."""
    mensagem: str = "Produto cadastrado com sucesso! 🎉"
    produto: ProdutoOut



# ==========================================================
# 🧾 FORNECEDOR (Corrigido para Pydantic v2)
# ==========================================================
class FornecedorBase(BaseModel):
    nome_fantasia: str
    razao_social: Optional[str] = None
    cnpj_cpf: Optional[str] = None
    telefone: Optional[str] = None
    email: Optional[str] = None
    faixa_1_limite: Optional[float] = 1000
    faixa_1_comissao: Optional[float] = 20
    faixa_2_limite: Optional[float] = 5000
    faixa_2_comissao: Optional[float] = 25
    faixa_3_comissao: Optional[float] = 30
    observacoes: Optional[str] = None
    ativo: Optional[bool] = True


class FornecedorCreate(FornecedorBase):
    pass


class FornecedorUpdate(FornecedorBase):
    pass


class FornecedorOut(FornecedorBase):
    id: int
    empresa_id: int
    criado_em: Optional[datetime] = None
    atualizado_em: Optional[datetime] = None
    nome: Optional[str] = None  # campo adicional usado pelo frontend

    model_config = ConfigDict(from_attributes=True)

    def model_post_init(self, __context):
        """Popula o campo 'nome' com o valor de 'nome_fantasia'"""
        if not self.nome and hasattr(self, "nome_fantasia"):
            self.nome = self.nome_fantasia

# =====================================================
# 📦 ESTOQUE
# =====================================================
class EstoqueOut(BaseModel):
    id: int
    produto_id: int
    quantidade_atual: int
    quantidade_minima: int
    ultima_movimentacao: datetime
    empresa_id: int

    model_config = ConfigDict(from_attributes=True)

# =====================================================
# 🔁 MOVIMENTAÇÃO DE ESTOQUE
# =====================================================
class MovimentacaoEstoqueBase(BaseModel):
    produto_id: int
    tipo: Literal["entrada", "saida", "ajuste"]
    quantidade: int
    motivo: Optional[str] = None


class MovimentacaoEstoqueCreate(MovimentacaoEstoqueBase):
    empresa_id: int
    usuario_id: Optional[int] = None
    estoque_antes: Optional[int] = None
    estoque_depois: Optional[int] = None


class MovimentacaoEstoqueOut(MovimentacaoEstoqueBase):
    id: int
    estoque_antes: int
    estoque_depois: int
    data: datetime
    usuario_id: Optional[int] = None
    empresa_id: int

    model_config = ConfigDict(from_attributes=True)

# =====================================================
# 📦 ITEM VENDA (ATUALIZADO)
# =====================================================
class ItemVendaBase(BaseModel):
    produto_id: int
    quantidade: int = 1
    valor_unitario: float
    subtotal: float
    nome_produto: Optional[str] = None
    comissao: Optional[float] = None
    lucro_liquido: Optional[float] = None


class ItemVendaCreate(ItemVendaBase):
    pass


class ItemVendaOut(ItemVendaBase):
    id: int
    produto: Optional[ProdutoOut] = None

    model_config = ConfigDict(from_attributes=True)


# =====================================================
# 🧾 VENDA (ATUALIZADA)
# =====================================================
class VendaBase(BaseModel):
    cliente_id: int
    empresa_id: int
    usuario_id: Optional[int] = None

    # 💰 Valores
    valor_bruto: Optional[float] = 0
    desconto_percentual: Optional[float] = 0
    desconto_valor: Optional[float] = 0
    valor_liquido: Optional[float] = 0
    valor_total: Optional[float] = 0

    # 💳 Pagamento
    tipo_pagamento: Optional[str] = None
    tipo_entrada: Optional[str] = None
    valor_entrada: Optional[float] = 0
    parcelas: Optional[int] = 1
    cliente_dara_entrada: Optional[bool] = False
    gerar_promissoria: Optional[bool] = False

    # 🧾 Outros
    status_pagamento: Optional[str] = "pendente"
    data_pagamento: Optional[datetime] = None
    observacoes: Optional[str] = None


class VendaCreate(VendaBase):
    tipo_pagamento: Optional[str] = None
    tipo_entrada: Optional[str] = None        # ✅ garante herança explícita
    valor_entrada: Optional[float] = 0
    parcelas: Optional[int] = 1
    cliente_dara_entrada: Optional[bool] = False
    gerar_promissoria: Optional[bool] = False
    itens: List[ItemVendaCreate] = Field(default_factory=list)


from decimal import Decimal

class VendaOut(BaseModel):
    id: int
    numero_venda: str
    empresa_id: int
    cliente_id: int
    usuario_id: Optional[int] = None

    # 💰 Totais
    valor_bruto: Decimal
    desconto_valor: Decimal
    desconto_percentual: Decimal
    valor_liquido: Decimal

    # 💳 Pagamento
    tipo_pagamento: str
    status: str

    # 💠 Entrada e saldo
    valor_entrada: Optional[Decimal] = None
    tipo_entrada: Optional[str] = None

    # 🔗 Integração Asaas (com campos completos)
    asaas_customer_id: Optional[str] = None
    asaas_payment_id: Optional[str] = None
    asaas_invoice_url: Optional[str] = None

    # 🧾 QR Codes principais
    asaas_qr_code: Optional[str] = None
    asaas_qr_code_url: Optional[str] = None
    asaas_qr_code_img: Optional[str] = None

    # 💠 QR Codes específicos (entrada e saldo)
    asaas_qr_code_entrada: Optional[str] = None
    asaas_qr_code_url_entrada: Optional[str] = None
    asaas_qr_code_img_entrada: Optional[str] = None
    asaas_qr_code_saldo: Optional[str] = None
    asaas_qr_code_url_saldo: Optional[str] = None
    asaas_qr_code_img_saldo: Optional[str] = None

    # 💳 Parcelas
    parcelas_count: Optional[int] = None
    valor_parcela: Optional[float] = None
    installment_link: Optional[str] = None

    # 📝 Promissória / Clicksign
    gerar_promissoria: Optional[bool] = False
    promissoria_assinatura_url: Optional[str] = None
    promissoria_status: Optional[str] = None

    # 📋 Auditoria
    observacoes: Optional[str] = None
    criado_em: datetime
    atualizado_em: Optional[datetime] = None

    # 👤 Relacionamentos
    cliente: Optional["ClienteOut"] = None
    itens: List[ItemVendaOut] = Field(default_factory=list)

    model_config = ConfigDict(from_attributes=True)




# =====================================================
# ClienteOut (importado tardiamente para evitar erro circular)
# =====================================================
from .schemas import ClienteOut
VendaOut.model_rebuild()

# =====================================================
# 🔐 AUTENTICAÇÃO E LOGIN
# =====================================================
class AuthLoginIn(BaseModel):
    email: EmailStr
    senha: str


class UsuarioOut(BaseModel):
    id: int
    nome: str
    email: EmailStr
    perfil: str
    empresa_id: int | None = None

    model_config = ConfigDict(from_attributes=True)


class AuthLoginOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    status: Literal["ok", "alterar_senha"]
    usuario: UsuarioOut

    model_config = ConfigDict(from_attributes=True)
