# ==========================================================
# 📁 app/routes/clientes_routes.py
# ==========================================================
from typing import Optional
from fastapi import APIRouter, Query, Request, Depends, HTTPException, status
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import func
from sqlalchemy.orm import Session
from app.database import get_db
from app import models
from datetime import datetime
import json
from app.auth.dependencies import get_current_user, get_current_user_optional
from app.schemas import ClienteCreate, ClienteOut

router = APIRouter(prefix="/api/clientes", tags=["Clientes"])
templates = Jinja2Templates(directory="app/templates")

# ==========================================================
# 🔹 Redirecionamento seguro (/clientes → /clientes/pagina)
# ==========================================================
@router.get("/clientes", include_in_schema=False)
def redirect_clientes():
    """Redireciona automaticamente /clientes → /clientes/pagina"""
    return RedirectResponse(url="/clientes/pagina")

# ==========================================================
# 🔹 Listar clientes (GET /clientes/listar)
# ==========================================================
@router.get("/listar", response_class=JSONResponse)
def listar_clientes(
    request: Request,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
    q: str = None,
    page: int = 1,
    per_page: int = 10
):
    """Lista clientes com suporte a multiempresa e paginação"""
    query = db.query(models.Cliente)
    if current_user.perfil.lower() in ["admin", "vendedor"]:
        query = query.filter(models.Cliente.empresa_id == current_user.empresa_id)
    elif current_user.perfil.lower() == "cliente":
        query = query.filter(models.Cliente.email == current_user.email)

    if q:
        termo = f"%{q.strip()}%"
        query = query.filter(models.Cliente.nome.ilike(termo))

    total = query.count()
    offset = (page - 1) * per_page
    clientes = (
        query.order_by(models.Cliente.id.desc())
        .offset(offset)
        .limit(per_page)
        .all()
    )

    clientes_json = [{
        "id": c.id,
        "empresa_id": c.empresa_id,
        "nome": c.nome,
        "cpf": c.cpf,
        "email": c.email,
        "telefone": c.telefone,
        "cep": c.cep,
        "logradouro": c.logradouro,
        "numero": c.numero,
        "bairro": c.bairro,
        "cidade": c.cidade,
        "uf": c.uf,
        "data_nascimento": str(c.data_nascimento) if c.data_nascimento else None,
        "ativo": c.ativo
    } for c in clientes]

    total_pages = (total + per_page - 1) // per_page
    return JSONResponse(content={
        "clientes": clientes_json,
        "page": page,
        "per_page": per_page,
        "total": total,
        "total_pages": total_pages
    })

# ==========================================================
# 🔹 Criar cliente (POST /clientes/criar)
# ==========================================================
@router.post("/criar", response_class=JSONResponse)
async def criar_cliente(
    cliente: ClienteCreate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    """Cria um novo cliente e integra com o Asaas."""
    if current_user.perfil.lower() == "cliente":
        raise HTTPException(status_code=403, detail="Clientes não podem criar cadastros.")
    empresa_id = cliente.empresa_id or current_user.empresa_id
    if current_user.perfil.lower() != "master":
        empresa_id = current_user.empresa_id

    cliente_existente = (
        db.query(models.Cliente)
        .filter(models.Cliente.cpf == cliente.cpf)
        .filter(models.Cliente.empresa_id == empresa_id)
        .first()
    )
    if cliente_existente:
        raise HTTPException(status_code=400, detail="CPF já cadastrado nesta empresa.")

    novo = models.Cliente(
        empresa_id=empresa_id,
        nome=cliente.nome.strip(),
        cpf=cliente.cpf.strip(),
        email=cliente.email.strip(),
        telefone=cliente.telefone.strip(),
        cep=cliente.cep.strip(),
        logradouro=cliente.logradouro.strip(),
        numero=cliente.numero.strip(),
        bairro=(cliente.bairro or "").strip(),
        cidade=cliente.cidade.strip(),
        uf=cliente.uf.strip().upper(),
        data_nascimento=cliente.data_nascimento,
        data_sincronizacao=None,
        sincronizado_asaas=False,
    )
    db.add(novo)
    db.commit()
    db.refresh(novo)
    return {
        "id": novo.id,
        "empresa_id": novo.empresa_id,
        "nome": novo.nome,
        "cpf": novo.cpf,
        "email": novo.email,
        "telefone": novo.telefone,
        "cidade": novo.cidade,
        "uf": novo.uf,
        "sincronizado_asaas": novo.sincronizado_asaas,
    }

# ==========================================================
# 🔹 Atualizar cliente (PUT /clientes/{id})
# ==========================================================
@router.put("/{id}", response_class=JSONResponse)
async def atualizar_cliente(
    id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    """Atualiza dados de cliente (multiempresa + permissões)."""
    dados = await request.json()
    cliente = db.query(models.Cliente).filter(models.Cliente.id == id).first()
    if not cliente:
        raise HTTPException(status_code=404, detail="Cliente não encontrado.")
    if current_user.perfil.lower() in ["admin", "vendedor"]:
        if cliente.empresa_id != current_user.empresa_id:
            raise HTTPException(status_code=403, detail="Sem permissão.")
    elif current_user.perfil.lower() == "cliente":
        if cliente.email != current_user.email:
            raise HTTPException(status_code=403, detail="Sem permissão.")
    for campo in ["nome", "cpf", "email", "telefone", "cep", "logradouro", "numero", "bairro", "cidade", "uf"]:
        if campo in dados:
            setattr(cliente, campo, dados[campo])
    if "data_nascimento" in dados:
        cliente.data_nascimento = datetime.strptime(dados["data_nascimento"], "%Y-%m-%d").date()
    cliente.data_sincronizacao = datetime.now()
    db.commit()
    db.refresh(cliente)
    return JSONResponse(content={"id": cliente.id, "nome": cliente.nome, "cpf": cliente.cpf})

# ==========================================================
# 🔹 Excluir cliente (DELETE /clientes/{id})
# ==========================================================
@router.delete("/{id}", response_class=JSONResponse)
def excluir_cliente(
    id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    """Exclui cliente pelo ID."""
    cliente = db.query(models.Cliente).filter(models.Cliente.id == id).first()
    if not cliente:
        raise HTTPException(status_code=404, detail="Cliente não encontrado.")
    db.delete(cliente)
    db.commit()
    return JSONResponse(content={"message": "Cliente excluído com sucesso!"}, status_code=200)

# ==========================================================
# 🔹 Buscar cliente por CPF (GET /clientes/buscar)
# ==========================================================

@router.get("/buscar", response_model=Optional[ClienteOut])
def buscar_cliente_por_cpf(
    cpf: str = Query(..., description="CPF do cliente (somente números ou formatado)"),
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user_optional)
):
    """
    🔍 Busca cliente pelo CPF, ignorando pontos e traços.
    ✅ Funciona com ou sem token:
       - Se autenticado: verifica perfil e empresa.
       - Se sem token: retorna mensagem amigável.
    """

    # 🧩 Caso não esteja autenticado
    if not current_user:
        print("⚠️ /clientes/buscar acessado sem autenticação.")
        raise HTTPException(
            status_code=401,
            detail="Usuário não autenticado. Faça login para continuar."
        )

    # 🔒 Normaliza o perfil do usuário logado
    perfil = (current_user.perfil or "").strip().lower()

    # 🧠 Log interno de depuração
    print(f"🧩 /clientes/buscar → Usuário: {current_user.nome}, Perfil: {perfil}, Empresa: {current_user.empresa_id}")

    # ✅ Somente perfis autorizados
    if perfil not in ["master", "admin", "vendedor"]:
        raise HTTPException(
            status_code=403,
            detail=f"Acesso negado: perfil '{current_user.perfil}' não possui permissão para consultar clientes."
        )

    # 🔎 Limpa o CPF (remove formatação)
    cpf_limpo = cpf.replace(".", "").replace("-", "").strip()

    # 🔍 Busca o cliente no banco (ignorando pontuação)
    cliente = db.query(models.Cliente).filter(
        func.replace(func.replace(models.Cliente.cpf, '.', ''), '-', '') == cpf_limpo
    ).first()

    if not cliente:
        raise HTTPException(status_code=404, detail="Cliente não encontrado.")

    # 🔐 Se não for master, valida empresa
    if perfil != "master":
        if cliente.empresa_id != current_user.empresa_id:
            raise HTTPException(
                status_code=403,
                detail="Cliente pertence a outra empresa."
            )

    print("✅ Cliente encontrado e autorizado!")
    return cliente
