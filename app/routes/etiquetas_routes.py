# ============================================================
# 🧾 ETIQUETAS_ROUTES.PY
# ============================================================
import math
from fastapi import APIRouter, Form, Query, Request
from fastapi.responses import JSONResponse, HTMLResponse
from fastapi.templating import Jinja2Templates
import subprocess
import sys
import os   
from pathlib import Path
from datetime import datetime

router = APIRouter(prefix="/etiquetas", tags=["Etiquetas"])

# Caminho base do script de geração
BASE_DIR = Path(r"C:\Users\AgenteRF03\Documents\SistemaJoias\EtiquetasEAN13")
SCRIPT_PATH = BASE_DIR / "gerar_etiquetas.py"
HTML_PATH = Path(r"C:\Users\AgenteRF03\Documents\SistemaJoias\EtiquetasEAN13\etiquetas_geradas.html")


# =========================================================
# ✨ ETIQUETAS_ROUTES.PY — Função gerar_etiquetas (corrigida)
# =========================================================
@router.post("/gerar")
async def gerar_etiquetas(
    total: int = Form(...),
    repeat_code: str = Form(None),
    repeat_count: int = Form(0),
    marca: str = Form("Rafaela Giorgio Acessórios"),
):
    """
    Gera etiquetas EAN-13 a partir dos parâmetros enviados pelo formulário.
    Executa o script Python 'gerar_etiquetas.py' e retorna o caminho do HTML e PDF gerados.
    """

    # Caminho do script gerador
    cmd = [
        sys.executable,
        str(SCRIPT_PATH),
        "--total",
        str(total),
        "--marca",
        marca,
    ]

    if repeat_code:
        cmd.extend(["--repeat-code", repeat_code])
    if repeat_count:
        cmd.extend(["--repeat-count", str(repeat_count)])

    try:
        # Executa o script externo
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        print("✅ Geração concluída com sucesso.")
        print(result.stdout)

        # Detecta automaticamente os arquivos gerados na pasta "EtiquetasEAN13/etiquetas"
        pasta_etiquetas = Path("EtiquetasEAN13/etiquetas")
        html_files = sorted(pasta_etiquetas.glob("*.html"), key=os.path.getmtime, reverse=True)
        pdf_files = sorted(pasta_etiquetas.glob("*.pdf"), key=os.path.getmtime, reverse=True)

        if not html_files:
            return JSONResponse({
                "success": False,
                "message": "Nenhum arquivo HTML encontrado após a geração."
            })

        # Pega o mais recente (último gerado)
        caminho_html = html_files[0]
        caminho_pdf = pdf_files[0] if pdf_files else None

        html_nome = os.path.basename(caminho_html)
        pdf_nome = os.path.basename(caminho_pdf) if caminho_pdf else None

        print(f"✅ HTML: {caminho_html}")
        if caminho_pdf:
            print(f"✅ PDF: {caminho_pdf}")

        return JSONResponse({
            "success": True,
            "message": "Etiquetas geradas com sucesso!",
            "html_url": f"/etiquetas/{html_nome}",
            "pdf_url": f"/etiquetas/{pdf_nome}" if pdf_nome else None,
        })

    except subprocess.CalledProcessError as e:
        print("❌ Erro na execução do script:")
        print("STDOUT:", e.stdout)
        print("STDERR:", e.stderr)
        return JSONResponse(
            {
                "success": False,
                "message": "Erro ao gerar etiquetas — verifique o log no terminal.",
                "error": e.stderr or e.stdout,
            }
        )

# ============================================================
# 🌐 ROTA GET /etiquetas
# ============================================================
templates = Jinja2Templates(directory="app/templates")

@router.get("/", response_class=HTMLResponse)
async def pagina_etiquetas(request: Request):
    """
    Exibe a página principal de geração de etiquetas EAN-13 no painel Sneat.
    """
    return templates.TemplateResponse("etiquetas.html", {"request": request})


# ============================================================
# 👁️ ROTA GET /etiquetas/visualizar
# ============================================================
from fastapi.responses import FileResponse

@router.get("/visualizar")
async def visualizar_etiquetas():
    """
    Exibe o último arquivo de etiquetas geradas (HTML) diretamente no navegador.
    """
    arquivo_html = Path(r"C:\Users\AgenteRF03\Documents\SistemaJoias\EtiquetasEAN13\etiquetas_geradas.html")

    if not arquivo_html.exists():
        return JSONResponse(
            {"success": False, "message": "Nenhum arquivo de etiquetas foi encontrado."},
            status_code=404
        )

    return FileResponse(
        path=arquivo_html,
        media_type="text/html",
        filename="etiquetas_geradas.html"
    )

@router.get("/historico", response_class=HTMLResponse)
async def historico_etiquetas(
    request: Request,
    page: int = Query(1, ge=1),          # página atual (default 1)
    per_page: int = Query(10, ge=1, le=50)  # número de itens por página
):
    """
    Lista apenas os arquivos HTML e PDF gerados na pasta EtiquetasEAN13/etiquetas.
    Retorna o conteúdo do template 'etiquetas_historico.html' (usado no modal).
    """

    pasta = os.path.join("EtiquetasEAN13", "etiquetas")
    arquivos = []

    if os.path.exists(pasta):
        for nome in os.listdir(pasta):
            caminho = os.path.join(pasta, nome)
            if os.path.isfile(caminho) and (nome.lower().endswith(".pdf") or nome.lower().endswith(".html")):
                data = datetime.fromtimestamp(os.path.getmtime(caminho)).strftime("%d/%m/%Y %H:%M")
                tipo = "PDF" if nome.lower().endswith(".pdf") else "HTML"
                arquivos.append({
                    "nome": nome,
                    "data_criacao": data,
                    "tipo": tipo
                })

    # Ordena por data (mais recente primeiro)
    arquivos.sort(key=lambda x: x["data_criacao"], reverse=True)

    # ===== Paginação =====
    total_itens = len(arquivos)
    total_paginas = max(1, math.ceil(total_itens / per_page))
    inicio = (page - 1) * per_page
    fim = inicio + per_page
    arquivos_paginados = arquivos[inicio:fim]

    # Parâmetros para navegação
    has_prev = page > 1
    has_next = page < total_paginas
    prev_page = page - 1 if has_prev else None
    next_page = page + 1 if has_next else None

    contexto = {
        "request": request,
        "arquivos": arquivos_paginados,
        "page": page,
        "total_paginas": total_paginas,
        "has_prev": has_prev,
        "has_next": has_next,
        "prev_page": prev_page,
        "next_page": next_page,
    }

    return templates.TemplateResponse("etiquetas_historico.html", contexto)