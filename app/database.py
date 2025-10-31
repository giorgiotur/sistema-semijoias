from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker
from urllib.parse import quote
from dotenv import load_dotenv
import os

load_dotenv()

USER = os.getenv("DB_USER")
PASSWORD = quote(os.getenv("DB_PASSWORD", ""))
HOST = os.getenv("DB_HOST", "localhost")
PORT = os.getenv("DB_PORT", "5432")
DB_NAME = os.getenv("DB_NAME")

# 🔹 Usa o driver pg8000 (100% Python, compatível com Windows e UTF-8)
DATABASE_URL = f"postgresql+pg8000://{USER}:{PASSWORD}@{HOST}:{PORT}/{DB_NAME}"

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

def testar_conexao():
    try:
        with engine.connect() as conn:
            result = conn.exec_driver_sql("SELECT version(), current_database(), current_user;")
            for row in result:
                print("✅ Conexão bem-sucedida!")
                print("📦 Banco:", row[1], "| 👤 Usuário:", row[2])
    except Exception as e:
        print("❌ Erro ao conectar:", e)


if __name__ == "__main__":
    testar_conexao()

# ============================================================
# 🔄 Dependência padrão para uso no FastAPI
# ============================================================
def get_db():
    """
    Cria uma sessão com o banco de dados e fecha automaticamente
    após o uso dentro das rotas FastAPI.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
