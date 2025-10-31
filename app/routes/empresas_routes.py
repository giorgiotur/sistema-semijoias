# ============================================================
# 🏢 EMPRESAS ROUTES — CADASTRO INICIAL E MULTIEMPRESA
# ============================================================
from fastapi import APIRouter, HTTPException, Depends, status
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session
from app.database import get_db
from app import models, schemas
from app.auth.hashing import Hash
from app.auth.dependencies import get_current_user, get_current_user_optional


router = APIRouter(prefix="/empresas", tags=["Empresas"])


# ============================================================
# 🌟 PRIMEIRO ACESSO: Cria empresa principal + usuário Master
# ============================================================
@router.post("/inicial", status_code=status.HTTP_201_CREATED)
def criar_empresa_inicial(dados: schemas.EmpresaCreate, db: Session = Depends(get_db)):
    """
    Cria a primeira empresa do sistema (empresa principal)
    e um usuário Master com senha padrão '123456'.
    """
    # 🔍 Verifica se já existe empresa
    existe_empresa = db.query(models.Empresa).first()
    if existe_empresa:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Já existe uma empresa cadastrada."
        )

    try:
        empresa = models.Empresa(**dados.dict())
        db.add(empresa)
        db.commit()
        db.refresh(empresa)

        senha_hash = Hash.bcrypt("123456")
        usuario_master = models.Usuario(
            nome=dados.nome,
            email=dados.email,
            senha_hash=senha_hash,
            perfil="Master",
            empresa_id=empresa.id,
            ativo=True,
            precisa_trocar_senha=True
        )
        db.add(usuario_master)
        db.commit()
        db.refresh(usuario_master)

        # ✅ Resposta compatível com o frontend
        return {
            "message": "Empresa e usuário Master criados com sucesso.",
            "empresa_id": empresa.id,
            "usuario_id": usuario_master.id,
            "login": dados.email,
            "senha_padrao": "123456"
        }

    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Erro ao criar empresa: {e}")


# ============================================================
# 🔐 CADASTRAR NOVA EMPRESA (apenas Master)
# ============================================================
@router.post("/", response_model=schemas.EmpresaOut, status_code=status.HTTP_201_CREATED)
def criar_empresa(
    dados: schemas.EmpresaCreate,
    db: Session = Depends(get_db),
    usuario=Depends(get_current_user)
):
    """
    Cria nova empresa (somente Master pode criar).
    """
    if usuario.perfil != "Master":
        raise HTTPException(status_code=403, detail="Apenas usuários Master podem criar novas empresas.")

    # Verifica duplicidade de CNPJ
    if dados.cnpj:
        empresa_existente = db.query(models.Empresa).filter(models.Empresa.cnpj == dados.cnpj).first()
        if empresa_existente:
            raise HTTPException(status_code=400, detail="Já existe uma empresa com este CNPJ.")

    nova_empresa = models.Empresa(**dados.dict())
    db.add(nova_empresa)
    db.commit()
    db.refresh(nova_empresa)
    return nova_empresa


# ============================================================
# 🌐 LISTAR EMPRESAS (multiempresa e primeiro acesso)
# ============================================================
from fastapi.responses import JSONResponse

@router.get("/", response_model=list[schemas.EmpresaOut])
def listar_empresas(
    db: Session = Depends(get_db),
    usuario=Depends(get_current_user_optional),  # ⬅️ Dependência opcional (aceita acesso sem login no 1º uso)
):
    """
    Lista empresas com controle multiempresa:
    - Se não houver empresa cadastrada → acesso liberado (primeiro acesso)
    - Se houver empresa → exige login válido
    - Master → vê todas as empresas
    - Admin / Vendedor / Cliente → vê apenas a empresa vinculada
    """

    # 🔍 Busca todas as empresas
    empresas = db.query(models.Empresa).all()

    # 🟢 Se não há nenhuma empresa cadastrada, liberar (primeiro acesso)
    if not empresas:
        return []

    # 🔒 Se há empresa cadastrada, exigir autenticação
    if not usuario:
        # ❌ Em vez de redirecionar para /login, retornamos JSON puro
        return JSONResponse(
            status_code=status.HTTP_401_UNAUTHORIZED,
            content={"detail": "Sessão expirada ou não autenticada. Faça login novamente."}
        )

    # 🧭 Filtro de visualização por tipo de usuário
    if usuario.perfil == "Master":
        # Master pode visualizar todas
        return empresas

    # Admin, Vendedor e Cliente só visualizam a própria empresa
    empresa_usuario = db.query(models.Empresa).filter(models.Empresa.id == usuario.empresa_id).first()
    if not empresa_usuario:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Empresa vinculada ao usuário não encontrada."
        )

    return [empresa_usuario]
