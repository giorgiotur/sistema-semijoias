// ============================================================
// 💍 PRODUTOS.JS — versão atualizada
// ============================================================

// ----------------------------
// 🔐 Autenticação e variáveis
// ----------------------------
function getToken() {
  return (
    localStorage.getItem("access_token") ||
    localStorage.getItem("token") ||
    localStorage.getItem("jwt")
  );
}

// ✅ declara o token aqui, logo após a função
const token = getToken();

if (!token) {
  Swal.fire({
    icon: "error",
    title: "Sessão expirada",
    text: "Faça login novamente.",
  }).then(() => (window.location.href = "/login"));
}

// ----------------------------
// ⚙️ Variáveis principais
// ----------------------------
const API_URL = "/api/produtos";

// 🧾 Formulários separados para cada modal
const formProdutoNovo   = document.getElementById("formProdutoNovo");
const formProdutoEditar = document.getElementById("formProdutoEditar");

// 🪟 Instâncias independentes de modais
const modalNovoProduto   = new bootstrap.Modal(document.getElementById("modalNovoProduto"));
const modalEditarProduto = new bootstrap.Modal(document.getElementById("modalEditarProduto"));


// 🔍 Campo de busca
const campoBusca = document.getElementById("buscaProduto");

// 🧾 Listas (desktop + mobile)
const listaDesktop = document.getElementById("listaProdutosDesktop");
const listaMobile = document.getElementById("listaProdutosMobile");


// ============================================================
// 📦 Carregar Fornecedores — NOVA ESTRUTURA (Novo / Editar)
// ============================================================

// Helper genérico: preenche um <select> de fornecedores
async function _carregarFornecedoresNoSelect(selectEl) {
  const token =
    localStorage.getItem("access_token") ||
    localStorage.getItem("token") ||
    localStorage.getItem("jwt");

  if (!selectEl) {
    console.warn("⚠️ Select de fornecedor não encontrado para preenchimento.");
    return;
  }

  selectEl.innerHTML = `<option value="">Carregando fornecedores...</option>`;
  selectEl.disabled = true;

  try {
    const resp = await fetch("/api/fornecedores/listar", {
      headers: { Authorization: `Bearer ${token}` },
    });
    if (!resp.ok) throw new Error("Falha ao carregar fornecedores.");

    const fornecedores = await resp.json();
    console.debug("📦 Fornecedores carregados:", fornecedores);

    let opcoes = `<option value="">Selecione...</option>`;
    if (Array.isArray(fornecedores) && fornecedores.length > 0) {
      for (const f of fornecedores) {
        const id = String(f.id ?? f.fornecedor_id);
        const nome = f.nome_fantasia ?? f.razao_social ?? f.nome ?? "(Sem nome)";
        opcoes += `<option value="${id}">${nome}</option>`;
      }
    } else {
      opcoes += `<option disabled>Nenhum fornecedor encontrado</option>`;
    }

    // Garante que a troca do innerHTML aconteça após o próximo frame
    await new Promise((resolve) => {
      requestAnimationFrame(() => {
        selectEl.innerHTML = opcoes;
        selectEl.disabled = false;
        resolve();
      });
    });
  } catch (err) {
    console.error("❌ Erro ao carregar fornecedores:", err);
    selectEl.innerHTML = `<option value="">Erro ao carregar fornecedores</option>`;
    selectEl.disabled = true;
  }
}

// 🔹 Preenche o select do modal NOVO
async function carregarFornecedoresNovo() {
  const selectNovo = document.getElementById("fornecedorNovo");
  await _carregarFornecedoresNoSelect(selectNovo);
}

// 🔹 Preenche o select do modal EDITAR
async function carregarFornecedoresEditar() {
  const selectEditar = document.getElementById("fornecedorEditar");
  await _carregarFornecedoresNoSelect(selectEditar);
}


// ============================
// 📋 1. Carregar produtos
// ============================
async function carregarProdutos(busca = "") {
  const tabela = document.getElementById("listaProdutosDesktop");
  const mobile = document.getElementById("listaProdutosMobile");

  // Mostra indicador de carregamento
  tabela.innerHTML = `
    <tr><td colspan="7" class="text-center text-muted py-4">Carregando produtos...</td></tr>`;
  if (mobile) {
    mobile.innerHTML = `<div class="col-12 text-center text-muted py-3">Carregando produtos...</div>`;
  }

  try {
    const resp = await fetch(`/api/produtos/?busca=${encodeURIComponent(busca)}`, {
      headers: { Authorization: `Bearer ${token}` }
    });

    if (!resp.ok) {
      throw new Error("Falha ao buscar produtos");
    }

    const data = await resp.json();

    // ✅ Agora os produtos estão em data.produtos
    const produtos = data.produtos || [];

    if (!produtos.length) {
      tabela.innerHTML = `
        <tr><td colspan="7" class="text-center text-muted py-4">Nenhum produto cadastrado</td></tr>`;
      if (mobile) {
        mobile.innerHTML = `<div class="col-12 text-center text-muted py-4">Nenhum produto cadastrado.</div>`;
      }
      return;
    }

    // 💻 Tabela desktop
    tabela.innerHTML = produtos
      .map(
        (p) => `
        <tr>
          <td><span class="badge bg-label-secondary">${p.codigo_interno || '-'}</span></td>
          <td><img src="${p.imagem_url || '/static/img/sem-foto.png'}" class="rounded" style="width:60px;height:60px;object-fit:cover;"></td>
          <td>${p.nome}</td>
          <td>${p.categoria || '-'}</td>
          <td>${p.fornecedor_nome || '-'}</td>
          <td>R$ ${p.preco_venda?.toFixed(2) || '0,00'}</td>
          <td>${p.estoque_atual ?? 0}</td>
          <td class="text-end">
            <button class="btn btn-sm btn-outline-primary me-1" onclick="editarProduto(${p.id})">
              <i class="bx bx-edit"></i>
            </button>
            <button class="btn btn-sm btn-outline-warning me-1" onclick="abrirGaleria(${p.id})">
              <i class="bx bx-images"></i>
            </button>
            <button class="btn btn-sm btn-outline-danger" onclick="excluirProduto(${p.id})">
              <i class="bx bx-trash"></i>
            </button>
          </td>
        </tr>`
      )
      .join("");

    // 📱 Cards mobile (caso exista)
    if (mobile) {
      mobile.innerHTML = produtos
        .map(
          (p) => `
          <div class="col-12">
            <div class="card shadow-sm border-0 rounded-4 h-100">
              <img src="${p.imagem_url || '/static/img/sem-foto.png'}"
                   class="card-img-top rounded-top-4"
                   style="height:180px; object-fit:cover;">
              <div class="card-body p-3">
                <h6 class="fw-bold mb-1 mb-0">${p.nome}</h6>
                <p class="text-muted small mb-2">Cód: ${p.codigo_interno || '-'}</p>
                <p class="text-muted small mb-2">${p.categoria || ''}</p>
                <div class="d-flex justify-content-between align-items-center mb-2">
                  <span class="fw-semibold text-success">R$ ${p.preco_venda?.toFixed(2) || '0,00'}</span>
                  <span class="badge bg-light text-dark">${p.estoque_atual ?? 0} unid.</span>
                </div>
                <p class="text-muted small mb-0">${p.fornecedor_nome || '-'}</p>
              </div>
              <div class="card-footer bg-transparent border-0 d-flex justify-content-end gap-2 pb-3">
                <button class="btn btn-sm btn-outline-primary" onclick="editarProduto(${p.id})"><i class="bx bx-edit"></i></button>
                <button class="btn btn-sm btn-outline-warning" onclick="abrirGaleria(${p.id})"><i class="bx bx-images"></i></button>
                <button class="btn btn-sm btn-outline-danger" onclick="excluirProduto(${p.id})"><i class="bx bx-trash"></i></button>
              </div>
            </div>
          </div>`
        )
        .join("");
    }
  } catch (err) {
    console.error("Erro ao carregar produtos:", err);
    tabela.innerHTML = `
      <tr><td colspan="7" class="text-center text-danger py-4">Erro ao carregar produtos</td></tr>`;
    if (mobile) {
      mobile.innerHTML = `<div class="col-12 text-center text-danger py-4">Erro ao carregar produtos.</div>`;
    }
  }
}

// ----------------------------
// 💎 Renderização (tabela e cards)
// ----------------------------
function renderTabela(produtos) {
  let html = `
    <div class="card">
      <div class="table-responsive text-nowrap">
        <table class="table align-middle">
          <thead class="table-light">
            <tr>
              <th>Imagem</th>
              <th>Nome</th>
              <th>Categoria</th>
              <th>Fornecedor</th>
              <th>Preço</th>
              <th>Estoque</th>
              <th>Ações</th>
            </tr>
          </thead>
          <tbody>
  `;

  produtos.forEach((p) => {
    const imagem = p.imagem_url
      ? `<img src="/static/uploads/produtos/${p.imagem_url}" class="rounded" width="60" height="60" style="object-fit:cover;">`
      : `<i class="bx bx-image text-muted fs-4"></i>`;

    html += `
      <tr>
        <td>${imagem}</td>
        <td>${p.nome}</td>
        <td>${p.categoria || "-"}</td>
        <td>${p.fornecedor_nome || "-"}</td>
        <td>R$ ${p.preco_venda?.toFixed(2) || "0.00"}</td>
        <td>${p.estoque_atual || 0}</td>
        <td>
          <button class="btn btn-sm btn-outline-primary me-1" onclick="editarProduto(${p.id})">
            <i class="bx bx-edit"></i>
          </button>
          <button class="btn btn-sm btn-outline-danger" onclick="excluirProduto(${p.id})">
            <i class="bx bx-trash"></i>
          </button>
        </td>
      </tr>`;
  });

  html += `</tbody></table></div></div>`;
  return html;
}

function renderCards(produtos) {
  let html = `<div class="row g-2">`;

  produtos.forEach((p) => {
    const imagem = p.imagem_url
      ? `<img src="/static/uploads/produtos/${p.imagem_url}" class="img-fluid rounded" style="height:100px;object-fit:cover;">`
      : `<div class="bg-light d-flex align-items-center justify-content-center rounded" style="height:100px;">
          <i class="bx bx-image text-muted fs-1"></i>
        </div>`;

    html += `
      <div class="col-12">
        <div class="card shadow-sm border-0 rounded-3">
          <div class="card-body d-flex align-items-center">
            <div style="width:100px">${imagem}</div>
            <div class="ms-3 flex-grow-1">
              <h6 class="mb-1 fw-semibold text-truncate">${p.nome}</h6>
              <small class="text-muted d-block mb-1">${p.categoria || "Sem categoria"}</small>
              <small class="text-muted d-block mb-1">Estoque: <b>${p.estoque_atual || 0}</b></small>
              <div class="fw-bold text-primary fs-6">R$ ${p.preco_venda?.toFixed(2) || "0.00"}</div>
            </div>
            <button class="btn btn-sm btn-outline-danger ms-2" onclick="excluirProduto(${p.id})">
              <i class="bx bx-trash"></i>
            </button>
          </div>
        </div>
      </div>`;
  });

  html += `</div>`;
  return html;
}

// ============================
// 💾 CRIAR (POST) — formProdutoNovo
// ============================
formProdutoNovo?.addEventListener("submit", async (e) => {
  e.preventDefault();

  try {
    // 🧩 Coleta e normalização
    const dados = Object.fromEntries(new FormData(formProdutoNovo).entries());
    dados.preco_venda   = parseFloat(dados.preco_venda || 0);
    dados.estoque_atual = parseInt(dados.estoque_atual || 0);
    dados.fornecedor_id = (document.getElementById("fornecedorNovo")?.value || "") || null;

    // campos de texto
    dados.codigo_barras = dados.codigo_barras?.trim() || null;
    dados.nome          = dados.nome?.trim() || "";
    dados.categoria     = dados.categoria?.trim() || "";
    dados.descricao     = dados.descricao?.trim() || "";

    // 🧾 Validação básica
    if (!dados.nome) {
      Swal.fire({
        icon: "warning",
        title: "Campo obrigatório",
        text: "Por favor, preencha o nome do produto antes de salvar.",
        confirmButtonColor: "#6f42c1",
      });
      return;
    }

    // 📦 Monta FormData multipart (suporta imagem)
    const formData = new FormData();
    for (const [k, v] of Object.entries(dados)) {
      if (v !== null && v !== undefined && v !== "") formData.append(k, v);
    }

    // 📸 Imagem do modal NOVO
    const inputFotoNovo = document.getElementById("foto_produto_novo");
    if (inputFotoNovo?.files?.length > 0) {
      formData.append("foto_produto", inputFotoNovo.files[0]);
    }

    // 🚀 POST /api/produtos
    const response = await fetch("/api/produtos/", {
      method: "POST",
      headers: { Authorization: `Bearer ${token}` },
      body: formData,
    });

    // ⚠️ Tratamento de erro
    if (!response.ok) {
      const erro = await response.json().catch(() => ({}));
      let msg = "Verifique os campos e tente novamente.";
      if (erro.detail) {
        msg = Array.isArray(erro.detail)
          ? erro.detail.map((e) => `• ${e.loc?.at(-1)} → ${e.msg}`).join("\n")
          : erro.detail;
      }
      Swal.fire({
        icon: "error",
        title: "Erro ao cadastrar produto",
        html: `<pre style="text-align:left; white-space:pre-wrap;">${msg}</pre>`,
        confirmButtonColor: "#6f42c1",
      });
      return;
    }

    // ✅ Sucesso na criação
    const resposta = await response.json();
    const prod = resposta.produto || resposta;

    // Fecha o modal antes de exibir a mensagem
    const modalNovo = bootstrap.Modal.getInstance(document.getElementById("modalNovoProduto"));
    if (modalNovo) modalNovo.hide();

    // remove backdrop e bloqueio de scroll do Bootstrap
    document.querySelectorAll(".modal-backdrop").forEach(el => el.remove());
    document.body.classList.remove("modal-open");
    document.body.style = "";

    // 🕓 Aguarda o fade-out do modal para exibir feedback
    setTimeout(() => {
      Swal.fire({
        icon: "success",
        title: "Produto cadastrado com sucesso! 🎉",
        html: `<b>${prod.nome}</b><br>Fornecedor: ${prod.fornecedor_nome || "—"}<br>Código interno: ${prod.codigo_interno || "—"}`,
        timer: 2500,
        showConfirmButton: false,
      });
    }, 400);

    // 🔄 Recarrega produtos após a criação
    setTimeout(() => carregarProdutos(), 500);

  } catch (err) {
    Swal.fire({
      icon: "error",
      title: "Erro",
      text: err.message || "Falha ao cadastrar produto.",
      confirmButtonColor: "#6f42c1",
    });
  }
});


// ============================
// ✏️ ATUALIZAR (PUT) — formProdutoEditar
// ============================
formProdutoEditar?.addEventListener("submit", async (e) => {
  e.preventDefault();

  try {
    // ⚠️ ID do produto em edição vem no botão submit (dataset.editando)
    const btn = e.submitter;
    const id  = btn?.dataset?.editando;
    if (!id) {
      Swal.fire({ icon: "warning", title: "Sem referência", text: "ID do produto não encontrado para atualização." });
      return;
    }

    // 🧩 Coleta e normalização
    const dados = Object.fromEntries(new FormData(formProdutoEditar).entries());

    dados.preco_venda   = parseFloat(dados.preco_venda || 0);
    dados.estoque_atual = parseInt(dados.estoque_atual || 0);

    // select fornecedor do modal EDITAR
    dados.fornecedor_id = (document.getElementById("fornecedorEditar")?.value || "") || null;

    dados.codigo_barras = dados.codigo_barras?.trim() || null;
    dados.nome          = dados.nome?.trim() || "";
    dados.categoria     = dados.categoria?.trim() || "";
    dados.descricao     = dados.descricao?.trim() || "";

    if (!dados.nome) {
      Swal.fire({
        icon: "warning",
        title: "Campo obrigatório",
        text: "Por favor, preencha o nome do produto.",
        confirmButtonColor: "#6f42c1",
      });
      return;
    }

    // FormData multipart (suporta imagem)
    const formData = new FormData();
    for (const [k, v] of Object.entries(dados)) {
      if (v !== null && v !== undefined && v !== "") formData.append(k, v);
    }

    // Imagem do modal EDITAR
    const inputFotoEditar = document.getElementById("foto_produto_editar");
    if (inputFotoEditar?.files?.length > 0) {
      formData.append("foto_produto", inputFotoEditar.files[0]);
    }

    // PUT /api/produtos/{id}
    const response = await fetch(`/api/produtos/${id}`, {
      method: "PUT",
      headers: { Authorization: `Bearer ${token}` },
      body: formData,
    });

    if (!response.ok) {
      const erro = await response.json().catch(() => ({}));
      let msg = "Verifique os campos e tente novamente.";
      if (erro.detail) {
        msg = Array.isArray(erro.detail)
          ? erro.detail.map((e) => `• ${e.loc?.at(-1)} → ${e.msg}`).join("\n")
          : erro.detail;
      }
      Swal.fire({
        icon: "error",
        title: "Erro ao atualizar produto",
        html: `<pre style="text-align:left; white-space:pre-wrap;">${msg}</pre>`,
        confirmButtonColor: "#6f42c1",
      });
      return;
    }

    const resposta = await response.json();
    const prod = resposta.produto || resposta;

    Swal.fire({
      icon: "success",
      title: "Produto atualizado!",
      html: `<b>${prod.nome}</b><br>Fornecedor: ${prod.fornecedor_nome || "—"}<br>Código interno: ${prod.codigo_interno || "—"}`,
      timer: 2000,
      showConfirmButton: false,
    });

    // Fecha modal EDITAR e limpa backdrop
    modalEditarProduto.hide();
    document.querySelectorAll(".modal-backdrop").forEach(el => el.remove());
    document.body.classList.remove("modal-open");
    document.body.style = "";

    carregarProdutos();
  } catch (err) {
    Swal.fire({
      icon: "error",
      title: "Erro",
      text: err.message || "Falha ao atualizar produto.",
    });
  }
});


// ============================================================
// ✏️ EDITAR PRODUTO — modal dedicado de edição (2025)
// ============================================================
async function editarProduto(id) {
  try {
    console.debug("🟢 Editando produto ID:", id);

    // 1) Buscar dados do produto
    const resp = await fetch(`/api/produtos/${id}`, {
      headers: { Authorization: `Bearer ${token}` },
    });
    if (!resp.ok) throw new Error("Falha ao buscar produto.");
    const produto = await resp.json();
    console.debug("🔍 Produto carregado:", produto);

    // 2) Preencher campos do MODAL DE EDIÇÃO (ids com sufixo Editar)
    const lblCod = document.getElementById("lblCodigoInternoEditar");
    if (lblCod) lblCod.textContent = produto.codigo_interno || "—";

    const nomeEl      = document.getElementById("nomeEditar");
    const descEl      = document.getElementById("descricaoEditar");
    const barrasEl    = document.getElementById("codigo_barras_editar");
    const precoEl     = document.querySelector("#formProdutoEditar [name='preco_venda']");
    const estoqueEl   = document.querySelector("#formProdutoEditar [name='estoque_atual']");
    const categoriaEl = document.querySelector("#formProdutoEditar select[name='categoria']");

    if (nomeEl)      nomeEl.value      = produto.nome || "";
    if (descEl)      descEl.value      = produto.descricao || "";
    if (barrasEl)    barrasEl.value    = produto.codigo_barras || "";
    if (precoEl)     precoEl.value     = produto.preco_venda ?? "";
    if (estoqueEl)   estoqueEl.value   = produto.estoque_atual ?? "";
    if (categoriaEl) categoriaEl.value = produto.categoria || "";

    // 3) Imagem no modal EDITAR
    const previewEditar = document.getElementById("previewImagemEditar");
    if (previewEditar) {
      if (produto.imagem_url && String(produto.imagem_url).trim() !== "") {
        let caminho = String(produto.imagem_url).trim();
        if (!caminho.startsWith("/static") && !caminho.startsWith("http")) {
          caminho = `/static/uploads/produtos/${caminho}`;
        }
        previewEditar.src = caminho;
        previewEditar.classList.remove("d-none");
        console.debug("🖼️ Imagem (editar):", caminho);
      } else {
        previewEditar.src = "";
        previewEditar.classList.add("d-none");
        console.debug("⚠️ Produto sem imagem para exibir (editar).");
      }
    }

    // 4) Fornecedores — preencher select do modal EDITAR e selecionar o atual
    await carregarFornecedoresEditar();

    const selectFornecedorEditar = document.getElementById("fornecedorEditar");
    if (selectFornecedorEditar) {
      const idFornecedor = produto.fornecedor_id != null ? String(produto.fornecedor_id).trim() : "";
      requestAnimationFrame(() => {
        const optionExiste = Array.from(selectFornecedorEditar.options).some(opt => opt.value === idFornecedor);
        if (optionExiste) {
          selectFornecedorEditar.value = idFornecedor;
          console.debug("🏷️ Fornecedor aplicado (editar):", idFornecedor);
        } else {
          console.warn(`⚠️ fornecedor_id=${idFornecedor} não está entre as opções do select (editar).`);
        }
      });
    }

    // 5) Sinalizar no botão "Atualizar" qual ID está sendo editado
    const btnAtualizar = document.querySelector("button[form='formProdutoEditar']");
    if (btnAtualizar) {
      btnAtualizar.dataset.editando = id;
    }

    // 6) Limpeza de backdrop/resíduos e abrir modal de EDIÇÃO
    document.querySelectorAll(".modal-backdrop").forEach((el) => el.remove());
    document.body.classList.remove("modal-open");
    document.body.style = "";

    setTimeout(() => modalEditarProduto.show(), 130);
  } catch (err) {
    console.error("❌ Erro ao editar produto:", err);
    Swal.fire({
      icon: "error",
      title: "Erro ao carregar produto",
      text: err.message || "Falha ao abrir modal de edição.",
    });
  }
}


// ============================
// ❌ Excluir produto
// ============================
async function excluirProduto(id) {
  const confirmar = await Swal.fire({
    icon: "warning",
    title: "Excluir produto?",
    text: "Essa ação não poderá ser desfeita.",
    showCancelButton: true,
    confirmButtonText: "Sim, excluir",
    cancelButtonText: "Cancelar",
  });

  if (!confirmar.isConfirmed) return;

  try {
    const resp = await fetch(`${API_URL}/${id}`, {
      method: "DELETE",
      headers: { Authorization: `Bearer ${token}` },
    });

    if (resp.ok) {
      Swal.fire({
        icon: "success",
        title: "Produto removido!",
        timer: 1500,
        showConfirmButton: false,
      });
      carregarProdutos();
    } else {
      const erro = await resp.json();
      throw new Error(erro.detail || "Erro ao excluir produto");
    }
  } catch (err) {
    console.error(err);
    Swal.fire({
      icon: "error",
      title: "Erro ao excluir produto",
      text: err.message,
    });
  }
}

// ============================================================
// # CÓDIGO NOVO — SUPORTE A LEITOR DE CÓDIGO DE BARRAS + FEEDBACK VISUAL
// ============================================================

// ============================
// 🔍 Busca em tempo real + suporte a leitor de código de barras
// ============================

// Detecta digitação normal OU leitura rápida (scanner)
let bufferCodigo = "";
let ultimoTempo = 0;

// 💡 Digitação normal → busca conforme o usuário escreve
campoBusca?.addEventListener("input", () => {
  const valor = campoBusca.value.trim();
  if (valor.length >= 2) {
    carregarProdutos(valor);
  } else if (valor.length === 0) {
    carregarProdutos();
  }
});

// ⚡ Captura eventos de teclado (para detectar leitores de código de barras)
campoBusca?.addEventListener("keypress", (e) => {
  const agora = Date.now();

  // Se o intervalo entre as teclas for muito curto, provavelmente é um scanner
  if (agora - ultimoTempo < 50) {
    bufferCodigo += e.key;
  } else {
    bufferCodigo = e.key;
  }

  ultimoTempo = agora;

  // Quando o leitor envia ENTER → busca direta pelo código
  if (e.key === "Enter" || e.keyCode === 13) {
    e.preventDefault();
    const codigoFinal = campoBusca.value.trim() || bufferCodigo.trim();

    if (codigoFinal) {
      // 🕐 Mostra alerta de carregamento enquanto busca o produto
      Swal.fire({
        title: "Buscando produto...",
        text: `Código: ${codigoFinal}`,
        allowOutsideClick: false,
        didOpen: () => Swal.showLoading(),
        showConfirmButton: false,
        background: "#fefefe",
      });

      // Aguarda 100ms para garantir que o alerta abriu antes da busca
      setTimeout(async () => {
        await buscarProdutoPorCodigo(codigoFinal); // função já existente
        Swal.close(); // fecha o alerta após a busca
      }, 100);

      campoBusca.value = ""; // limpa o campo após leitura
      bufferCodigo = "";
    }
  }
});

// ============================
// 📷 Leitor de código de barras direto na busca (via câmera)
// ============================

const btnScanBusca = document.getElementById("btnScanBusca");
const readerBusca = document.getElementById("readerBusca");
let html5QrBusca = null;

btnScanBusca?.addEventListener("click", () => {
  if (readerBusca.style.display === "block") {
    pararScannerBusca();
    return;
  }

  readerBusca.style.display = "block";
  html5QrBusca = new Html5Qrcode("readerBusca");

  Html5Qrcode.getCameras()
    .then((devices) => {
      if (!devices || devices.length === 0) {
        Swal.fire({
          icon: "warning",
          title: "Nenhuma câmera encontrada",
          text: "Verifique se o navegador tem permissão para usar a câmera.",
        });
        pararScannerBusca();
        return;
      }

      // 🔄 prioriza câmera traseira
      let cameraId = devices.find(cam =>
        cam.label.toLowerCase().includes("back") ||
        cam.label.toLowerCase().includes("traseira") ||
        cam.label.toLowerCase().includes("rear")
      )?.id || devices[0].id;

      html5QrBusca.start(
        cameraId,
        { fps: 10, qrbox: { width: 250, height: 150 } },
        (decodedText) => {
          Swal.fire({
            title: "Buscando produto...",
            text: `Código: ${decodedText}`,
            allowOutsideClick: false,
            didOpen: () => Swal.showLoading(),
            showConfirmButton: false,
          });

          setTimeout(async () => {
            await buscarProdutoPorCodigo(decodedText);
            Swal.close();
          }, 100);

          pararScannerBusca();
        },
        (err) => console.debug("Scanner ativo:", err)
      );
    })
    .catch((err) => {
      console.error("Erro ao acessar câmera:", err);
      pararScannerBusca();
    });
});

function pararScannerBusca() {
  if (html5QrBusca) {
    html5QrBusca.stop().then(() => {
      html5QrBusca.clear();
      readerBusca.style.display = "none";
    });
  } else {
    readerBusca.style.display = "none";
  }
}


// ============================
// 🎯 FILTROS DE PRODUTOS
// ============================
const formFiltros = document.getElementById("formFiltros");
const btnLimparFiltros = document.getElementById("limparFiltros");

// 🎯 Aplicar filtros
formFiltros?.addEventListener("submit", async (e) => {
  e.preventDefault();

  // Evita que o botão mantenha o foco e interfira no fechamento
  e.submitter?.blur();

  const dados = new FormData(formFiltros);
  const params = new URLSearchParams();

  for (const [chave, valor] of dados.entries()) {
    if (valor) params.append(chave, valor);
  }

  try {
    const resp = await fetch(`/api/produtos/filtros?${params.toString()}`, {
      headers: { Authorization: `Bearer ${token}` }
    });
    if (!resp.ok) throw new Error("Erro ao aplicar filtros");

    const data = await resp.json();
    const produtos = data.produtos || [];

    atualizarListagem(produtos);

    // ✅ Fecha painel após atualização da lista
    const canvasEl = document.getElementById("offcanvasFiltros");
    const canvas = bootstrap.Offcanvas.getInstance(canvasEl);
    canvas?.hide();

    // 🔧 Remove backdrop residual
    setTimeout(() => {
      document.querySelectorAll(".offcanvas-backdrop.show").forEach(el => el.remove());
      document.body.style.overflow = "auto";
    }, 350);
  } catch (err) {
    console.error("Erro ao aplicar filtros:", err);
    Swal.fire("Erro", "Não foi possível aplicar os filtros.", "error");
  }
});

// 🔄 Limpar filtros
btnLimparFiltros?.addEventListener("click", async (e) => {
  e.preventDefault();
  e.target.blur(); // evita conflito de foco

  formFiltros.reset();
  await carregarProdutos(); // recarrega lista completa

  // ✅ Fecha o painel lateral de filtros
  const canvasEl = document.getElementById("offcanvasFiltros");
  const canvas = bootstrap.Offcanvas.getInstance(canvasEl);
  canvas?.hide();

  // 🔧 Corrige bug visual do backdrop cinza
  setTimeout(() => {
    document.querySelectorAll(".offcanvas-backdrop.show").forEach(el => el.remove());
    document.body.style.overflow = "auto";
  }, 350);
});


// ============================
// 🔁 Atualiza a listagem (usado por filtros e busca)
// ============================
function atualizarListagem(produtos) {
  const tabela = document.getElementById("listaProdutosDesktop");
  const mobile = document.getElementById("listaProdutosMobile");

  if (!produtos.length) {
    tabela.innerHTML = `<tr><td colspan="7" class="text-center text-muted py-4">Nenhum produto encontrado</td></tr>`;
    if (mobile) mobile.innerHTML = `<div class="col-12 text-center text-muted py-3">Nenhum produto encontrado.</div>`;
    return;
  }

  // 💻 Tabela Desktop
  tabela.innerHTML = produtos.map(p => `
    <tr>
      <td><img src="${p.imagem_url || '/static/img/sem-foto.png'}" style="width:60px;height:60px;object-fit:cover;" class="rounded"></td>
      <td>${p.nome}</td>
      <td>${p.categoria || '-'}</td>
      <td>${p.fornecedor_nome || '-'}</td>
      <td>R$ ${p.preco_venda?.toFixed(2) || '0,00'}</td>
      <td>${p.estoque_atual ?? 0}</td>
      <td class="text-end">
        <button class="btn btn-sm btn-outline-primary me-1" onclick="editarProduto(${p.id})"><i class="bx bx-edit"></i></button>
        <button class="btn btn-sm btn-outline-danger" onclick="excluirProduto(${p.id})"><i class="bx bx-trash"></i></button>
      </td>
    </tr>
  `).join("");

  // 📱 Cards Mobile
  if (mobile) {
    mobile.innerHTML = produtos.map(p => `
      <div class="col-12">
        <div class="card shadow-sm border-0 rounded-4 h-100">
          <img src="${p.imagem_url || '/static/img/sem-foto.png'}" class="card-img-top rounded-top-4" style="height:180px; object-fit:cover;">
          <div class="card-body p-3">
            <h6 class="fw-bold mb-1">${p.nome}</h6>
            <p class="text-muted small mb-2">${p.categoria || ''}</p>
            <div class="d-flex justify-content-between align-items-center mb-2">
              <span class="fw-semibold text-success">R$ ${p.preco_venda?.toFixed(2) || '0,00'}</span>
              <span class="badge bg-light text-dark">${p.estoque_atual ?? 0} unid.</span>
            </div>
            <p class="text-muted small mb-0">${p.fornecedor_nome || '-'}</p>
          </div>
          <div class="card-footer bg-transparent border-0 d-flex justify-content-end gap-2 pb-3">
            <button class="btn btn-sm btn-outline-primary" onclick="editarProduto(${p.id})"><i class="bx bx-edit"></i></button>
            <button class="btn btn-sm btn-outline-danger" onclick="excluirProduto(${p.id})"><i class="bx bx-trash"></i></button>
          </div>
        </div>
      </div>
    `).join("");
  }
}


// ============================
// 📸 Captura de imagem (Câmera + Upload) — NOVO & EDITAR
// ============================

// Wrapper: direciona a IA para os campos corretos por contexto ("Novo" | "Editar")
async function gerarSugestaoIAContexto(file, contexto) {
  // Mantém sua função original, mas injeta destino adequado
  // Se preferir, depois unificamos gerarSugestaoIA para aceitar seletor/ids.
  try {
    // Ajusta campos de destino antes de chamar sua IA
    if (contexto === "Novo") {
      // foca nos campos do modal NOVO (não altera DOM se não existirem)
      document.getElementById("nomeNovo")?.focus();
    } else if (contexto === "Editar") {
      document.getElementById("nomeEditar")?.focus();
    }
  } catch {}
  // Chamada original
  try { await gerarSugestaoIA(file); } catch (e) { console.debug("IA opcional:", e); }
}

// Helper genérico para inicializar um conjunto de elementos de câmera/upload
function inicializarCapturaImagem(cfg) {
  const {
    inputFileId, previewImgId, btnAbrirId, btnEscolherId,
    containerId, videoId, btnCapturarId, btnFecharId,
    contextoIA // "Novo" | "Editar"
  } = cfg;

  const inputEl    = document.getElementById(inputFileId);
  const previewEl  = document.getElementById(previewImgId);
  const btnCam     = document.getElementById(btnAbrirId);
  const btnEscolhe = document.getElementById(btnEscolherId);
  const camWrap    = document.getElementById(containerId);
  const videoEl    = document.getElementById(videoId);
  const btnShot    = document.getElementById(btnCapturarId);
  const btnClose   = document.getElementById(btnFecharId);

  if (!inputEl || !previewEl) return; // modal pode não estar na página

  let localStream = null;

  function mostrarPreviewLocal(file) {
    const url = URL.createObjectURL(file);
    previewEl.src = url;
    previewEl.classList.remove("d-none");
    gerarSugestaoIAContexto(file, contextoIA);
  }

  // Upload manual (mobile x desktop)
  const isMobile = /Android|iPhone|iPad|iPod/i.test(navigator.userAgent);
  if (isMobile) {
    btnEscolhe?.addEventListener("click", () => {
      inputEl.removeAttribute("style");
      inputEl.click();
      setTimeout(() => {
        inputEl.style.opacity = "0";
        inputEl.style.width = "1px";
        inputEl.style.height = "1px";
        inputEl.style.position = "absolute";
        inputEl.style.zIndex = "-1";
      }, 500);
    });
  } else {
    btnEscolhe?.addEventListener("click", () => inputEl.click());
  }

  inputEl?.addEventListener("change", (e) => {
    const file = e.target.files?.[0];
    if (file) mostrarPreviewLocal(file);
  });

  btnCam?.addEventListener("click", async () => {
    try {
      localStream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: "environment" } });
      if (videoEl) videoEl.srcObject = localStream;
      camWrap?.classList.remove("d-none");
    } catch {
      alert("Não foi possível acessar a câmera. Verifique as permissões.");
    }
  });

  btnShot?.addEventListener("click", () => {
    if (!videoEl) return;
    const canvas = document.createElement("canvas");
    canvas.width = videoEl.videoWidth;
    canvas.height = videoEl.videoHeight;
    canvas.getContext("2d").drawImage(videoEl, 0, 0);
    canvas.toBlob((blob) => {
      const file = new File([blob], "foto_produto.jpg", { type: "image/jpeg" });
      mostrarPreviewLocal(file);
      fecharCameraLocal();
    }, "image/jpeg");
  });

  function fecharCameraLocal() {
    if (localStream) {
      localStream.getTracks().forEach((t) => t.stop());
      localStream = null;
    }
    camWrap?.classList.add("d-none");
  }
  btnClose?.addEventListener("click", fecharCameraLocal);
}

// Inicializa para o modal NOVO
inicializarCapturaImagem({
  inputFileId:   "foto_produto_novo",
  previewImgId:  "previewImagemNovo",
  btnAbrirId:    "btnAbrirCameraNovo",
  btnEscolherId: "btnEscolherArquivoNovo",
  containerId:   "cameraContainerNovo",
  videoId:       "videoPreviewNovo",
  btnCapturarId: "btnCapturarNovo",
  btnFecharId:   "btnFecharCameraNovo",
  contextoIA:    "Novo",
});

// Inicializa para o modal EDITAR
inicializarCapturaImagem({
  inputFileId:   "foto_produto_editar",
  previewImgId:  "previewImagemEditar",
  btnAbrirId:    "btnAbrirCameraEditar",
  btnEscolherId: "btnEscolherArquivoEditar",
  containerId:   "cameraContainerEditar",
  videoId:       "videoPreviewEditar",
  btnCapturarId: "btnCapturarEditar",
  btnFecharId:   "btnFecharCameraEditar",
  contextoIA:    "Editar",
});

// ============================================================
// 💳 CÁLCULO DINÂMICO DE PARCELAMENTO — NOVO & EDITAR PRODUTO
// ============================================================

// Função genérica para atualizar o texto de parcelamento
function atualizarParcelamento(preco, parcelas, labelId) {
  const lbl = document.getElementById(labelId);
  const precoNum = parseFloat(preco) || 0;
  const qtdParcelas = parseInt(parcelas) || 1;

  if (!lbl) return;

  if (qtdParcelas <= 1) {
    lbl.textContent = "💳 À vista";
  } else {
    const valorParcela = (precoNum / qtdParcelas).toFixed(2);
    lbl.textContent = `💳 ${qtdParcelas}x de R$ ${valorParcela.replace('.', ',')} sem juros`;
  }
}

// ---------------
// 🆕 Modal NOVO
// ---------------
const precoNovo = document.querySelector("#formProdutoNovo [name='preco_venda']");
const parcelasNovo = document.getElementById("parcelasNovo");
precoNovo?.addEventListener("input", () =>
  atualizarParcelamento(precoNovo.value, parcelasNovo?.value, "textoParcelamentoNovo")
);
parcelasNovo?.addEventListener("change", () =>
  atualizarParcelamento(precoNovo?.value, parcelasNovo.value, "textoParcelamentoNovo")
);

// ---------------
// ✏️ Modal EDITAR
// ---------------
const precoEditar = document.querySelector("#formProdutoEditar [name='preco_venda']");
const parcelasEditar = document.getElementById("parcelasEditar");
precoEditar?.addEventListener("input", () =>
  atualizarParcelamento(precoEditar.value, parcelasEditar?.value, "textoParcelamentoEditar")
);
parcelasEditar?.addEventListener("change", () =>
  atualizarParcelamento(precoEditar?.value, parcelasEditar.value, "textoParcelamentoEditar")
);

// ============================
// 📷 Leitura de Código de Barras (EAN / QR) — NOVO & EDITAR
// ============================

// Helper para iniciar/alternar um scanner em um container específico
function inicializarScannerCodigo(cfg) {
  const {
    btnScanId, readerId, inputCodigoId
  } = cfg;

  const btnScanEl   = document.getElementById(btnScanId);
  const readerEl    = document.getElementById(readerId);
  const inputCodigo = document.getElementById(inputCodigoId);

  if (!btnScanEl || !readerEl || !inputCodigo) return;

  let scanner = null;

  function pararScannerLocal() {
    if (scanner) {
      scanner.stop()
        .then(() => {
          scanner.clear();
          readerEl.style.display = "none";
        })
        .catch(() => {
          readerEl.style.display = "none";
        });
    } else {
      readerEl.style.display = "none";
    }
  }

  btnScanEl.addEventListener("click", () => {
    if (readerEl.style.display === "block") {
      pararScannerLocal();
      return;
    }
    readerEl.style.display = "block";
    scanner = new Html5Qrcode(readerId);

    Html5Qrcode.getCameras()
      .then((devices) => {
        if (!devices || devices.length === 0) {
          Swal.fire({
            icon: "warning",
            title: "Nenhuma câmera encontrada",
            text: "Verifique se o navegador tem permissão para usar a câmera.",
          });
          pararScannerLocal();
          return;
        }

        // Prioriza câmera traseira
        let cameraId = null;
        for (let cam of devices) {
          const label = (cam.label || "").toLowerCase();
          if (label.includes("back") || label.includes("traseira") || label.includes("rear")) {
            cameraId = cam.id;
            break;
          }
        }
        if (!cameraId) cameraId = devices[0].id;

        scanner
          .start(
            cameraId,
            { fps: 10, qrbox: { width: 250, height: 150 } },
            (decodedText) => {
              inputCodigo.value = decodedText;
              pararScannerLocal();
              buscarProdutoPorCodigo(decodedText);
            },
            (err) => console.debug("Scanner ativo:", err)
          )
          .catch((err) => {
            console.error("Erro ao iniciar scanner:", err);
            pararScannerLocal();
          });
      })
      .catch((err) => {
        console.error("Erro ao acessar câmera:", err);
        pararScannerLocal();
      });
  });

  // Retorna função de parada (se você quiser parar ao fechar modal, por ex.)
  return pararScannerLocal;
}

// Scanner do modal NOVO
const pararScannerNovo = inicializarScannerCodigo({
  btnScanId:     "btnScanNovo",
  readerId:      "readerNovo",
  inputCodigoId: "codigo_barras_novo",
});

// Scanner do modal EDITAR
const pararScannerEditar = inicializarScannerCodigo({
  btnScanId:     "btnScanEditar",
  readerId:      "readerEditar",
  inputCodigoId: "codigo_barras_editar",
});


// ============================
// 🛑 Encerramento automático de câmera e scanner ao fechar modais
// ============================

// Helper: encerra um vídeo (câmera) e oculta o container
function __fecharCameraDe(videoId, containerId) {
  const videoEl = document.getElementById(videoId);
  const wrapEl  = document.getElementById(containerId);

  // Para stream de câmera se estiver ativo
  try {
    const stream = videoEl?.srcObject;
    if (stream && typeof stream.getTracks === "function") {
      stream.getTracks().forEach(t => t.stop());
      videoEl.srcObject = null;
    }
  } catch (e) { /* noop */ }

  // Esconde o container da câmera
  if (wrapEl) wrapEl.classList.add("d-none");
}

// 🔹 Modal NOVO — ao fechar, encerrar câmera e scanner
document.getElementById("modalNovoProduto")?.addEventListener("hidden.bs.modal", () => {
  // Fecha câmera (se aberta)
  __fecharCameraDe("videoPreviewNovo", "cameraContainerNovo");

  // Fecha scanner (se aberto)
  try { pararScannerNovo?.(); } catch (e) { /* noop */ }

  // (Opcional) limpar o preview de imagem
  const prev = document.getElementById("previewImagemNovo");
  if (prev) { prev.src = ""; prev.classList.add("d-none"); }

  // (Opcional) limpar o campo de arquivo
  const file = document.getElementById("foto_produto_novo");
  if (file) file.value = "";
});

// 🔹 Modal EDITAR — ao fechar, encerrar câmera e scanner
document.getElementById("modalEditarProduto")?.addEventListener("hidden.bs.modal", () => {
  // Fecha câmera (se aberta)
  __fecharCameraDe("videoPreviewEditar", "cameraContainerEditar");

  // Fecha scanner (se aberto)
  try { pararScannerEditar?.(); } catch (e) { /* noop */ }

  // (Opcional) não limpamos preview do EDITAR para manter a imagem existente do produto.
  // Se desejar limpar, descomente:
  // const prev = document.getElementById("previewImagemEditar");
  // if (prev) { prev.src = ""; prev.classList.add("d-none"); }

  const file = document.getElementById("foto_produto_editar");
  if (file) file.value = "";
});

// ============================================================
// 🆕 ABERTURA SEGURA DO MODAL "NOVO PRODUTO"
// ============================================================

// Helper: abre o modal de "Novo Produto" com limpeza completa de backdrop
function abrirModalNovoProdutoSegura() {
  try {
    // 🧹 Fecha todos os modais abertos
    document.querySelectorAll(".modal.show").forEach((m) => {
      bootstrap.Modal.getInstance(m)?.hide();
    });

    // 🧽 Remove backdrops antigos
    document.querySelectorAll(".modal-backdrop").forEach((b) => b.remove());
    document.body.classList.remove("modal-open");
    document.body.style = "";

    // 🕐 Pequeno delay para o Bootstrap liberar o DOM
    setTimeout(() => {
      const modalEl = document.getElementById("modalNovoProduto");
      if (modalEl) {
        const instancia = bootstrap.Modal.getOrCreateInstance(modalEl);
        instancia.show();
      } else {
        console.warn("⚠️ Modal 'modalNovoProduto' não encontrado no DOM.");
      }
    }, 120);
  } catch (err) {
    console.error("Erro ao abrir modal novo produto:", err);
  }
}


// ============================
// 🔎 Buscar produto por código de barras (EAN / QR)
// ============================
async function buscarProdutoPorCodigo(codigo) {
  try {
    const resp = await fetch(`/api/produtos/por-codigo/${encodeURIComponent(codigo)}`, {
      headers: { Authorization: `Bearer ${token}` },
    });

    if (resp.ok) {
      const produto = await resp.json();
      Swal.fire({
        icon: "info",
        title: "Produto já cadastrado 🏷️",
        html: `
          <p class="mb-0">
            <b>${produto.nome}</b><br>
            Categoria: ${produto.categoria || "—"}<br>
            Preço: R$ ${(produto.preco_venda || 0).toFixed(2)}
          </p>`,
        confirmButtonText: "OK",
        confirmButtonColor: "#6f42c1",
      });
    } else if (resp.status === 404) {
      Swal.fire({
        icon: "question",
        title: "Novo produto detectado",
        text: "Esse código ainda não está cadastrado. Deseja criar agora?",
        showCancelButton: true,
        confirmButtonText: "Cadastrar",
        cancelButtonText: "Cancelar",
      }).then((result) => {
        if (result.isConfirmed) {
          // 🆕 Abre o modal NOVO
          abrirModalNovoProdutoSegura();

          // 🧾 Preenche o campo de código de barras no modal NOVO
          const inputCodigoNovo = document.getElementById("codigo_barras_novo");
          if (inputCodigoNovo) inputCodigoNovo.value = codigo;

          // (Opcional) garantir lista de fornecedores
          // carregarFornecedoresNovo();
        }
      });
    } else {
      const erro = await resp.json();
      throw new Error(erro.detail || "Falha ao buscar produto.");
    }
  } catch (err) {
    console.error(err);
    Swal.fire({
      icon: "error",
      title: "Erro ao buscar produto",
      text: err.message,
    });
  }
}

// ============================
// 🤖 Geração automática com IA
// ============================

async function gerarSugestaoIA(file, contexto = "novo") {
  // Define campos conforme o modal ativo
  const prefixo = contexto === "editar" ? "Editar" : "Novo";
  const inputNome = document.getElementById(`nome${prefixo}`);
  const inputDesc = document.getElementById(`descricao${prefixo}`);
  const btnSalvar = document.querySelector(`button[form='formProduto${prefixo}']`);

  if (!inputNome || !inputDesc) {
    console.warn("⚠️ Campos não encontrados para o contexto:", contexto);
    return;
  }

  // Estado visual durante o processamento
  inputNome.value = "Gerando sugestão com IA...";
  inputDesc.value = "";
  if (btnSalvar) {
    btnSalvar.disabled = true;
    btnSalvar.innerHTML = `<span class="spinner-border spinner-border-sm me-2"></span> Gerando...`;
  }

  try {
    const fd = new FormData();
    fd.append("file", file);

    const resp = await fetch("/ia/analisar-produto", { method: "POST", body: fd });
    const data = await resp.json();

    inputNome.value = data?.nome_sugerido || "Peça de Semijoia";
    inputDesc.value = data?.descricao_curta || "Sem descrição.";
  } catch (err) {
    console.error("Erro IA:", err);
    inputNome.value = "Falha ao gerar com IA 😕";
  } finally {
    if (btnSalvar) {
      btnSalvar.disabled = false;
      btnSalvar.innerHTML = `<i class="bx bx-save"></i> Salvar`;
    }
  }
}


// ============================
// 🚀 Inicialização
// ============================
document.addEventListener("DOMContentLoaded", () => {
  // 🔹 Carrega lista de produtos ao iniciar
  carregarProdutos();
});

document.addEventListener("DOMContentLoaded", async () => {
  await carregarProdutos();
});


// ==========================================================
// 🖼️ GALERIA DE IMAGENS DO PRODUTO
// ==========================================================
let modalGaleria = null;
let produtoSelecionado = null;

// ============================================================
// 🖼️ RENDERIZAÇÃO E UPLOAD DE IMAGENS DA GALERIA
// ============================================================

// 🔹 Renderiza as miniaturas da galeria dentro do modal
function preencherGaleria(listaImagens = []) {
  const container = document.getElementById("galeriaConteudo");
  if (!container) return;

  container.innerHTML = "";

  if (!listaImagens.length) {
    container.innerHTML =
      `<p class="text-muted text-center w-100 my-3">Nenhuma imagem encontrada para este produto.</p>`;
    return;
  }

  listaImagens.forEach((img) => {
    const card = document.createElement("div");
    card.className = "position-relative";
    card.style.width = "120px";
    card.innerHTML = `
      <img src="${img.url_imagem}" alt="imagem" class="rounded shadow-sm"
           style="width:120px;height:120px;object-fit:cover;">
      <button class="btn btn-sm btn-danger position-absolute top-0 end-0 m-1 btn-excluir-imagem"
              data-imagem-id="${img.id}" title="Excluir imagem">
        <i class="bx bx-trash"></i>
      </button>`;
    container.appendChild(card);
  });
}

// ============================================================
// 📤 Envia novas imagens (tiradas ou escolhidas da galeria)
// ============================================================
async function enviarNovasImagens() {
  const input = document.getElementById("inputNovaImagem");
  if (!input || input.files.length === 0) {
    Swal.fire("Atenção", "Selecione ou tire uma foto primeiro.", "warning");
    return;
  }

  if (!produtoSelecionado) {
    Swal.fire("Erro", "Produto não identificado para upload.", "error");
    return;
  }

  const destinoId = document.getElementById("galeriaDestinoId")?.value || null;
  const btn = document.getElementById("btnEnviarImagem");

  btn.disabled = true;
  btn.innerHTML = `<i class="bx bx-loader bx-spin"></i> Enviando...`;

  try {
    const imagensPayload = [];

    for (const file of input.files) {
      const base64 = await toBase64(file); // converte File → base64
      imagensPayload.push({
        url_imagem: base64,
        ordem: 0,
        destino_id: destinoId ? Number(destinoId) : null,
      });
    }

    // ============================================================
    // 📤 Upload físico de imagens (FormData multipart)
    // ============================================================
    const formData = new FormData();

    for (const file of input.files) {
      formData.append("arquivos", file); // ✅ nome correto do campo no backend
    }

    if (destinoId) {
      formData.append("destino_id", destinoId);
    }

    const res = await fetch(`/api/produtos/${produtoSelecionado}/imagens`, {
      method: "POST",
      headers: { Authorization: `Bearer ${token}` }, // ✅ cabeçalho JWT
      body: formData,
    });

    if (!res.ok) {
      const txt = await res.text();
      throw new Error(`Erro ${res.status}: ${txt}`);
    }

    Swal.fire({
      icon: "success",
      title: "Imagens enviadas com sucesso! 💾",
      timer: 1500,
      showConfirmButton: false,
    });

    // 🔄 recarrega galeria após upload
    await abrirGaleria(produtoSelecionado, destinoId);
    input.value = "";
  } catch (err) {
    console.error("Erro ao enviar imagens:", err);
    Swal.fire("Erro", "Não foi possível enviar as imagens.", "error");
  } finally {
    btn.disabled = false;
    btn.innerHTML = `<i class="bx bx-upload"></i> Enviar`;
  }
}


// 🔧 Utilitário para converter arquivos em Base64
function toBase64(file) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(reader.result);
    reader.onerror = reject;
    reader.readAsDataURL(file);
  });
}

// 🎯 Listener do botão "Enviar"
document.addEventListener("click", (ev) => {
  if (ev.target.id === "btnEnviarImagem") {
    enviarNovasImagens();
  }
});

// ============================================================
// 🔄 ABERTURA E CARREGAMENTO DE GALERIA
// ============================================================

// Inicializa modal Bootstrap quando necessário
function getModalGaleria() {
  if (!modalGaleria) {
    const el = document.getElementById("modalGaleria");
    if (el) modalGaleria = new bootstrap.Modal(el);
  }
  return modalGaleria;
}

// Abre o modal e carrega imagens (API real)
async function abrirGaleria(idProduto, destinoId = null) {
  produtoSelecionado = idProduto;
  destinoSelecionado = destinoId;

  // Prepara hidden de destino (se existir no HTML)
  const hiddenDestino = document.getElementById("galeriaDestinoId");
  if (hiddenDestino) hiddenDestino.value = destinoSelecionado ?? "";

  const modal = getModalGaleria();
  if (!modal) return alert("⚠️ Modal de galeria não encontrado.");
  modal.show();

  const conteudo = document.getElementById("galeriaConteudo");
  conteudo.innerHTML = "<p class='text-center text-muted w-100 my-4'>🔄 Carregando imagens...</p>";

  try {
    // ✅ Corrigido: inclui token JWT no cabeçalho
    const res = await fetch(`/api/produtos/${idProduto}/imagens`, {
      headers: { Authorization: `Bearer ${token}` },
    });

    if (!res.ok) {
      if (res.status === 401) {
        Swal.fire({
          icon: "error",
          title: "Sessão expirada",
          text: "Faça login novamente para acessar as imagens.",
          confirmButtonColor: "#6f42c1",
        }).then(() => (window.location.href = "/login"));
        return;
      }
      throw new Error(`Erro HTTP ${res.status}`);
    }

    const imagens = await res.json();
    preencherGaleria(imagens);
  } catch (err) {
    console.error("❌ Erro ao carregar galeria:", err);
    conteudo.innerHTML = "<p class='text-center text-danger'>❌ Erro ao carregar imagens.</p>";
  }
}

// ============================================================
// 🗑️ EXCLUSÃO DE IMAGENS DA GALERIA
// ============================================================
document.addEventListener("click", async (ev) => {
  const btn = ev.target.closest(".btn-excluir-imagem");
  if (!btn) return;

  const imagemId = btn.getAttribute("data-imagem-id");
  if (!imagemId) return;

  if (!confirm("Tem certeza que deseja excluir esta imagem?")) return;

  try {
    btn.disabled = true;
    btn.innerHTML = '<i class="bx bx-loader bx-spin"></i>';

    const res = await fetch(`/api/produtos/imagens/${imagemId}`, {
      method: "DELETE",
      credentials: "include",
    });

    if (!res.ok) {
      throw new Error(`Falha ao excluir (HTTP ${res.status})`);
    }

    // Recarrega a galeria atual
    if (produtoSelecionado) {
      await abrirGaleria(produtoSelecionado, destinoSelecionado);
    }
  } catch (err) {
    console.error(err);
    alert("❌ Não foi possível excluir a imagem.");
  } finally {
    btn.disabled = false;
    btn.innerHTML = '<i class="bx bx-trash"></i>';
  }
});

// Fecha o modal manualmente (caso precise)
function fecharGaleria() {
  const modal = getModalGaleria();
  modal?.hide();
}

// ============================
// 🧭 Listener — carregar fornecedores ao abrir o modal de NOVO produto
// ============================
document.getElementById("modalNovoProduto")?.addEventListener("show.bs.modal", () => {
  console.debug("🆕 Modal 'Novo Produto' aberto — carregando fornecedores...");
  carregarFornecedoresNovo();
});

// 🔹 O modal de EDIÇÃO não precisa deste listener,
//    pois já chama carregarFornecedoresEditar() dentro da função editarProduto(id)

// ============================================================
// 🧭 Listeners para abrir o modal "Novo Produto" (desktop e mobile)
// ============================================================
document.getElementById("btnAbrirModalNovoProduto")?.addEventListener("click", () => {
  console.debug("🆕 Abrindo modal 'Novo Produto' (desktop)");
  abrirModalNovoProdutoSegura();
});

document.getElementById("btnAbrirModalNovoProdutoMobile")?.addEventListener("click", () => {
  console.debug("📱 Abrindo modal 'Novo Produto' (mobile)");
  abrirModalNovoProdutoSegura();
});
