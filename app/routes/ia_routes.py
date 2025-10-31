# app/routes/ia_routes.py
from fastapi import APIRouter, UploadFile, File, HTTPException
from pydantic import BaseModel
from typing import Literal, Tuple
import base64, json, os

# -----------------------------------------------------------------------------
# 📌 Router
# -----------------------------------------------------------------------------
router = APIRouter(prefix="/ia", tags=["IA"])

# -----------------------------------------------------------------------------
# 📦 Saída tipada do endpoint
# -----------------------------------------------------------------------------
class IaSugestaoOut(BaseModel):
    nome_sugerido: str
    descricao_curta: str

# -----------------------------------------------------------------------------
# 🔧 Config: chaves e limites
# -----------------------------------------------------------------------------
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "").strip()

# Limites razoáveis para upload no formulário do produto
MAX_IMAGE_BYTES = 6 * 1024 * 1024  # 6 MB
ALLOWED_MIME: Tuple[str, ...] = ("image/jpeg", "image/png", "image/webp")

# -----------------------------------------------------------------------------
# 🧩 Helper: transforma o arquivo em data URL base64 (para enviar ao modelo)
# -----------------------------------------------------------------------------
def to_data_url(content: bytes, mime: str) -> str:
    b64 = base64.b64encode(content).decode("utf-8")
    return f"data:{mime};base64,{b64}"

# -----------------------------------------------------------------------------
# 🧠 Chamada ao modelo de visão (OpenAI) com JSON estruturado
#   - Usa JSON mode para garantir { "nome_sugerido": "...", "descricao_curta": "..." }
#   - Mensagem com texto + imagem (base64 via data URL)
# -----------------------------------------------------------------------------
def gerar_com_openai(data_url: str) -> IaSugestaoOut:
    # Import local para evitar exigir a lib se for usar fallback (sem API key)
    from openai import OpenAI

    client = OpenAI(api_key=OPENAI_API_KEY)

    # Prompt curto, direto e focado em catálogo
    system_prompt = (
        "Você é um especialista em marketing e naming para marcas de semijoias de luxo. "
        "Sua função é analisar uma imagem de produto e criar um *nome comercial sofisticado* e uma *descrição curta* (máximo de 200 caracteres) "
        "voltados para catálogos online, vitrines virtuais e redes sociais. "
        "O nome deve mencionar o tipo da joia de forma elegante e natural. "
        "A linguagem deve ser refinada, moderna e coerente com o posicionamento de marcas premium como Rafaela Giorgio Acessórios. "
        "Evite expressões genéricas como 'bonita', 'luxuosa' ou 'elegante' isoladamente. "
        "Valorize aspectos como design, material e estilo (por exemplo: Prata 925, banho de ouro, zircônias, corrente cadeado, textura martelada, etc.). "
        "Use adjetivos sutis que transmitam exclusividade, requinte e desejo, sem soar exagerado. "
        "Responda **exclusivamente** em JSON válido com as chaves: "
        "{\"nome_sugerido\": \"...\", \"descricao_curta\": \"...\"}."
    )


    # Observação: Estrutura de mensagens com array de conteúdos (texto + imagem).
    # A imagem vai como data URL (base64), padrão suportado na doc.
    # Referência (mensagens com image_url): Chat API. Structured outputs: JSON mode.
    # model: escolha um multimodal de visão — gpt-4o-mini costuma ser custo/latência ótimos.
    completion = client.chat.completions.create(
        model="gpt-4o-mini",
        response_format={"type": "json_object"},  # força JSON
        messages=[
            {"role": "system", "content": system_prompt},
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": (
                            "Analise a imagem e gere um nome comercial curto e uma "
                            "descrição (≤200 caracteres) para catálogo de e-commerce."
                        ),
                    },
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": data_url,
                            "detail": "high",  # pode ser 'low'/'high'/'auto'
                        },
                    },
                ],
            },
        ],
        max_tokens=200,
        temperature=0.6,
    )

    raw = completion.choices[0].message.content or "{}"
    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError:
        # fallback simples se, por qualquer razão, não vier JSON
        parsed = {"nome_sugerido": "Peça de Semijoia", "descricao_curta": "Sem descrição."}

    nome = (parsed.get("nome_sugerido") or "").strip()
    desc = (parsed.get("descricao_curta") or "").strip()

    # Garante corte de 200 chars e valores mínimos
    if not nome:
        nome = "Peça de Semijoia"
    if not desc:
        desc = "Sem descrição."
    desc = desc[:200]

    return IaSugestaoOut(nome_sugerido=nome, descricao_curta=desc)

# -----------------------------------------------------------------------------
# 🪄 Fallback local (sem OpenAI): útil em dev/offline
#   - Se não houver OPENAI_API_KEY, não bloqueia o fluxo do cadastro
# -----------------------------------------------------------------------------
def gerar_mock() -> IaSugestaoOut:
    return IaSugestaoOut(
        nome_sugerido="Brinco Coração Dourado Luxo",
        descricao_curta="Brinco folheado a ouro 18k, estilo coração com brilho delicado. Ideal para presentear."
    )

# -----------------------------------------------------------------------------
# 🚪 Endpoint principal
# -----------------------------------------------------------------------------
@router.post("/analisar-produto", response_model=IaSugestaoOut)
async def analisar_produto(file: UploadFile = File(...)):
    """
    Recebe uma imagem de produto (JPEG/PNG/WEBP), chama IA de visão e retorna:
    {
      "nome_sugerido": "...",
      "descricao_curta": "..."
    }
    """

    # 1) Valida MIME
    mime = (file.content_type or "").lower()
    if mime not in ALLOWED_MIME:
        raise HTTPException(
            status_code=415,
            detail=f"Formato não suportado. Envie JPEG, PNG ou WEBP. (recebido: {mime})",
        )

    # 2) Lê bytes e valida tamanho
    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="Arquivo vazio.")
    if len(content) > MAX_IMAGE_BYTES:
        raise HTTPException(
            status_code=413,
            detail=f"Imagem muito grande. Máximo permitido: {MAX_IMAGE_BYTES // (1024*1024)} MB.",
        )

    # 3) Converte para data URL base64 (padrão recomendado para visão)
    data_url = to_data_url(content, mime)

    # 4) Chama IA (ou mock se sem API key)
    try:
        if OPENAI_API_KEY:
            saida = gerar_com_openai(data_url)
        else:
            # Ambiente de dev: retorna sugestão padrão para não travar fluxo
            saida = gerar_mock()
    except Exception as e:
        # Em caso de erro na IA, devolve fallback útil ao usuário
        saida = gerar_mock()

    # 5) Retorna sempre com descrição ≤ 200 caracteres
    saida.descricao_curta = (saida.descricao_curta or "")[:200]
    return saida
