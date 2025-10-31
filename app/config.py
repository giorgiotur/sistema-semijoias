import os

# Caminho base do projeto
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# ============================================================
# 📂 Diretórios de upload
# ============================================================

# Pasta de uploads de produtos
UPLOAD_DIR_PRODUTOS = os.path.join(BASE_DIR, "app", "static", "uploads", "produtos")

# Garante que a pasta exista
os.makedirs(UPLOAD_DIR_PRODUTOS, exist_ok=True)
