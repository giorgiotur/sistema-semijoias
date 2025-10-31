// ============================
// 💎 FORNECEDORES.JS — Versão moderna (mobile-first)
// ============================

// Seletores principais
const tabelaBody = document.getElementById("tabelaFornecedores");
const formFornecedor = document.getElementById("formFornecedor");
const buscaInput = document.getElementById("buscaFornecedor");

// ============================================================
// 🆔 Controle global de edição
// ============================================================
let fornecedorEditandoId = null;

// ============================================================
// 🔐 Token JWT
// ============================================================
function getToken() {
  return (
    localStorage.getItem("access_token") ||
    localStorage.getItem("token") ||
    localStorage.getItem("jwt")
  );
}

// ============================================================
// 📥 Carregar fornecedores
// ============================================================
async function carregarFornecedores() {
  const token = getToken();
  if (!token) return;

  tabelaBody.innerHTML = `<p class="text-center text-muted py-3">Carregando fornecedores...</p>`;

  try {
    const resp = await fetch("/api/fornecedores/listar", {
      headers: { Authorization: `Bearer ${token}` },
    });

    if (!resp.ok) throw new Error("Falha ao carregar fornecedores");

    const fornecedores = await resp.json();
    renderFornecedores(fornecedores);
  } catch (err) {
    console.error(err);
    tabelaBody.innerHTML = `<p class="text-center text-danger py-3">Erro ao carregar fornecedores.</p>`;
  }
}

// ============================================================
// 🧾 Renderizar fornecedores (modo card)
// ============================================================
function renderFornecedores(lista) {
  if (!lista || lista.length === 0) {
    tabelaBody.innerHTML = `
      <div class="text-center text-muted py-4 small">
        Nenhum fornecedor cadastrado.
      </div>`;
    return;
  }

  tabelaBody.innerHTML = "";

  lista.forEach((f) => {
    const statusBadge = f.ativo
      ? `<span class="badge-status bg-success">Ativo</span>`
      : `<span class="badge-status bg-danger">Inativo</span>`;

    const card = document.createElement("div");
    card.className = "fornecedor-card";

    card.innerHTML = `
      <div class="d-flex justify-content-between align-items-start flex-wrap">
        <div class="fornecedor-info">
          <div class="fornecedor-header mb-1">${f.nome_fantasia || f.razao_social || "Sem nome"}</div>
          ${f.documento ? `<small><i class="bx bx-id-card"></i> ${f.documento}</small>` : ""}
          ${f.telefone ? `<small><i class="bx bx-phone"></i> ${f.telefone}</small>` : ""}
          ${f.email ? `<small><i class="bx bx-envelope"></i> ${f.email}</small>` : ""}
          ${statusBadge}
        </div>

        <div class="mt-2 d-flex justify-content-end gap-2 w-100">
          <button class="btn btn-outline-primary btn-acao" onclick="editarFornecedor(${f.fornecedor_id})" title="Editar">
            <i class="bx bx-edit"></i>
          </button>
          <button class="btn btn-outline-danger btn-acao" onclick="excluirFornecedor(${f.fornecedor_id})" title="Excluir">
            <i class="bx bx-trash"></i>
          </button>
        </div>
      </div>
    `;

    tabelaBody.appendChild(card);
  });
}

// ============================================================
// 🔎 Filtro de busca (tempo real)
// ============================================================
buscaInput?.addEventListener("input", () => {
  const termo = buscaInput.value.trim().toLowerCase();
  const cards = tabelaBody.querySelectorAll(".fornecedor-card");

  cards.forEach((card) => {
    const texto = card.textContent.toLowerCase();
    card.style.display = texto.includes(termo) ? "" : "none";
  });
});

// ============================================================
// 💾 SALVAR (CRIAR ou ATUALIZAR)
// ============================================================
formFornecedor?.addEventListener("submit", async (e) => {
  e.preventDefault();
  const token = getToken();
  if (!token) return;

  const fornecedor = {
    nome_fantasia: document.getElementById("nome_fantasia").value.trim(),
    cnpj_cpf: document.getElementById("documento").value.trim(),
    telefone: document.getElementById("telefone").value.trim(),
    email: document.getElementById("email").value.trim(),
    faixa_1_limite: parseFloat(document.getElementById("faixa1_valor").value) || 0,
    faixa_1_comissao: parseFloat(document.getElementById("faixa1_percentual").value) || 0,
    faixa_2_limite: parseFloat(document.getElementById("faixa2_valor").value) || 0,
    faixa_2_comissao: parseFloat(document.getElementById("faixa2_percentual").value) || 0,
    faixa_3_comissao: parseFloat(document.getElementById("faixa3_percentual").value) || 0,
    observacoes: document.getElementById("observacoes").value || "",
    ativo: document.getElementById("ativo").checked,
  };

  try {
    const url = fornecedorEditandoId
      ? `/fornecedores/${fornecedorEditandoId}`
      : `/fornecedores/criar`;
    const method = fornecedorEditandoId ? "PUT" : "POST";

    const resp = await fetch(url, {
      method,
      headers: {
        "Content-Type": "application/json",
        Authorization: `Bearer ${token}`,
      },
      body: JSON.stringify(fornecedor),
    });

    if (!resp.ok) throw new Error("Erro ao salvar fornecedor");

    const modal = bootstrap.Modal.getInstance(
      document.getElementById("modalFornecedor")
    );
    modal.hide();

    formFornecedor.reset();
    fornecedorEditandoId = null;
    await carregarFornecedores();

    Swal.fire({
      icon: "success",
      title: "Fornecedor salvo com sucesso!",
      timer: 1800,
      showConfirmButton: false,
    });
  } catch (err) {
    console.error(err);
    Swal.fire({
      icon: "error",
      title: "Erro ao salvar fornecedor",
      text: "Verifique os campos e tente novamente.",
    });
  }
});

// ============================================================
// ✏️ Editar fornecedor
// ============================================================
async function editarFornecedor(id) {
  fornecedorEditandoId = id;
  const token = getToken();
  if (!token) return;

  try {
    const resp = await fetch(`/api/fornecedores/${id}`, {
      headers: { Authorization: `Bearer ${token}` },
    });
    if (!resp.ok) throw new Error("Erro ao buscar fornecedor");

    const f = await resp.json();

    const modalEl = document.getElementById("modalFornecedor");
    const modal = new bootstrap.Modal(modalEl);
    modal.show();

    modalEl.addEventListener(
      "shown.bs.modal",
      () => {
        setTimeout(() => {
          document.getElementById("nome_fantasia").value = f.nome_fantasia || "";
          document.getElementById("documento").value = f.cnpj_cpf || "";
          document.getElementById("telefone").value = f.telefone || "";
          document.getElementById("email").value = f.email || "";

          document.getElementById("faixa1_valor").value = f.faixa_1_limite ?? "";
          document.getElementById("faixa1_percentual").value = f.faixa_1_comissao ?? "";
          document.getElementById("faixa2_valor").value = f.faixa_2_limite ?? "";
          document.getElementById("faixa2_percentual").value = f.faixa_2_comissao ?? "";
          document.getElementById("faixa3_percentual").value = f.faixa_3_comissao ?? "";

          document.getElementById("observacoes").value = f.observacoes || "";
          document.getElementById("ativo").checked = !!f.ativo;
        }, 100);
      },
      { once: true }
    );
  } catch (err) {
    console.error(err);
    Swal.fire({
      icon: "error",
      title: "Erro ao carregar fornecedor",
      text: "Não foi possível obter os dados do fornecedor.",
    });
  }
}

// ============================================================
// ⚙️ Inativar / Excluir fornecedor
// ============================================================
async function excluirFornecedor(id) {
  const token = getToken();
  if (!token) return;

  try {
    const respDetalhe = await fetch(`/api/fornecedores/${id}`, {
      headers: { Authorization: `Bearer ${token}` },
    });
    if (!respDetalhe.ok) throw new Error("Erro ao buscar status do fornecedor");
    const fornecedor = await respDetalhe.json();

    const ehAtivo = fornecedor.ativo;
    const titulo = ehAtivo
      ? "Inativar fornecedor?"
      : "Excluir definitivamente?";
    const texto = ehAtivo
      ? "O fornecedor será marcado como inativo e poderá ser reativado depois."
      : "Esta ação é permanente e removerá o fornecedor do banco.";
    const botaoConfirmacao = ehAtivo ? "Sim, inativar" : "Sim, excluir";

    const confirm = await Swal.fire({
      icon: ehAtivo ? "warning" : "error",
      title: titulo,
      text: texto,
      showCancelButton: true,
      confirmButtonText: botaoConfirmacao,
      cancelButtonText: "Cancelar",
    });

    if (!confirm.isConfirmed) return;

    const resp = await fetch(`/api/fornecedores/${id}`, {
      method: "DELETE",
      headers: { Authorization: `Bearer ${token}` },
    });

    if (!resp.ok) {
      const erro = await resp.json();
      throw new Error(erro.detail || "Erro ao processar exclusão.");
    }

    const msg = await resp.json();

    Swal.fire({
      icon: "success",
      title: msg.message,
      timer: 1800,
      showConfirmButton: false,
    });

    await carregarFornecedores();
  } catch (err) {
    console.error(err);
    Swal.fire({
      icon: "error",
      title: "Erro ao processar ação",
      text: err.message,
    });
  }
}

// ============================================================
// 🚀 Inicialização
// ============================================================
document.addEventListener("DOMContentLoaded", carregarFornecedores);
