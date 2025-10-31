# ============================================================
# 🔐 AUTH ROUTES — LOGIN E GERAÇÃO DE TOKEN JWT
# ============================================================
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from app.database import get_db
from app import models
from app.auth.hashing import Hash
from app.auth.jwt_service import criar_access_token
from app.schemas import AuthLoginIn, AuthLoginOut, UsuarioOut

router = APIRouter(prefix="/auth", tags=["Autenticação"])


# ============================================================
# 🔑 LOGIN
# ============================================================
@router.post("/login", response_model=AuthLoginOut)
def login(dados: AuthLoginIn, db: Session = Depends(get_db)):
    """
    Autentica o usuário com e-mail e senha enviados em JSON.
    Gera um token JWT e grava em cookie HttpOnly.
    """

    # 📧 Obtém dados do corpo da requisição
    email = dados.email
    senha = dados.senha

    # 🔎 Busca usuário no banco
    usuario = db.query(models.Usuario).filter(models.Usuario.email == email).first()

    # 🔐 Validação de credenciais
    if not usuario or not Hash.verify(usuario.senha_hash, senha):
        raise HTTPException(status_code=401, detail="E-mail ou senha incorretos.")

    if not usuario.ativo:
        raise HTTPException(status_code=403, detail="Usuário inativo. Contate o administrador.")

    # 🕒 Gera token JWT com payload
    payload = {
        "sub": str(usuario.id),
        "email": usuario.email,
        "usuario": usuario.nome,
        "perfil": usuario.perfil,
        "empresa_id": usuario.empresa_id,
    }
    access_token = criar_access_token(payload)

    # 📋 Define status do login (precisa trocar senha?)
    status_login = "alterar_senha" if usuario.precisa_trocar_senha else "ok"

    # 🧾 Monta corpo de resposta no formato do schema
    body = AuthLoginOut(
        access_token=access_token,
        token_type="bearer",
        status=status_login,
        usuario=UsuarioOut.model_validate(usuario)
    )

    # 🍪 Grava token em cookie HttpOnly
    response = JSONResponse(content=body.model_dump(), status_code=200)
    response.set_cookie(
        key="access_token",
        value=f"Bearer {access_token}",
        httponly=True,
        samesite="lax",
        max_age=60 * 60,  # 1 hora
        secure=False,     # HTTPS obrigatório em produção
        path="/",
    )

    return response
