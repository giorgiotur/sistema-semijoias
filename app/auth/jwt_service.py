# ============================================================
# 🔐 JWT SERVICE — Criação e Validação de Tokens
# ============================================================
from datetime import datetime, timedelta, timezone
from jose import jwt, JWTError, ExpiredSignatureError
from fastapi import HTTPException, status
from app.core.config import SECRET_KEY, ALGORITHM, ACCESS_TOKEN_EXPIRE_MINUTES


# ============================================================
# 🧩 GERAR TOKEN
# ============================================================
def criar_access_token(dados: dict, expires_minutes: int | None = None) -> str:
    """
    Gera um token JWT com payload contendo os dados do usuário.
    Inclui os campos padrão 'iat' (emissão) e 'exp' (expiração).
    """
    to_encode = dados.copy()
    agora = datetime.now(timezone.utc)

    exp_min = expires_minutes or ACCESS_TOKEN_EXPIRE_MINUTES
    exp = agora + timedelta(minutes=exp_min)

    # adiciona timestamps de emissão e expiração
    to_encode.update({
        "iat": int(agora.timestamp()),
        "exp": int(exp.timestamp()),
        "type": "access"
    })

    # codifica o token
    token_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return token_jwt


# ============================================================
# 🔍 VALIDAR / DECODIFICAR TOKEN
# ============================================================
def decodificar_token(token: str) -> dict:
    """
    Decodifica e valida um token JWT gerado por criar_access_token().
    Lança HTTPException(401) se o token for inválido ou expirado.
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
            detail="Token inválido."
        )
