# ============================================================
# 👤 USUÁRIOS ROUTES — CRIAÇÃO, ALTERAÇÃO DE SENHA E LISTAGEM
# ============================================================
import re
from fastapi import APIRouter, Depends, Form, HTTPException, status
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session
from app.database import get_db
from app import models, schemas
from app.auth.hashing import Hash
from app.auth.dependencies import get_current_user

router = APIRouter(prefix="/usuarios", tags=["Usuários"])


# ============================================================
# 👤 Retorna o usuário autenticado (/usuarios/me)
# ============================================================
@router.get("/me", response_model=schemas.UsuarioOut)
def get_usuario_logado(current_user=Depends(get_current_user)):
    """
    Retorna os dados do usuário autenticado.
    Requer token JWT válido.
    """
    return current_user


# ============================================================
# ➕ CRIAR USUÁRIO (apenas Master/Admin)
# ============================================================
@router.post("/criar", response_model=schemas.UsuarioOut, status_code=status.HTTP_201_CREATED)
def criar_usuario(
    dados: schemas.UsuarioCreate,
    db: Session = Depends(get_db),
    usuario=Depends(get_current_user)
):
    """
    Cria novo usuário do sistema:
    - Master pode criar usuários para qualquer empresa.
    - Admin pode criar apenas para sua própria empresa.
    - Usuário é criado com senha padrão "123456" e precisa trocar no primeiro login.
    """

    # 🔐 Controle de permissão
    if usuario.perfil not in ("Master", "Admin"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Apenas usuários Master ou Admin podem criar outros usuários."
        )

    # 🔹 Controle de empresa
    if usuario.perfil == "Admin":
        dados.empresa_id = usuario.empresa_id

    # 🔹 Impede admin de criar outro Master
    if usuario.perfil == "Admin" and dados.perfil == "Master":
        raise HTTPException(status_code=403, detail="Admins não podem criar usuários com perfil Master.")

    # 🔎 Verifica se já existe e-mail
    usuario_existente = db.query(models.Usuario).filter(models.Usuario.email == dados.email).first()
    if usuario_existente:
        raise HTTPException(status_code=400, detail="Já existe um usuário com este e-mail.")

    # 💾 Cria novo usuário
    senha_hash = Hash.bcrypt("123456")
    novo_usuario = models.Usuario(
        nome=dados.nome,
        email=dados.email,
        senha_hash=senha_hash,
        perfil=dados.perfil,
        empresa_id=dados.empresa_id,
        ativo=True,
        precisa_trocar_senha=True
    )

    db.add(novo_usuario)
    db.commit()
    db.refresh(novo_usuario)

    return novo_usuario


# ============================================================
# 🔑 ALTERAR SENHA (Primeiro acesso - sem token JWT)
# ============================================================
@router.post("/alterar-senha")
def alterar_senha(
    email: str = Form(None),
    senha_atual: str = Form(...),
    nova_senha: str = Form(...),
    confirmar_senha: str = Form(...),
    db: Session = Depends(get_db),
):
    """
    Permite que o usuário altere a senha padrão (123456) sem autenticação JWT.
    Usado na tela de primeiro acesso.
    """

    # 🔎 Busca usuário pelo e-mail informado
    usuario = db.query(models.Usuario).filter(models.Usuario.email == email).first()
    if not usuario:
        raise HTTPException(status_code=404, detail="Usuário não encontrado.")

    # 1️⃣ Verifica se a senha atual está correta
    if not Hash.verify(usuario.senha_hash, senha_atual):
        raise HTTPException(status_code=400, detail="Senha atual incorreta.")

    # 2️⃣ Valida nova senha
    if nova_senha != confirmar_senha:
        raise HTTPException(status_code=400, detail="As senhas não coincidem.")

    padrao = re.compile(r"^(?=.*[A-Z])(?=.*\d)(?=.*[^A-Za-z0-9]).{8,}$")
    if not padrao.match(nova_senha):
        raise HTTPException(
            status_code=400,
            detail="A nova senha deve ter pelo menos 8 caracteres, uma letra maiúscula, um número e um caractere especial.",
        )

    # 3️⃣ Atualiza senha e marca como já alterada
    usuario.senha_hash = Hash.bcrypt(nova_senha)
    usuario.precisa_trocar_senha = False
    db.commit()
    db.refresh(usuario)

    # ✅ Retorno completo para o frontend
    return {
        "message": "Senha alterada com sucesso. Faça login novamente.",
        "precisa_trocar_senha": usuario.precisa_trocar_senha,
        "usuario": usuario.nome,
        "email": usuario.email,
    }


# ============================================================
# 📋 LISTAR USUÁRIOS
# ============================================================
@router.get("/", response_model=list[schemas.UsuarioOut])
def listar_usuarios(db: Session = Depends(get_db), usuario=Depends(get_current_user)):
    """
    Lista usuários:
    - Master vê todos.
    - Admin vê apenas os da própria empresa.
    - Demais perfis não têm acesso.
    """
    if usuario.perfil == "Master":
        usuarios = db.query(models.Usuario).all()
    elif usuario.perfil == "Admin":
        usuarios = db.query(models.Usuario).filter(models.Usuario.empresa_id == usuario.empresa_id).all()
    else:
        raise HTTPException(status_code=403, detail="Acesso negado.")

    return usuarios


# ============================================================
# 🧩 DETALHAR USUÁRIO POR ID
# ============================================================
@router.get("/{usuario_id}", response_model=schemas.UsuarioOut)
def obter_usuario(usuario_id: int, db: Session = Depends(get_db), usuario=Depends(get_current_user)):
    """
    Retorna dados de um usuário específico.
    - Master pode ver qualquer usuário.
    - Admin pode ver apenas usuários da própria empresa.
    """
    usuario_db = db.query(models.Usuario).filter(models.Usuario.id == usuario_id).first()
    if not usuario_db:
        raise HTTPException(status_code=404, detail="Usuário não encontrado.")

    if usuario.perfil != "Master" and usuario.empresa_id != usuario_db.empresa_id:
        raise HTTPException(status_code=403, detail="Acesso negado a este usuário.")

    return usuario_db


# ============================================================
# ❌ DESATIVAR USUÁRIO
# ============================================================
@router.put("/{usuario_id}/desativar", status_code=status.HTTP_200_OK)
def desativar_usuario(usuario_id: int, db: Session = Depends(get_db), usuario=Depends(get_current_user)):
    """
    Desativa um usuário (sem excluir do banco).
    Apenas Master ou Admin da mesma empresa podem realizar a ação.
    """
    usuario_db = db.query(models.Usuario).filter(models.Usuario.id == usuario_id).first()
    if not usuario_db:
        raise HTTPException(status_code=404, detail="Usuário não encontrado.")

    if usuario.perfil not in ("Master", "Admin"):
        raise HTTPException(status_code=403, detail="Acesso negado.")
    if usuario.perfil == "Admin" and usuario.empresa_id != usuario_db.empresa_id:
        raise HTTPException(status_code=403, detail="Você só pode desativar usuários da sua empresa.")

    usuario_db.ativo = False
    db.commit()

    return {"message": f"Usuário '{usuario_db.nome}' desativado com sucesso."}
