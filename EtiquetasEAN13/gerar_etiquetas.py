# ============================
# GERADOR AUTOMÁTICO DE ETIQUETAS EAN-13
# - Gera códigos novos (válidos)
# - Reimprime um código específico N vezes
# - Cria SVGs, HTML A4 (40 por página), planilha XLSX e PDF do lote
# ============================

import argparse
import math
import random
from datetime import datetime
from pathlib import Path
import pandas as pd
from barcode import EAN13
from barcode.writer import ImageWriter

# ----------------------------
# Configurações padrão do projeto
# ----------------------------
BASE_DIR = Path(r"C:\Users\AgenteRF03\Documents\SistemaJoias\EtiquetasEAN13")
PASTA_IMAGENS = BASE_DIR / "imagens"
ARQ_PLANILHA = BASE_DIR / "codigos_gerados.xlsx"
ARQ_HTML = BASE_DIR / "etiquetas_geradas.html"

# Layout
ETIQUETAS_POR_PAGINA = 40      # 10 x 4
LARGURA_ETQ_MM = 52.5
ALTURA_ETQ_MM = 29.7
MARCA = "💎 Rafaela Giorgio"

# Geração EAN-13
PREFIXO = "999"       # interno
BASE_DIGITOS = 9      # total 12 = prefixo(3)+base(9), DV = 1


# ----------------------------
# Utilidades de EAN-13
# ----------------------------
def ean13_dv(dig12: str) -> str:
    """Calcula o dígito verificador do EAN-13 a partir de 12 dígitos."""
    assert len(dig12) == 12 and dig12.isdigit()
    soma_impares = sum(int(dig12[i]) for i in range(0, 12, 2))
    soma_pares = sum(int(dig12[i]) for i in range(1, 12, 2)) * 3
    total = soma_impares + soma_pares
    dv = (10 - (total % 10)) % 10
    return str(dv)


def ean13_valido(ean13: str) -> bool:
    if not (len(ean13) == 13 and ean13.isdigit()):
        return False
    return ean13[-1] == ean13_dv(ean13[:12])


def gerar_base_unica(jah_usados: set) -> str:
    """Gera base (9 dígitos) que não colida com já usados."""
    while True:
        base9 = f"{random.randint(0, 999_999_999):09d}"
        if base9 not in jah_usados:
            jah_usados.add(base9)
            return base9


def gerar_ean13_unico(qtd: int, existentes: set[str] | None = None) -> list[str]:
    """Gera 'qtd' códigos EAN-13 válidos, com prefixo 999, evitando colisão."""
    existentes = existentes or set()
    bases_usadas = set()
    codigos = []
    for _ in range(qtd):
        base9 = gerar_base_unica(bases_usadas)
        dig12 = PREFIXO + base9
        dv = ean13_dv(dig12)
        ean = dig12 + dv
        while ean in existentes:
            base9 = gerar_base_unica(bases_usadas)
            dig12 = PREFIXO + base9
            dv = ean13_dv(dig12)
            ean = dig12 + dv
        existentes.add(ean)
        codigos.append(ean)
    return codigos


# ============================================================
# ✅ Função corrigida e testada — gera PNG corretamente
# ============================================================
def salvar_png_ean13(codigo: str, destino_arquivo: Path):
    """
    Salva um PNG EAN-13 com nome correto (sem .png.png),
    mantendo nitidez e compatibilidade total com HTML e PDF.
    """
    destino_arquivo.parent.mkdir(parents=True, exist_ok=True)

    writer = ImageWriter()
    options = {
        "module_width": 0.20,
        "module_height": 25.0,
        "quiet_zone": 2.0,
        "font_size": 0,
        "write_text": False,
        "background": "white",
        "foreground": "black",
        "dpi": 300,
    }

    ean_obj = EAN13(codigo[:12], writer=writer)

    # ⚙️ Força nome base SEM extensão (deixa o python-barcode adicionar .png)
    caminho_sem_ext = destino_arquivo.with_suffix("")

    # Gera o arquivo (ex.: 9998944178309.png)
    ean_obj.save(str(caminho_sem_ext), options)

    # Verifica se o arquivo foi criado corretamente
    caminho_final = caminho_sem_ext.with_suffix(".png")
    if not caminho_final.exists():
        raise FileNotFoundError(f"Falha ao gerar arquivo: {caminho_final}")


# ============================================================
# 🧱 GERA HTML COM IMAGENS EMBUTIDAS (BASE64)
# ============================================================
import base64

def montar_html_paginas_base64(codigos: list[str]) -> str:
    html_inicio = f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="UTF-8">
<title>Etiquetas EAN-13 | {MARCA}</title>
<style>
  @page {{ size: A4; margin: 0; }}
  * {{ box-sizing: border-box; }}
  body {{ margin: 0; font-family: Arial, sans-serif; background-color: #fff; }}

  .pagina {{
    width: 210mm;
    height: 297mm;
    padding: 10mm 8mm; /* margens superior e laterais */
    display: grid;
    grid-template-columns: repeat(4, 48mm);
    grid-template-rows: repeat(10, 26mm);
    justify-content: center;
    align-content: center;
    gap: 1mm;
    page-break-after: always;
  }}
  .pagina:last-child {{ page-break-after: auto; }}

  .etiqueta {{
    width: 48mm;
    height: 26mm;
    padding: 1mm 2mm 1mm 2mm;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: flex-start; /* alinhamento superior */
    text-align: center;
    background: #fff;
    border: 0.2mm dotted transparent;
  }}

  .marca {{
    font-size: 8pt;
    font-weight: bold;
    margin: 0;
    line-height: 1.1;
  }}

  .codigo {{
    font-size: 6pt;
    color: #444;
    margin: 0.3mm 0 0.8mm 0; /* ajuste vertical do texto */
    line-height: 1.1;
  }}

  img {{
    width: 36mm;
    height: 13mm;
    display: block;
    margin: auto;
  }}

  .missing {{
    width: 36mm;
    height: 13mm;
    margin-top: 0.5mm;
    border: 0.3mm dashed #999;
  }}

  @media screen and (max-width: 600px) {{
    body {{ zoom: 0.6; background: #fafafa; }}
    .pagina {{ padding: 0; }}
  }}
</style>
</head>
<body>
"""
    blocos = [html_inicio]
    for i in range(0, len(codigos), ETIQUETAS_POR_PAGINA):
        parte = codigos[i:i + ETIQUETAS_POR_PAGINA]
        blocos.append('<section class="pagina">')

        for cod in parte:
            caminho = PASTA_IMAGENS / f"{cod}.png"
            if caminho.exists():
                with open(caminho, "rb") as f:
                    b64 = base64.b64encode(f.read()).decode("utf-8")
                img_tag = f'<img src="data:image/png;base64,{b64}" alt="{cod}">'
            else:
                img_tag = '<div class="missing"></div>'

            blocos.append(f"""
<div class="etiqueta">
  <p class="marca">{MARCA}</p>
  <p class="codigo">{cod}</p>
  {img_tag}
</div>""")

        blocos.append("</section>")
    blocos.append("</body></html>")
    return "".join(blocos)


# ----------------------------
# Geração do HTML (paginado, 40 por página)
# ----------------------------
def etiqueta_html(codigo: str, svg_existe: bool) -> str:
    """Monta o HTML de uma etiqueta com caminho local absoluto para o SVG."""
    if svg_existe:
        img_path = Path(r"C:\Users\AgenteRF03\Documents\SistemaJoias\EtiquetasEAN13\imagens") / f"{codigo}.svg"
        img_html = f'<img src="file:///{img_path.as_posix()}" alt="{codigo}">'
    else:
        img_html = '<div class="missing"></div>'
    return f"""
    <div class="etiqueta">
      <p class="marca">Rafaela Giorgio Acessórios</p>
      <p class="codigo">{codigo}</p>
      {img_html}
    </div>
    """


def montar_html_paginas(codigos: list[str]) -> str:
    html_inicio = f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="UTF-8">
<title>Etiquetas EAN-13 | {MARCA}</title>
<style>
  @page {{ size: A4; margin: 0; }}
  * {{ box-sizing: border-box; }}
  body {{ margin: 0; font-family: Arial, sans-serif; }}

  .pagina {{
    width: 210mm;
    height: 297mm;
    padding: 4mm;
    display: grid;
    grid-template-columns: repeat(4, 52.5mm);
    grid-template-rows: repeat(10, 27.5mm);
    justify-content: start;
    align-content: start;
    gap: 0;
    page-break-after: always;
  }}
  .pagina:last-child {{ page-break-after: auto; }}

  .etiqueta {{
    width: 52.5mm;
    height: 27.5mm;
    padding: 1.5mm 2mm 1mm 2mm;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    text-align: center;
    border: 0.1mm dotted transparent;
  }}

  .marca {{
    font-size: 8pt;
    font-weight: bold;
    margin: 0;
  }}

  .codigo {{
    font-size: 6pt;
    color: #444;
    margin: 0.5mm 0 0 0;
  }}

  img {{
    width: 36mm;
    height: 13mm;
    margin-top: 0.5mm;
  }}

  .missing {{
    width: 36mm;
    height: 13mm;
    margin-top: 0.5mm;
    border: 0.3mm dashed #999;
  }}
</style>
</head>
<body>
"""
    html_fim = "\n</body>\n</html>\n"

    paginas = math.ceil(len(codigos) / ETIQUETAS_POR_PAGINA)
    partes = [codigos[i:i + ETIQUETAS_POR_PAGINA] for i in range(0, len(codigos), ETIQUETAS_POR_PAGINA)]
    partes = partes or [[]]

    blocos = [html_inicio]
    for parte in partes:
        blocos.append('<section class="pagina">')
        for cod in parte:
            svg_path = PASTA_IMAGENS / f"{cod}.svg"
            blocos.append(etiqueta_html(cod, svg_path.exists()))

        faltantes = ETIQUETAS_POR_PAGINA - len(parte)
        for _ in range(faltantes):
            blocos.append("""
<div class="etiqueta">
  <p class="marca">&nbsp;</p>
  <p class="codigo">&nbsp;</p>
  <div class="missing"></div>
</div>
""")
        blocos.append("</section>")

    blocos.append(html_fim)
    return "".join(blocos)


# ----------------------------
# Persistência do lote (planilha)
# ----------------------------
def salvar_planilha_lote(codigos: list[str], tipo_coluna: list[str], lote_nome: str):
    dt = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    linhas = []
    for i, (cod, tipo) in enumerate(zip(codigos, tipo_coluna), start=1):
        linhas.append({
            "ID": i,
            "Codigo Base (12)": cod[:12],
            "DV": cod[-1],
            "EAN-13 Completo": cod,
            "Caminho da Imagem": f"imagens/{cod}.png",
            "Tipo": tipo,
            "Lote": lote_nome,
            "Data": dt,
        })
    df = pd.DataFrame(linhas)
    df.to_excel(ARQ_PLANILHA, index=False)


# ----------------------------
# Fluxo principal
# ----------------------------
def main():
    global MARCA
    parser = argparse.ArgumentParser(description="Gerador de Etiquetas EAN-13 (A4 40 por página)")
    parser.add_argument("--total", type=int, default=40, help="Quantidade total de etiquetas a gerar")
    parser.add_argument("--repeat-code", type=str, default=None, help="Código EAN-13 para reimprimir (opcional)")
    parser.add_argument("--repeat-count", type=int, default=0, help="Quantidade para reimpressão")
    parser.add_argument("--marca", type=str, default=MARCA, help="Nome/Marca para exibir na etiqueta")
    args = parser.parse_args()

    MARCA = args.marca
    total = max(0, args.total)
    rep_code = args.repeat_code
    rep_count = max(0, args.repeat_count)

    if total == 0:
        print("Nada a gerar (total=0).")
        return

    if rep_code and not ean13_valido(rep_code):
        if rep_code.isdigit() and len(rep_code) == 12:
            rep_code = rep_code + ean13_dv(rep_code)
            print(f"Atenção: você informou 12 dígitos. DV calculado → {rep_code}")
        else:
            raise ValueError("O código informado em --repeat-code não é um EAN-13 válido.")

    if rep_count > total:
        raise ValueError("--repeat-count não pode ser maior que --total.")

    PASTA_IMAGENS.mkdir(parents=True, exist_ok=True)

    codigos, tipos = [], []
    if rep_code and rep_count > 0:
        codigos.extend([rep_code] * rep_count)
        tipos.extend(["Reimpressão"] * rep_count)

    faltam = total - len(codigos)
    if faltam > 0:
        novos = gerar_ean13_unico(faltam)
        codigos.extend(novos)
        tipos.extend(["Novo"] * faltam)

    for cod in set(codigos):
        png_arq = PASTA_IMAGENS / f"{cod}.png"
        if not png_arq.exists():
            salvar_png_ean13(cod, png_arq)

    lote_nome = datetime.now().strftime("Lote_%Y%m%d_%H%M%S")
    salvar_planilha_lote(codigos, tipos, lote_nome)

    html = montar_html_paginas_base64(codigos)
    ARQ_HTML.write_text(html, encoding="utf-8")

    # =====================================================
    # 📄 GERAÇÃO AUTOMÁTICA DE PDF A PARTIR DO HTML + ORGANIZAÇÃO EM /etiquetas
    # =====================================================
    try:
        from weasyprint import HTML
        import shutil
        import os

        # 🗂️ Cria pasta "etiquetas" dentro de EtiquetasEAN13
        PASTA_SAIDA = BASE_DIR / "etiquetas"
        PASTA_SAIDA.mkdir(parents=True, exist_ok=True)

        # 🔹 Gera nomes únicos com timestamp
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        nome_pdf = f"etiquetas_{timestamp}.pdf"
        nome_html = f"etiquetas_{timestamp}.html"
        nome_planilha = f"codigos_{timestamp}.xlsx"

        # 🔹 Caminhos de destino
        caminho_pdf = PASTA_SAIDA / nome_pdf
        caminho_html = PASTA_SAIDA / nome_html
        caminho_planilha = PASTA_SAIDA / nome_planilha

        # 🔹 Gera PDF
        HTML(filename=str(ARQ_HTML)).write_pdf(str(caminho_pdf))

        # 🔹 Copia HTML e Planilha para a pasta /etiquetas
        shutil.copy(ARQ_HTML, caminho_html)
        shutil.copy(ARQ_PLANILHA, caminho_planilha)

        print(f"[OK] PDF gerado com sucesso em: {caminho_pdf}")
        print(f"[OK] Arquivos copiados para {PASTA_SAIDA}")

        # =====================================================
        # 🧹 LIMPA ARQUIVOS ANTIGOS (mantém somente os 10 mais recentes por tipo)
        # =====================================================
        def limpar_antigos(padrao: str):
            arquivos = sorted(
                PASTA_SAIDA.glob(padrao),
                key=lambda f: f.stat().st_mtime,
                reverse=True
            )
            if len(arquivos) > 10:
                for antigo in arquivos[10:]:
                    try:
                        os.remove(antigo)
                        print(f"[LIMPEZA] Removido: {antigo.name}")
                    except Exception as e:
                        print(f"[ERRO AO APAGAR {antigo.name}]: {e}")

        # 🔸 Limpa PDFs, HTMLs e Planilhas antigas
        limpar_antigos("etiquetas_*.pdf")
        limpar_antigos("etiquetas_*.html")
        limpar_antigos("codigos_*.xlsx")

    except Exception as e:
        print("[AVISO] Não foi possível gerar o PDF automaticamente:")
        print("[ERRO AO GERAR PDF]:", e)
        print("Você ainda pode abrir o HTML e salvar manualmente como PDF (Ctrl + P).")

    # =====================================================
    # 🧾 LOG FINAL RESUMIDO
    # =====================================================
    paginas = math.ceil(total / ETIQUETAS_POR_PAGINA)
    print("===============================================")
    print("[OK] Etiquetas geradas com sucesso!")
    print(f"   Total: {total} | Páginas: {paginas} | Máx/pg: {ETIQUETAS_POR_PAGINA}")
    if rep_code and rep_count:
        print(f"   Reimpressões: {rep_count}x do código {rep_code}")
    print(f"   HTML: {caminho_html}")
    print(f"   PDF : {caminho_pdf}")
    print(f"   Planilha: {caminho_planilha}")
    print("===============================================")

if __name__ == "__main__":
    main()
