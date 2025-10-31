# ============================================================
# 💎 SISTEMA DE VENDAS RAFAELA GIORGIO ACESSÓRIOS
# ============================================================
from fastapi import FastAPI, Request, Depends
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from app.auth.dependencies import get_current_user_optional
from app.database import get_db
import app.models as models

# ============================================================
# 📦 IMPORTAÇÃO DE ROTAS (API)
# ============================================================
# 🔹 Importações individuais (mais estáveis para o Python)
from app.routes import auth_routes
from app.routes import usuarios_routes
from app.routes import clientes_routes
from app.routes import empresas_routes
from app.routes import produtos_routes   
from app.routes import fornecedores_routes
from app.routes import ia_routes
from app.routes import etiquetas_routes
from app.routes import catalogo_routes
from app.routes import vendas_routes

# ============================================================
# 🚀 INICIALIZAÇÃO DO APLICATIVO FASTAPI
# ============================================================
app = FastAPI(
    title="Sistema de Vendas Rafaela Giorgio Acessórios",
    description="Backend de gestão multiempresa, integrado ao Asaas e com controle de usuários.",
    version="1.0.0"
)

# ============================================================
# 🌐 CONFIGURAÇÃO DE CORS (Cross-Origin Resource Sharing)
# ============================================================
from fastapi.middleware.cors import CORSMiddleware

# 🔹 Permite acesso do frontend em IPs locais e túnel ngrok
origins = [
    "http://localhost",
    "http://127.0.0.1",
    "http://127.0.0.1:8000",
    "http://192.168.2.9",
    "http://192.168.2.9:8000",
    "https://593a7cfc4398.ngrok-free.app",  # se você estiver usando ngrok
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],     # permite todos os métodos (GET, POST, etc)
    allow_headers=["*"],     # permite todos os cabeçalhos (incluindo Authorization)
)


# ============================================================
# 🖼️ CONFIGURAÇÃO DE ARQUIVOS ESTÁTICOS E TEMPLATES
# ============================================================
# 🔹 Serve os arquivos CSS, JS, imagens e vendor do Sneat
app.mount("/static", StaticFiles(directory="app/static"), name="static")

# 🔹 Define o diretório dos templates HTML
templates = Jinja2Templates(directory="app/templates")

# ============================================================
# 🔗 INCLUSÃO DAS ROTAS DA API
# ============================================================
app.include_router(auth_routes.router)
app.include_router(usuarios_routes.router)
app.include_router(clientes_routes.router)
app.include_router(empresas_routes.router)
app.include_router(produtos_routes.router)  
app.include_router(fornecedores_routes.router)
app.include_router(ia_routes.router)  
app.include_router(etiquetas_routes.router)
app.include_router(catalogo_routes.router)
app.include_router(vendas_routes.router)

# ============================================================
# 🌐 ROTAS FRONTEND (PÁGINAS HTML)
# ============================================================

@app.get("/", response_class=HTMLResponse)
async def dashboard(request: Request):
    """Página inicial do painel."""
    context = {"request": request, "titulo": "Painel de Vendas 💎"}
    return templates.TemplateResponse("index.html", context)

# ============================================================
# 🔐 LOGIN – Verifica se há empresa cadastrada
# ============================================================
@app.get("/login", response_class=HTMLResponse)
async def login_page(request: Request, db: Session = Depends(get_db)):
    """
    Tela de login do sistema.
    Se não existir nenhuma empresa cadastrada, redireciona automaticamente
    para a página de primeiro acesso (cadastro da empresa principal).
    """
    empresa_existe = db.query(models.Empresa).first()

    if not empresa_existe:
        return RedirectResponse(url="/primeiro-acesso", status_code=303)

    context = {"request": request, "titulo": "Login 💎"}
    return templates.TemplateResponse("auth-login.html", context)

# ============================================================
# 🌟 PRIMEIRO ACESSO (Cadastro da Empresa Principal)
# ============================================================
@app.get("/primeiro-acesso", response_class=HTMLResponse)
async def primeiro_acesso_page(request: Request):
    """Tela de cadastro da primeira empresa (empresa principal)."""
    context = {"request": request, "titulo": "Primeiro Acesso 💎"}
    return templates.TemplateResponse("auth-primeiro-acesso.html", context)

@app.get("/register", response_class=HTMLResponse)
async def register_page(request: Request):
    """Tela de cadastro (registro)."""
    context = {"request": request, "titulo": "Cadastro | Sistema SemiJoias"}
    return templates.TemplateResponse("auth-register-basic.html", context)

@app.get("/alterar-senha", response_class=HTMLResponse)
async def alterar_senha_page(request: Request):
    """Tela de alteração de senha do primeiro acesso."""
    context = {"request": request, "titulo": "Alterar Senha 💎"}
    return templates.TemplateResponse("auth-alterar-senha.html", context)

@app.get("/fornecedores", response_class=HTMLResponse)
async def pagina_fornecedores(request: Request):
    return templates.TemplateResponse("fornecedores.html", {"request": request})

@app.get("/produtos", response_class=HTMLResponse)
async def pagina_produtos(request: Request, usuario=Depends(get_current_user_optional)):
    if not usuario:
        return RedirectResponse(url="/login", status_code=303)

    return templates.TemplateResponse(
        "produtos/cadastro_produto.html",
        {"request": request, "usuario": usuario}
    )

@app.get("/etiquetas/historico", response_class=HTMLResponse)
async def pagina_historico(request: Request):
    return templates.TemplateResponse("etiquetas_historico.html", {"request": request})

@app.get("/catalogo", response_class=HTMLResponse)
async def exibir_catalogo(request: Request):
    return templates.TemplateResponse("catalogo.html", {"request": request})

@app.get("/vendas", response_class=HTMLResponse)
async def pagina_vendas(request: Request):
    """
    Página de Nova Venda — fluxo interno de vendas
    """
    return templates.TemplateResponse("vendas.html", {"request": request})

@app.get("/clientes/pagina", response_class=HTMLResponse, include_in_schema=False)
async def clientes_page_main(request: Request):
    """
    Renderiza a página de cadastro e listagem de clientes (Sneat)
    """
    return templates.TemplateResponse("clientes.html", {"request": request})


# ============================================================
# ✅ STATUS DE SAÚDE (HEALTHCHECK)
# ============================================================
@app.get("/health")
async def health_check():
    """Endpoint de monitoramento básico."""
    return {"status": "ok", "message": "API do Sistema SemiJoias em execução."}

# ======================================================
# 🗂️ Servir arquivos gerados de etiquetas (HTML/PDF)
# ======================================================
from fastapi.staticfiles import StaticFiles
import os

# Caminho absoluto até a pasta de etiquetas
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ETIQUETAS_DIR = os.path.join(BASE_DIR, "..", "EtiquetasEAN13", "etiquetas")

# Cria a pasta se ainda não existir
os.makedirs(ETIQUETAS_DIR, exist_ok=True)

# Monta o diretório correto com caminho absoluto
app.mount(
    "/etiquetas",
    StaticFiles(directory=os.path.abspath(ETIQUETAS_DIR)),
    name="etiquetas"
)

print(f"📂 Pasta de etiquetas montada em: {os.path.abspath(ETIQUETAS_DIR)}")

# ======================================================
# 🛠️ Inicialização
# ======================================================
if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
