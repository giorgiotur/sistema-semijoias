// ======================================================
// 📁 /static/js/clientes.js (versão otimizada)
// ======================================================
// → Refatorado para uso moderno: delegação de eventos, toasts Bootstrap,
//   feedback visual, e código mais limpo.
// ======================================================

const ClientesApp = (() => {
  // ======================================================
  // 🔧 Seletores principais
  // ======================================================
  const tabelaBody = document.querySelector("#tabelaClientes tbody");
  const form = document.getElementById("formNovoCliente");
  const modalCliente = document.getElementById("modalNovoCliente");
  const campoBusca = document.getElementById("campoBusca");
  const cepInput = document.getElementById("cep");
  const logradouroInput = document.getElementById("logradouro");
  const bairroInput = document.getElementById("bairro");
  const cidadeInput = document.getElementById("cidade");
  const ufInput = document.getElementById("uf");

  // ======================================================
  // 🔔 Toast Bootstrap utilitário
  // ======================================================
  function showToast(message, type = "info") {
    const existing = document.getElementById("toast-container");
    const container =
      existing ||
      Object.assign(document.body.appendChild(document.createElement("div")), {
        id: "toast-container",
        className: "toast-container position-fixed bottom-0 end-0 p-3",
      });

    const colors = {
      success: "bg-success text-white",
      error: "bg-danger text-white",
      warning: "bg-warning text-dark",
      info: "bg-primary text-white",
    };

    const toast = document.createElement("div");
    toast.className = `toast align-items-center border-0 show ${colors[type]}`;
    toast.role = "alert";
    toast.innerHTML = `
      <div class="d-flex">
        <div class="toast-body">${message}</div>
        <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast"></button>
      </div>
    `;
    container.appendChild(toast);
    setTimeout(() => toast.remove(), 4000);
  }

  // ======================================================
  // 🔐 Token utilitário
  // ======================================================
  function getToken() {
    return (
      localStorage.getItem("access_token") ||
      localStorage.getItem("token") ||
      localStorage.getItem("jwt")
    );
  }

  // ======================================================
  // 🧹 CEP — feedback e limpeza
  // ======================================================
  function mostrarFeedback(mensagem, tipo) {
    let feedback = document.getElementById("cep-feedback");
    if (!feedback) {
      feedback = document.createElement("small");
      feedback.id = "cep-feedback";
      feedback.style.display = "block";
      feedback.style.marginTop = "5px";
      cepInput.parentNode.appendChild(feedback);
    }

    feedback.textContent = mensagem;
    feedback.style.color =
      tipo === "erro"
        ? "#dc3545"
        : tipo === "loading"
        ? "#ffc107"
        : "#28a745";
  }

  function limparCamposEndereco() {
    logradouroInput.value = "";
    bairroInput.value = "";
    cidadeInput.value = "";
    ufInput.value = "";
  }

  async function buscarCEP(cep) {
    const cepLimpo = cep.replace(/\D/g, "");
    if (cepLimpo.length !== 8) {
      mostrarFeedback("❌ CEP inválido. Digite 8 números.", "erro");
      limparCamposEndereco();
      return;
    }

    mostrarFeedback("⏳ Consultando CEP...", "loading");
    try {
      const r = await fetch(`https://viacep.com.br/ws/${cepLimpo}/json/`);
      const data = await r.json();
      if (data.erro) {
        mostrarFeedback("⚠️ CEP não encontrado.", "erro");
        limparCamposEndereco();
        return;
      }
      logradouroInput.value = data.logradouro || "";
      bairroInput.value = data.bairro || "";
      cidadeInput.value = data.localidade || "";
      ufInput.value = data.uf || "";
      mostrarFeedback("✅ Endereço encontrado!", "sucesso");
    } catch {
      mostrarFeedback("❌ Erro ao consultar o CEP.", "erro");
    }
  }

  // ======================================================
  // 🕐 Máscaras e CEP input
  // ======================================================
  function aplicarMascaras() {
    document.getElementById("cpf").addEventListener("input", (e) => {
      let v = e.target.value.replace(/\D/g, "");
      v = v.replace(/(\d{3})(\d)/, "$1.$2");
      v = v.replace(/(\d{3})(\d)/, "$1.$2");
      v = v.replace(/(\d{3})(\d{1,2})$/, "$1-$2");
      e.target.value = v;
    });

    document.getElementById("telefone").addEventListener("input", (e) => {
      let v = e.target.value.replace(/\D/g, "");
      v = v.replace(/^(\d{2})(\d)/g, "($1) $2");
      v = v.replace(/(\d{5})(\d)/, "$1-$2");
      e.target.value = v;
    });

    let timeout;
    cepInput.addEventListener("input", (e) => {
      let v = e.target.value.replace(/\D/g, "");
      if (v.length > 8) v = v.slice(0, 8);
      if (v.length > 5) v = v.replace(/(\d{5})(\d{1,3})/, "$1-$2");
      e.target.value = v;
    });
    cepInput.addEventListener("keyup", () => {
      clearTimeout(timeout);
      const v = cepInput.value.replace(/\D/g, "");
      if (v.length === 8) timeout = setTimeout(() => buscarCEP(v), 600);
      else limparCamposEndereco();
    });
  }

  // ======================================================
  // 📋 Carregar lista de clientes
  // ======================================================
  async function carregarClientes(filtro = "") {
    tabelaBody.innerHTML = `
      <tr><td colspan="7" class="text-center text-muted">Carregando...</td></tr>
    `;

    const token = getToken();
    if (!token) {
      showToast("Sessão expirada. Faça login novamente.", "error");
      setTimeout(() => (window.location.href = "/login"), 2500);
      return;
    }

    try {
      let url = "/clientes/listar";
      if (filtro) url += `?q=${encodeURIComponent(filtro.trim())}`;

      const resp = await fetch(url, {
        method: "GET",
        headers: { Authorization: `Bearer ${token}` },
      });

      if (!resp.ok) throw new Error("Falha ao buscar clientes");
      const payload = await resp.json();
      const clientes = payload?.clientes ?? [];

      if (!clientes.length) {
        tabelaBody.innerHTML = `
          <tr><td colspan="7" class="text-center text-muted">Nenhum cliente encontrado.</td></tr>`;
        return;
      }

      tabelaBody.innerHTML = clientes
        .map(
            (c) => `
            <tr 
                data-id="${c.id}"
                data-nome="${c.nome || ''}"
                data-cpf="${c.cpf || ''}"
                data-email="${c.email || ''}"
                data-telefone="${c.telefone || ''}"
                data-cep="${c.cep || ''}"
                data-logradouro="${c.logradouro || ''}"
                data-numero="${c.numero || ''}"
                data-bairro="${c.bairro || ''}"
                data-cidade="${c.cidade || ''}"
                data-uf="${c.uf || ''}"
                data-data-nascimento="${c.data_nascimento || ''}"
            >
                <td>${c.nome || "-"}</td>
                <td>${c.cpf || "-"}</td>
                <td>${c.email || "-"}</td>
                <td>${c.telefone || "-"}</td>
                <td>${c.cidade || "-"}</td>
                <td>${c.uf || "-"}</td>
                <td class="text-center">
                <button class="btn btn-sm btn-outline-primary me-1" data-action="editar">
                    <i class="bx bx-edit"></i>
                </button>
                <button class="btn btn-sm btn-outline-danger" data-action="excluir">
                    <i class="bx bx-trash"></i>
                </button>
                </td>
            </tr>`
        )
        .join("");

    } catch (erro) {
      console.error("❌ Erro ao carregar clientes:", erro);
      tabelaBody.innerHTML = `
        <tr><td colspan="7" class="text-center text-danger">Erro ao carregar dados.</td></tr>`;
    }
  }

  // ======================================================
  // ✏️ Abrir Modal de Edição (corrigido com endereço completo)
  // ======================================================
  function abrirModalEditar(cliente) {
    console.log("✏️ Editando cliente:", cliente); // Debug visual

    const form = document.getElementById("formNovoCliente");
    const modalCliente = document.getElementById("modalNovoCliente");

    // Preenche campos principais
    document.getElementById("cliente-id").value = cliente.id || "";
    document.getElementById("nome").value = cliente.nome || "";
    document.getElementById("cpf").value = cliente.cpf || "";
    document.getElementById("email").value = cliente.email || "";
    document.getElementById("telefone").value = cliente.telefone || "";

    // 🔹 Campos de endereço
    document.getElementById("cep").value = cliente.cep || "";
    document.getElementById("logradouro").value = cliente.logradouro || "";
    document.getElementById("numero").value = cliente.numero || "";
    document.getElementById("bairro").value = cliente.bairro || "";
    document.getElementById("cidade").value = cliente.cidade || "";
    document.getElementById("uf").value = cliente.uf || "";

    // 🔹 Data de nascimento
    const data = cliente.data_nascimento || "";
    document.getElementById("data_nascimento").value = data
      ? data.substring(0, 10)
      : "";

    // Atualiza o título e modo do formulário
    document.getElementById("titulo-modal-cliente").innerText = "Editar Cliente";
    document.getElementById("botao-salvar").innerText = "Salvar Alterações";
    form.setAttribute("data-modo", "editar");

    // Exibe o modal
    const modal = new bootstrap.Modal(modalCliente);
    modal.show();
  }



  // ======================================================
  // ❌ Excluir Cliente
  // ======================================================
  async function excluirCliente(id) {
    if (!confirm("Tem certeza que deseja excluir este cliente?")) return;
    const token = getToken();

    try {
      const resp = await fetch(`/clientes/${id}`, {
        method: "DELETE",
        headers: { Authorization: `Bearer ${token}` },
      });

      if (!resp.ok) throw new Error("Falha ao excluir cliente");
      showToast("Cliente excluído com sucesso!", "success");
      await carregarClientes();
    } catch (erro) {
      console.error(erro);
      showToast("Erro ao excluir cliente.", "error");
    }
  }

  // ======================================================
  // 💾 Salvar Cliente (novo / editar)
  // ======================================================
  async function salvarCliente(e) {
    e.preventDefault();

    const cliente = {
      nome: nome.value.trim(),
      cpf: cpf.value.trim(),
      email: email.value.trim(),
      telefone: telefone.value.trim(),
      cep: cep.value.trim(),
      logradouro: logradouroInput.value.trim(),
      numero: numero.value.trim(),
      bairro: bairro.value.trim(),
      cidade: cidade.value.trim(),
      uf: uf.value.trim().toUpperCase(),
      data_nascimento: document.getElementById("data_nascimento").value || null,
    };

    const modo = form.getAttribute("data-modo");
    let url = "/clientes/criar",
      metodo = "POST";

    if (modo === "editar") {
      const id = document.getElementById("cliente-id").value;
      url = `/clientes/${id}`;
      metodo = "PUT";
    }

    const token = getToken();
    try {
      const r = await fetch(url, {
        method: metodo,
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify(cliente),
      });

      if (!r.ok) {
        const err = await r.json().catch(() => ({}));
        throw new Error(err.detail || "Falha ao salvar cliente");
      }

      bootstrap.Modal.getInstance(modalCliente).hide();
      form.reset();
      await carregarClientes();
      showToast("Cliente salvo com sucesso!", "success");
    } catch (err) {
      showToast("Erro ao salvar cliente.", "error");
      console.error(err);
    }
  }

  // ======================================================
  // ⚡ Delegação de eventos (editar/excluir)
  // ======================================================
  tabelaBody.addEventListener("click", (e) => {
    const btn = e.target.closest("button");
    if (!btn) return;

    const tr = btn.closest("tr");
    const id = tr.dataset.id;

    if (btn.dataset.action === "editar") {
      const cliente = {
        id,
        nome: tr.dataset.nome,
        cpf: tr.dataset.cpf,
        email: tr.dataset.email,
        telefone: tr.dataset.telefone,
        cep: tr.dataset.cep,
        logradouro: tr.dataset.logradouro,
        numero: tr.dataset.numero,
        bairro: tr.dataset.bairro,
        cidade: tr.dataset.cidade,
        uf: tr.dataset.uf,
        data_nascimento: tr.dataset.dataNascimento,
      };
      abrirModalEditar(cliente);
    } else if (btn.dataset.action === "excluir") {
      excluirCliente(id);
    }
  });

  // ======================================================
  // 🔍 Busca em tempo real
  // ======================================================
  let buscaTimeout;
  campoBusca.addEventListener("input", () => {
    clearTimeout(buscaTimeout);
    buscaTimeout = setTimeout(
      () => carregarClientes(campoBusca.value.trim()),
      400
    );
  });

  // ======================================================
  // 🚀 Inicialização
  // ======================================================
  function init() {
    aplicarMascaras();
    carregarClientes();
    form.addEventListener("submit", salvarCliente);
  }

  return { init };
})();

// ======================================================
// 🚀 Iniciar ao carregar DOM
// ======================================================
document.addEventListener("DOMContentLoaded", ClientesApp.init);
