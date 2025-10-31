# ============================================================
# ⚙️ CARREGAMENTO DE VARIÁVEIS DO ARQUIVO .env
# ============================================================
import os
from dotenv import load_dotenv

# Carrega variáveis do .env
load_dotenv()

# ============================================================
# 🗄️ CONFIGURAÇÃO DO BANCO DE DADOS
# ============================================================
DB_USER = os.getenv("DB_USER", "postgres")
DB_PASSWORD = os.getenv("DB_PASSWORD", "")
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = os.getenv("DB_PORT", "5432")
DB_NAME = os.getenv("DB_NAME", "sistema_semijoias")

SQLALCHEMY_DATABASE_URL = (
    f"postgresql+psycopg2://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
)

# ============================================================
# 🔐 CONFIGURAÇÕES DE SEGURANÇA (JWT)
# ============================================================
SECRET_KEY = os.getenv(
    "SECRET_KEY", "chave-secreta-padrao-alterar-em-producao"
)
ALGORITHM = os.getenv("ALGORITHM", "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES = int(
    os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", 1440)
)

# ============================================================
# 🔑 CREDENCIAIS ASAAS (SANDBOX OU PRODUÇÃO)
# ============================================================
API_KEY = os.getenv("API_KEY")
API_BASE = os.getenv("API_BASE")
