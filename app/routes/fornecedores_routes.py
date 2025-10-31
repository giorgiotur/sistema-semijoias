from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import Optional, List

from app import models, schemas
from app.database import get_db
from app.auth.dependencies import get_current_user, get_current_user_optional
from app.utils.permissoes import verificar_permissao

router = APIRouter(prefix="/api/fornecedores", tags=["Fornecedores"])

PERFIS_EDITORES = ["Master", "Admin", "Vendedor"]

# ============================================================
# 📤 LISTAR FORNECEDORES
# ============================================================
@router.get("/listar")
def listar_fornecedores(
    db: Session = Depends(get_db),
    usuario=Depends(get_current_user_optional),
):
    if not usuario or not getattr(usuario, "empresa_id", None):
        return []

    fornecedores = (
        db.query(models.Fornecedor)
        .filter(models.Fornecedor.empresa_id == usuario.empresa_id)
        .order_by(models.Fornecedor.nome_fantasia.asc())
        .all()
    )

    # 🔧 Retorna todos os campos usados pelo frontend
    return [
        {
            "fornecedor_id": f.id,
            "nome_fantasia": f.nome_fantasia,
            "razao_social": f.razao_social,
            "documento": f.cnpj_cpf,
            "telefone": f.telefone,
            "email": f.email,
            "ativo": f.ativo,
            "faixa_1_limite": f.faixa_1_limite,
            "faixa_1_comissao": f.faixa_1_comissao,
            "faixa_2_limite": f.faixa_2_limite,
            "faixa_2_comissao": f.faixa_2_comissao,
            "faixa_3_comissao": f.faixa_3_comissao,
            "observacoes": f.observacoes,
        }
        for f in fornecedores
    ]

# ============================================================
# 📥 CRIAR FORNECEDOR
# ============================================================
@router.post("/criar", status_code=status.HTTP_201_CREATED)
def criar_fornecedor(
    payload: schemas.FornecedorCreate,
    db: Session = Depends(get_db),
    usuario=Depends(get_current_user),
):
    """
    Cadastra um novo fornecedor na empresa do usuário.
    Apenas Master, Admin e Vendedor podem criar.
    """
    verificar_permissao(usuario, PERFIS_EDITORES)

    novo = models.Fornecedor(
        empresa_id=usuario.empresa_id,
        nome_fantasia=payload.nome_fantasia,
        razao_social=payload.razao_social,
        cnpj_cpf=payload.cnpj_cpf,
        telefone=payload.telefone,
        email=payload.email,
        faixa_1_limite=payload.faixa_1_limite,
        faixa_1_comissao=payload.faixa_1_comissao,
        faixa_2_limite=payload.faixa_2_limite,
        faixa_2_comissao=payload.faixa_2_comissao,
        faixa_3_comissao=payload.faixa_3_comissao,
        observacoes=payload.observacoes,
        ativo=payload.ativo,
    )


    db.add(novo)
    db.commit()
    db.refresh(novo)
    return {"message": "Fornecedor criado com sucesso", "id": novo.id}


# ============================================================
# ✏️ ATUALIZAR FORNECEDOR
# ============================================================
@router.put("/{fornecedor_id}")
def atualizar_fornecedor(
    fornecedor_id: int,
    payload: schemas.FornecedorUpdate,
    db: Session = Depends(get_db),
    usuario=Depends(get_current_user),
):
    """
    Atualiza os dados de um fornecedor da empresa.
    Apenas Master, Admin e Vendedor podem editar.
    """
    fornecedor = (
        db.query(models.Fornecedor)
        .filter(
            models.Fornecedor.id == fornecedor_id,
            models.Fornecedor.empresa_id == usuario.empresa_id,
        )
        .first()
    )

    if not fornecedor:
        raise HTTPException(status_code=404, detail="Fornecedor não encontrado.")

    verificar_permissao(usuario, PERFIS_EDITORES)

    for campo, valor in payload.model_dump(exclude_unset=True).items():
        setattr(fornecedor, campo, valor)

    db.commit()
    db.refresh(fornecedor)
    return {"message": "Fornecedor atualizado com sucesso"}


# ============================================================
# 🔍 DETALHAR FORNECEDOR
# ============================================================
@router.get("/{fornecedor_id}")
def obter_fornecedor(
    fornecedor_id: int,
    db: Session = Depends(get_db),
    usuario=Depends(get_current_user),
):
    """
    Retorna os dados completos de um fornecedor.
    """
    fornecedor = (
        db.query(models.Fornecedor)
        .filter(
            models.Fornecedor.id == fornecedor_id,
            models.Fornecedor.empresa_id == usuario.empresa_id,
        )
        .first()
    )

    if not fornecedor:
        raise HTTPException(status_code=404, detail="Fornecedor não encontrado.")
    return fornecedor.__dict__


# ============================================================
# 🗑️ INATIVAR ou EXCLUIR FORNECEDOR (duplo estágio)
# ============================================================
@router.delete("/{fornecedor_id}")
def inativar_ou_excluir_fornecedor(
    fornecedor_id: int,
    db: Session = Depends(get_db),
    usuario=Depends(get_current_user),
):
    """
    1ª chamada → Inativa fornecedor (ativo=False)
    2ª chamada → Exclui fornecedor definitivamente (DELETE)
    Bloqueia se houver produtos vinculados a este fornecedor.
    """
    fornecedor = (
        db.query(models.Fornecedor)
        .filter(
            models.Fornecedor.id == fornecedor_id,
            models.Fornecedor.empresa_id == usuario.empresa_id,
        )
        .first()
    )

    if not fornecedor:
        raise HTTPException(status_code=404, detail="Fornecedor não encontrado.")

    verificar_permissao(usuario, ["Master", "Admin"])

    # ⚠️ Bloqueia exclusão se houver produtos vinculados
    produtos_vinculados = (
        db.query(models.Produto)
        .filter(models.Produto.fornecedor_id == fornecedor_id)
        .count()
    )
    if produtos_vinculados > 0:
        raise HTTPException(
            status_code=400,
            detail=f"Não é possível excluir ou inativar o fornecedor '{fornecedor.nome_fantasia}', pois há produtos vinculados.",
        )

    # 🔁 Se já está inativo → excluir definitivamente
    if not fornecedor.ativo:
        db.delete(fornecedor)
        db.commit()
        return {"message": "Fornecedor excluído definitivamente do banco."}

    # 📴 Se está ativo → apenas inativa
    fornecedor.ativo = False
    db.commit()
    return {"message": "Fornecedor inativado com sucesso."}
