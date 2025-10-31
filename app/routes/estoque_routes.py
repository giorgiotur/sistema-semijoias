from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List

from app import models, schemas
from app.database import get_db
from app.auth import get_current_user
from app.utils.permissoes import verificar_permissao

router = APIRouter(prefix="/estoque", tags=["Estoque"])

PERFIS_EDITORES = ["Master", "Admin", "Vendedor"]

# ============================================================
# 📤 LISTAR ESTOQUE ATUAL
# ============================================================
@router.get("/", response_model=List[schemas.EstoqueOut])
def listar_estoque(
    db: Session = Depends(get_db),
    usuario=Depends(get_current_user)
):
    """
    Retorna a lista de produtos com seus saldos de estoque atuais.
    Apenas da empresa do usuário autenticado.
    """
    estoque = db.query(models.Estoque).filter(
        models.Estoque.empresa_id == usuario.empresa_id
    ).all()
    return estoque


# ============================================================
# ➕➖ MOVIMENTAR ESTOQUE (entrada, saída, ajuste)
# ============================================================
@router.post("/movimentar", status_code=status.HTTP_201_CREATED)
def movimentar_estoque(
    payload: schemas.MovimentacaoEstoqueCreate,
    db: Session = Depends(get_db),
    usuario=Depends(get_current_user)
):
    """
    Realiza uma movimentação de estoque (entrada, saída ou ajuste).
    Apenas usuários autorizados podem alterar.
    """
    verificar_permissao(usuario, PERFIS_EDITORES, empresa_id=payload.empresa_id)

    produto = db.query(models.Produto).filter(
        models.Produto.id == payload.produto_id,
        models.Produto.empresa_id == payload.empresa_id
    ).first()

    if not produto:
        raise HTTPException(status_code=404, detail="Produto não encontrado.")

    estoque = db.query(models.Estoque).filter(
        models.Estoque.produto_id == produto.id,
        models.Estoque.empresa_id == payload.empresa_id
    ).first()

    if not estoque:
        raise HTTPException(status_code=404, detail="Estoque não encontrado para o produto.")

    # Verifica tipo da movimentação
    tipo = payload.tipo
    quantidade = payload.quantidade

    if tipo == "saida" and quantidade > estoque.quantidade_atual:
        raise HTTPException(status_code=400, detail="Estoque insuficiente para saída.")

    estoque_antes = estoque.quantidade_atual

    if tipo == "entrada":
        estoque.quantidade_atual += quantidade
    elif tipo == "saida":
        estoque.quantidade_atual -= quantidade
    elif tipo == "ajuste":
        estoque.quantidade_atual = quantidade
    else:
        raise HTTPException(status_code=400, detail="Tipo de movimentação inválido.")

    estoque.ultima_movimentacao = payload.estoque_depois or estoque.quantidade_atual

    movimentacao = models.MovimentacaoEstoque(
        produto_id=produto.id,
        tipo=tipo,
        quantidade=quantidade,
        motivo=payload.motivo,
        estoque_antes=estoque_antes,
        estoque_depois=estoque.quantidade_atual,
        usuario_id=usuario.id,
        empresa_id=payload.empresa_id
    )

    db.add(movimentacao)
    db.commit()

    return {"mensagem": "Movimentação registrada com sucesso", "estoque_atual": estoque.quantidade_atual}
