// ============================================================
// 🔐 AUTENTICAÇÃO — Sistema SemiJoias (v3.1)
// ============================================================


/**
 * Exibe mensagem de erro amigável
 */
function showAlert(message, type = "danger", duration = 4000) {
  const oldAlert = document.getElementById("dynamicAlert");
  if (oldAlert) oldAlert.remove();

  const alert = document.createElement("div");
  alert.id = "dynamicAlert";
  alert.className = `alert alert-${type} text-center position-fixed top-0 start-50 translate-middle-x shadow`;
  alert.style.zIndex = "9999";
  alert.style.width = "90%";
  alert.style.maxWidth = "420px";
  alert.style.marginTop = "20px";
  alert.textContent = message;
  document.body.appendChild(alert);

  setTimeout(() => alert.remove(), duration);
}

/**
 * Exibe spinner de carregamento no botão
 */
function toggleLoading(btn, state = true, text = "Entrando...") {
  if (!btn) return;
  if (state) {
    btn.disabled = true;
    btn.innerHTML = `<span class="spinner-border spinner-border-sm me-2" role="status" aria-hidden="true"></span>${text}`;
  } else {
    btn.disabled = false;
    btn.innerHTML = "Entrar";
  }
}

/**
 * Verifica se o token JWT está expirado
 */
export function isTokenExpired(token) {
  try {
    const payload = JSON.parse(atob(token.split(".")[1]));
    return Date.now() >= payload.exp * 1000;
  } catch (e) {
    return true;
  }
}

/**
 * Faz logout global e limpa o localStorage
 */
export function logout() {
  localStorage.removeItem("access_token");
  localStorage.removeItem("usuario_nome");
  localStorage.removeItem("usuario_email");
  localStorage.removeItem("usuario_perfil");
  localStorage.removeItem("empresa_id");
  localStorage.removeItem("precisa_trocar_senha");
  window.location.href = "/login";
}

// ============================================================
// 🟢 LOGIN
// ============================================================

export async function login(email, password) {
  const resp = await fetch("/auth/login", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ email, password }),
  });

  if (!resp.ok) {
    const erro = await resp.json().catch(() => ({}));
    throw new Error(erro.detail || "Erro ao autenticar.");
  }

  const data = await resp.json();

  // ✅ Armazena token e dados do usuário
  localStorage.setItem("access_token", data.access_token);
  localStorage.setItem("usuario_nome", data.usuario);
  localStorage.setItem("usuario_email", data.email);
  localStorage.setItem("usuario_perfil", data.perfil);
  localStorage.setItem("empresa_id", data.empresa_id);
  localStorage.setItem("precisa_trocar_senha", data.precisa_trocar_senha);

  return data;
}

export function getToken() {
  return localStorage.getItem("access_token");
}

export function getPerfil() {
  return localStorage.getItem("usuario_perfil");
}

export function getUsuarioNome() {
  return localStorage.getItem("usuario_nome");
}

export function getEmpresaId() {
  return localStorage.getItem("empresa_id");
}

// ============================================================
// 🧠 OBTÉM DADOS DO USUÁRIO LOGADO
// ============================================================

export async function getUser() {
  const token = localStorage.getItem("access_token");
  if (!token) {
    logout();
    return null;
  }

  if (isTokenExpired(token)) {
    showAlert("Sessão expirada. Faça login novamente.", "warning", 5000);
    logout();
    return null;
  }

  try {
    const response = await fetch("/auth/me", {
      headers: { Authorization: `Bearer ${token}` },
    });

    if (!response.ok) throw new Error("Falha ao obter usuário.");

    const data = await response.json();
    return data;
  } catch (error) {
    console.error("Erro ao obter usuário:", error);
    logout();
  }
}

// ============================================================
// 🕒 Validação automática de sessão
// ============================================================

export function validarSessao() {
  const token = localStorage.getItem("access_token");
  if (!token || isTokenExpired(token)) {
    showAlert("Sua sessão expirou. Faça login novamente.", "warning", 5000);
    logout();
  }
}
