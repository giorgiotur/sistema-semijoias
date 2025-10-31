# ============================================================
# 🔐 CONTROLE DE PERMISSÕES DE USUÁRIO
# ============================================================
from typing import Iterable, Optional
from fastapi import HTTPException, status

# ============================================================
# 🎯 PERFIS AUTORIZADOS PADRÃO
# ============================================================
# Esta lista é usada por endpoints administrativos (ex: produtos, empresas, usuários)
# Pode ajustar conforme os perfis existentes no seu banco (Admin, Master, Vendedor, etc.)
PERFIS_AUTORIZADOS = ["master", "admin", "gerente"]

# ============================================================
# 🔒 VERIFICAÇÃO DE PERMISSÃO
# ============================================================
def verificar_permissao(
    usuario,
    perfis_permitidos: Iterable[str] = PERFIS_AUTORIZADOS,
    empresa_id: Optional[int] = None
) -> bool:
    """
    Verifica se o usuário tem permissão para executar uma ação.

    Regras:
    - Se `usuario` for None -> HTTP 401 (não autenticado).
    - Se `usuario.perfil` for "Master" -> permitido sempre (override global).
    - Se `usuario.perfil` NÃO estiver em `perfis_permitidos` -> HTTP 403 (acesso negado).
    - Se `empresa_id` estiver informado:
        - Usuários com perfil diferente de "Master" só podem agir se
          `usuario.empresa_id == empresa_id`. Caso contrário, HTTP 403.

    Parâmetros:
    - usuario: objeto retornado por get_current_user (deve ter .perfil e .empresa_id)
    - perfis_permitidos: lista de perfis autorizados (default: PERFIS_AUTORIZADOS)
    - empresa_id: (opcional) id da empresa que está sendo acessada/alterada

    Retorna:
    - True se autorizado.
    - Lança HTTPException caso não autorizado.
    """
    if usuario is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Usuário não autenticado."
        )

    perfil = getattr(usuario, "perfil", None)
    if perfil is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Perfil do usuário não encontrado."
        )

    # Master sempre pode (override total)
    if str(perfil).lower() == "master":
        return True

    # Normaliza perfis permitidos (case-insensitive)
    perfis_norm = {str(p).lower() for p in perfis_permitidos}
    if str(perfil).lower() not in perfis_norm:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Acesso negado: perfil não autorizado."
        )

    # Verifica multiempresa (quando informado)
    if empresa_id is not None:
        empresa_usuario = getattr(usuario, "empresa_id", None)
        if empresa_usuario is None:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Empresa do usuário não definida."
            )
        if empresa_usuario != empresa_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Acesso negado à empresa informada."
            )

    return True
