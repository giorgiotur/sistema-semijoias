from passlib.context import CryptContext

# ============================================================
# 🔐 UTILITÁRIOS DE HASH DE SENHA
# ============================================================

pwd_cxt = CryptContext(schemes=["bcrypt"], deprecated="auto")


class Hash:
    @staticmethod
    def bcrypt(password: str) -> str:
        """
        Gera o hash seguro de uma senha usando bcrypt.
        """
        return pwd_cxt.hash(password)

    @staticmethod
    def verify(hashed_password: str, plain_password: str) -> bool:
        """
        Compara a senha digitada (plain_password)
        com o hash armazenado no banco (hashed_password).
        Retorna True se a senha estiver correta.
        """
        try:
            return pwd_cxt.verify(plain_password, hashed_password)
        except Exception:
            return False
