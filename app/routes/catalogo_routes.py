# ============================================================
# 📦 CATALOGO_ROUTES — Versão Refatorada com Tipo de Usuário
# ============================================================

from fastapi import APIRouter, HTTPException, Query, Depends
from sqlalchemy.orm import Session, joinedload
from typing import List, Optional
from app.database import get_db
from app.models import Produto, ProdutoImagem, Fornecedor
from app.auth.dependencies import get_current_user_optional  

router = APIRouter(prefix="/api/catalogo", tags=["Catálogo Público"])


# =====================================================
# 🧮 Função auxiliar – cálculo de parcelamento
# =====================================================
def calcular_parcelamento(preco_venda: float, parcelas_sem_juros: int = 12):
    if not preco_venda or preco_venda <= 0:
        return {"parcelas_sem_juros": 0, "valor_parcela": 0.0, "texto_parcelamento": ""}
    valor_parcela = round(preco_venda / parcelas_sem_juros, 2)
    texto = (
        f"em até {parcelas_sem_juros}x de R$ {valor_parcela:,.2f} s/ juros 💳"
        .replace(",", "X").replace(".", ",").replace("X", ".")
    )
    return {
        "parcelas_sem_juros": parcelas_sem_juros,
        "valor_parcela": valor_parcela,
        "texto_parcelamento": texto
    }


# =====================================================
# 🔹 GET /api/catalogo – Lista pública (com tipo usuário)
# =====================================================
@router.get("/")
def listar_produtos_publicos(
    db: Session = Depends(get_db),
    busca: Optional[str] = Query(None),
    categoria: Optional[str] = Query(None),
    fornecedor: Optional[str] = Query(None),
    preco_min: Optional[float] = Query(None),
    preco_max: Optional[float] = Query(None),
    current_user: Optional[object] = Depends(get_current_user_optional),
):
    """
    Retorna lista de produtos ativos (catálogo público) com suporte a filtros:
    - busca: termo no nome / código / categoria
    - categoria: filtra por nome da categoria
    - fornecedor: filtra pelo nome/razão social do fornecedor
    - preco_min / preco_max: faixa de preço
    """

    # Base query: produtos ativos
    query = (
        db.query(Produto)
        .options(joinedload(Produto.imagens), joinedload(Produto.fornecedor))
        .filter(Produto.ativo.is_(True))
    )

    # 🔍 Busca genérica
    if busca:
        termo = f"%{busca}%"
        query = query.filter(
            (Produto.nome.ilike(termo))
            | (Produto.codigo_barras.ilike(termo))
            | (Produto.categoria.ilike(termo))
        )

    # 🎯 Categoria
    if categoria:
        query = query.filter(Produto.categoria.ilike(f"%{categoria}%"))

    # 🏷️ Fornecedor (match parcial em nome fantasia ou razão social)
    if fornecedor:
        query = query.join(Fornecedor, isouter=True).filter(
            (Fornecedor.nome_fantasia.ilike(f"%{fornecedor}%"))
            | (Fornecedor.razao_social.ilike(f"%{fornecedor}%"))
            | (Fornecedor.nome.ilike(f"%{fornecedor}%"))
        )

    # 💰 Faixa de preço
    if preco_min:
        query = query.filter(Produto.preco_venda >= preco_min)
    if preco_max:
        query = query.filter(Produto.preco_venda <= preco_max)

    produtos = query.all()
    resultado = []

    for p in produtos:
        # 🖼️ Imagens com URL pública normalizada
        imagens = [img.url_publica for img in p.imagens] if p.imagens else []
        imagem_principal = imagens[0] if imagens else (p.imagem_url or "/static/img/no-image.png")

        # 💳 Parcelamento direto do banco (sem recalcular)
        parcelas = p.parcelas_sem_juros or 1
        valor_parcela = float(p.valor_parcela or (p.preco_venda / parcelas))
        texto_parcelamento = (
            p.texto_parcelamento
            or (
                "💳 À vista"
                if parcelas == 1
                else f"{parcelas}x de R$ {valor_parcela:.2f} sem juros"
            )
        )
        a_vista = p.a_vista or (parcelas == 1)

        # 📸 Contador de imagens extras para mostrar “•••” no card
        total_imagens = len(imagens)

        resultado.append({
            "id": p.id,
            "codigo_interno": p.codigo_interno or "",
            "nome": p.nome or "",
            "descricao": p.descricao or "",
            "categoria": p.categoria or "",
            "codigo_barras": p.codigo_barras or "",
            "preco_venda": float(p.preco_venda or 0),
            "estoque_atual": p.estoque_atual or 0,
            "imagem_url": imagem_principal,
            "fornecedor_nome": (
                getattr(p.fornecedor, "nome_fantasia", None)
                or getattr(p.fornecedor, "razao_social", None)
                or getattr(p.fornecedor, "nome", "")
            ) if p.fornecedor else "",
            "parcelas_sem_juros": parcelas,
            "valor_parcela": valor_parcela,
            "texto_parcelamento": texto_parcelamento,
            "a_vista": a_vista,
            "imagens": imagens,
            "total_imagens": total_imagens,   # 👈 campo novo
            "ativo": p.ativo,
            "empresa_id": p.empresa_id,
        })

    # ✅ Inclui tipo de usuário no retorno
    tipo_usuario = getattr(current_user, "perfil", "visitante") if current_user else "visitante"

    return {"tipo_usuario": tipo_usuario, "produtos": resultado}




# =====================================================
# 🔹 GET /api/catalogo/{id} – Detalhe do produto
# =====================================================
@router.get("/{produto_id}")
def detalhar_produto_publico(produto_id: int, db: Session = Depends(get_db)):
    """
    Retorna os detalhes de um produto específico (público).
    """
    p = (
        db.query(Produto)
        .options(joinedload(Produto.imagens), joinedload(Produto.fornecedor))
        .filter(Produto.id == produto_id, Produto.ativo == True)
        .first()
    )
    if not p:
        raise HTTPException(status_code=404, detail="Produto não encontrado")

    # usa a URL pública normalizada
    imagens = [img.url_publica for img in p.imagens] if p.imagens else []
    imagem_principal = imagens[0] if imagens else (p.imagem_url or "/static/img/no-image.png")

    parcelamento = calcular_parcelamento(p.preco_venda)

    return {
        "id": p.id,
        "codigo_interno": p.codigo_interno or "",
        "nome": p.nome or "",
        "descricao": p.descricao or "",
        "categoria": p.categoria or "",
        "codigo_barras": p.codigo_barras or "",
        "preco_venda": float(p.preco_venda or 0),
        "estoque_atual": p.estoque_atual or 0,
        "imagem_url": imagem_principal,
        "fornecedor_nome": (
            getattr(p.fornecedor, "nome_fantasia", None)
            or getattr(p.fornecedor, "razao_social", None)
            or getattr(p.fornecedor, "nome", "")
        ) if p.fornecedor else "",
        "parcelas_sem_juros": parcelamento["parcelas_sem_juros"],
        "valor_parcela": parcelamento["valor_parcela"],
        "texto_parcelamento": parcelamento["texto_parcelamento"],
        "a_vista": p.a_vista or False,
        "imagens": imagens,
        "ativo": p.ativo,
        "empresa_id": p.empresa_id
    }

# =====================================================
# 🖼️ GET /api/catalogo/{produto_id}/imagens – Galeria pública
# =====================================================
@router.get("/{produto_id}/imagens")
def listar_imagens_publicas(produto_id: int, db: Session = Depends(get_db)):
    """
    Retorna todas as imagens adicionais de um produto público, com URL normalizada.
    """
    p = (
        db.query(Produto)
        .filter(Produto.id == produto_id, Produto.ativo.is_(True))
        .first()
    )
    if not p:
        raise HTTPException(status_code=404, detail="Produto não encontrado ou inativo")

    imgs = (
        db.query(ProdutoImagem)
        .filter(ProdutoImagem.produto_id == produto_id)
        .order_by(ProdutoImagem.ordem.asc().nullsfirst(), ProdutoImagem.id.asc())
        .all()
    )
    return [{"id": i.id, "url_imagem": i.url_publica, "ordem": i.ordem or 0} for i in imgs]
