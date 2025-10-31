# ============================================================
# 🔐 DEPENDÊNCIAS DE AUTENTICAÇÃO — ACEITA HEADER OU COOKIE
# ============================================================
from fastapi import Depends, HTTPException, status, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import jwt, JWTError, ExpiredSignatureError
from app.auth.jwt_service import SECRET_KEY, ALGORITHM
from app import models
from app.database import get_db

# Segurança via HTTP Bearer (Authorization: Bearer <token>)
security = HTTPBearer()


# ============================================================
# 🧩 DECODIFICAR TOKEN (genérico)
# ============================================================
def decode_token(token: str):
    """
    Decodifica um token JWT e retorna o payload.
    Lança HTTP 401 se o token for inválido ou expirado.
    """
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token expirado. Faça login novamente."
        )
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token inválido ou malformado."
        )


# ============================================================
# 🔐 OBRIGATÓRIO — OBTÉM USUÁRIO LOGADO VIA HEADER
# ============================================================
def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db=Depends(get_db)
):
    """
    Extrai e valida o token JWT do header Authorization.
    Retorna o usuário autenticado ou lança HTTP 401.
    """
    token = credentials.credentials
    payload = decode_token(token)

    # ✅ Garante que o token contenha o ID do usuário
    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(status_code=401, detail="Token sem ID de usuário.")

    # 🔎 Busca o usuário no banco
    usuario = db.query(models.Usuario).filter(models.Usuario.id == int(user_id)).first()
    if not usuario:
        raise HTTPException(status_code=401, detail="Usuário não encontrado.")

    # ✅ Normaliza campo de tipo/perfil (compatível com ambos os sistemas)
    if hasattr(usuario, "tipo") and usuario.tipo:
        usuario.tipo = usuario.tipo.strip().lower()
    elif hasattr(usuario, "perfil") and usuario.perfil:
        usuario.tipo = usuario.perfil.strip().lower()
    else:
        usuario.tipo = "indefinido"

    # ✅ Log claro de autenticação
    print(f"🔐 [get_current_user] Usuário: {usuario.nome} | Tipo: {usuario.tipo} | Empresa: {usuario.empresa_id}")

    return usuario



# ============================================================
# 🟢 OPCIONAL — ACEITA TOKEN VIA COOKIE OU HEADER
# ============================================================
def get_current_user_optional(request: Request, db=Depends(get_db)):
    """
    Versão opcional — tenta autenticar via cookie OU Authorization header.
    Retorna None se não houver token válido.
    """

    token = None

    # 1️⃣ Tenta pegar token do cookie
    cookie_token = request.cookies.get("access_token")
    if cookie_token:
        token = cookie_token.split("Bearer ")[1] if cookie_token.startswith("Bearer ") else cookie_token

    # 2️⃣ Se não houver cookie, tenta Authorization header
    if not token:
        auth_header = request.headers.get("Authorization")
        if auth_header and auth_header.startswith("Bearer "):
            token = auth_header.split("Bearer ")[1]

    # 3️⃣ Sem token → visitante
    if not token:
        return None

    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id = int(payload.get("sub"))
        usuario = db.query(models.Usuario).filter(models.Usuario.id == user_id).first()
        return usuario
    except (JWTError, ExpiredSignatureError):
        return None
