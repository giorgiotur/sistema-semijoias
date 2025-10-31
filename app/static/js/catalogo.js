// ==========================================================
// 💎 Catálogo Público - Rafaela Giorgio Acessórios
// ==========================================================

let perfilUsuario = null; // será preenchido pelo backend (tipo_usuario) ou localStorage

// ==========================================================
// 📋 Função utilitária: copiar com fallback (HTTPS/HTTP)
// ==========================================================
async function copyToClipboard(text) {
  if (!text || text === "--") throw new Error("Nada para copiar");

  if (navigator.clipboard && window.isSecureContext) {
    await navigator.clipboard.writeText(text);
    return;
  }

  return new Promise((resolve, reject) => {
    try {
      const ta = document.createElement("textarea");
      ta.value = text;
      ta.style.position = "fixed";
      ta.style.left = "-9999px";
      ta.style.top = "-9999px";
      document.body.appendChild(ta);
      ta.focus();
      ta.select();
      const ok = document.execCommand("copy");
      document.body.removeChild(ta);
      ok ? resolve() : reject(new Error("Falha ao copiar"));
    } catch (e) {
      reject(e);
    }
  });
}

// 🔔 feedback visual no botão copiar
function flashCopied(btn, ok = true) {
  const old = btn.textContent;
  btn.textContent = ok ? "✅" : "⚠️";
  btn.style.opacity = "0.9";
  setTimeout(() => {
    btn.textContent = old || "📋";
    btn.style.opacity = "1";
  }, 1200);
}

// ==========================================================
// 🔹 Referências de DOM
// ==========================================================
const lista = document.getElementById("listaProdutos");
const modal = new bootstrap.Modal(document.getElementById("modalDetalhes"));
const modalTitulo = document.getElementById("modalTitulo");
const modalCorpo = document.getElementById("modalCorpo");
const campoBusca = document.getElementById("campoBusca");

// ==========================================================
// 🔹 Carrega produtos do catálogo via API
//    Aceita string (busca) ou objeto { categoria, busca }
// ==========================================================
async function carregarProdutos(filtro = "") {
  // Monta query
  const params = new URLSearchParams();
  if (typeof filtro === "string" && filtro.trim()) {
    params.append("busca", filtro.trim());
  } else if (filtro && typeof filtro === "object") {
    const { categoria, busca } = filtro;
    if (categoria && categoria !== "todos") params.append("categoria", categoria);
    if (busca) params.append("busca", busca);
  }

  lista.innerHTML = "<p class='text-center mt-5'>Carregando produtos...</p>";

  try {
    const url = params.toString() ? `/api/catalogo?${params.toString()}` : "/api/catalogo";
    const res = await fetch(url); // 🔓 sem token / sem credentials
    if (!res.ok) throw new Error("Erro ao buscar produtos");

    const data = await res.json();

    // ✅ Backend retorna { tipo_usuario, produtos }
    const tipoApi = (data.tipo_usuario || "").toString().toLowerCase();
    const tipoLS = (localStorage.getItem("tipo_usuario") || "").toLowerCase();

    // Prioriza o tipo da API; se vier vazio, mantém o que já existir no LS.
    perfilUsuario = tipoApi || tipoLS || "visitante";
    localStorage.setItem("tipo_usuario", perfilUsuario);

    const produtos = data.produtos || [];
    if (produtos.length === 0) {
      lista.innerHTML =
        "<p class='text-center mt-5 text-muted'>Nenhum produto encontrado.</p>";
      return;
    }

    // Renderização dos cards
    lista.innerHTML = produtos
      .map((p) => {
        // 🖼️ imagens (carrossel)
        const imagensHTML =
          p.imagens && p.imagens.length > 0
            ? p.imagens
                .map(
                  (img) =>
                    `<div class='swiper-slide'><img src='${img}' alt='${p.nome}'></div>`
                )
                .join("")
            : `<div class='swiper-slide'><img src='${
                p.imagem_url || "/static/img/no-image.png"
              }' alt='${p.nome}'></div>`;

        // 🧩 Botão de compra conforme perfil
        let botaoComprar = "";
        if (["master", "admin", "vendedor"].includes(perfilUsuario)) {
          // Botão interno violeta
          botaoComprar = `
            <button class="btn w-100 mt-2" 
                    style="background:#6f42c1;color:#fff;font-weight:600;border:none;"
                    onclick="comprarInterno(${p.id}, '${p.nome}', ${p.preco_venda})">
              🛒 Comprar agora
            </button>`;
        } else {
          // Botão WhatsApp (visitante/cliente)
          botaoComprar = `
            <button class="btn w-100 mt-2" 
                    style="background:#25d366;color:#fff;font-weight:600;border:none;"
                    onclick="comprarWhatsApp('${p.nome}', ${p.preco_venda}, '${p.codigo_interno || ''}', '${p.codigo_barras || ''}')">
              💬 Comprar pelo WhatsApp
            </button>`;
        }

        return `
        <div class="card produto-card" data-categoria="${p.categoria || ''}">
          <div class="swiper produto-swiper">
            <div class="swiper-wrapper">${imagensHTML}</div>
            <div class="swiper-pagination"></div>
          </div>
          <div class="descricao">
            <h3>${p.nome}</h3>
            ${p.descricao ? `<p>${p.descricao}</p>` : ""}
            <div class="preco">R$ ${Number(p.preco_venda || 0).toFixed(2).replace(".", ",")}</div>
            <div class="parcelamento text-muted small">
              ${
                p.texto_parcelamento
                  ? p.texto_parcelamento
                  : (p.parcelas_sem_juros > 1
                      ? `${p.parcelas_sem_juros}x de R$ ${(p.valor_parcela || (p.preco_venda / p.parcelas_sem_juros)).toFixed(2).replace('.', ',')} sem juros`
                      : "💳 À vista")
              }
            </div>

            <div class="codigos">
              Cód. Interno: #${p.codigo_interno || "--"} 
              <button class="btn-copy" data-codigo="${
                p.codigo_interno || ""
              }" title="Copiar código interno">📋</button><br>
              EAN-13: ${p.codigo_barras || "--"} 
              <button class="btn-copy" data-codigo="${
                p.codigo_barras || ""
              }" title="Copiar EAN">📋</button>
            </div>
            <div class="estoque">Em estoque: ${p.estoque_atual || 0} unidades</div>
            <div class="botoes">
              ${botaoComprar}
              <button class="btn w-100 mt-2" 
                      style="background:#c49b63;color:#fff;font-weight:600;border:none;"
                      onclick="verDetalhes(${p.id})">
                🔍 Ver detalhes
              </button>
            </div>
          </div>
        </div>`;
      })
      .join("");

    // Inicializa carrosséis (cada card)
    document.querySelectorAll(".produto-swiper").forEach((el) => {
      new Swiper(el, {
        loop: true,
        pagination: { el: el.querySelector(".swiper-pagination"), clickable: true },
        autoplay: { delay: 3000 },
      });
    });
  } catch (err) {
    console.error(err);
    lista.innerHTML =
      "<p class='text-center text-danger mt-5'>Erro ao carregar catálogo.</p>";
  }
}

// 🧠 Garante que o token do usuário está salvo localmente
if (!localStorage.getItem("access_token")) {
  const token = sessionStorage.getItem("access_token") || "";
  if (token) localStorage.setItem("access_token", token);
}

// ==========================================================
// 🛒 Funções de compra (versão totalmente dinâmica)
// ==========================================================
function comprarInterno(id, nome, preco) {
  try {
    // 🔍 Busca o card do produto e tenta capturar a imagem principal
    const card = document.querySelector(`.produto-card button[onclick*="comprarInterno(${id},"]`)?.closest(".produto-card");
    const imgEl = card?.querySelector(".swiper-slide img");

    // ✅ Caminho dinâmico da imagem padrão
    const imagem = imgEl?.src || `${window.location.origin}/static/img/no-image.png`;

    // 🔧 Monta parâmetros da venda
    const params = new URLSearchParams({
      id: id,
      nome: nome,
      preco: preco,
      imagem: imagem
    });

    // 🧭 URL de destino dinâmica (sem fixar IP)
    const urlDestino = `${window.location.origin}/vendas?${params.toString()}`;

    console.log("[vendas.js] Redirecionando para:", urlDestino);

    // 🚀 Redireciona para a tela de vendas
    window.location.href = urlDestino;

  } catch (err) {
    console.error("❌ Erro ao executar comprarInterno:", err);
    SwalSafe.fire("Erro", "Não foi possível abrir a tela de vendas.", "error");
  }
}


function comprarWhatsApp(nome, preco, codigoInterno = "", codigoBarras = "") {
  const msg = encodeURIComponent(
    `Olá! Tenho interesse em comprar o produto: ${nome}\n` +
    `Preço: R$ ${Number(preco || 0).toFixed(2).replace(".", ",")}\n` +
    (codigoInterno ? `Código Interno: ${codigoInterno}\n` : "") +
    (codigoBarras ? `Código de Barras (EAN-13): ${codigoBarras}\n` : "") +
    `\nPode me confirmar a disponibilidade?`
  );
  const telefone = "5567999999999"; // número oficial da loja
  window.open(`https://wa.me/${telefone}?text=${msg}`, "_blank");
}

// ==========================================================
// 🔹 Copiar código (delegação de eventos)
// ==========================================================
lista.addEventListener("click", async (e) => {
  const btn = e.target.closest(".btn-copy");
  if (!btn) return;
  const codigo = btn.dataset.codigo || "";
  try {
    await copyToClipboard(codigo);
    flashCopied(btn, true);
  } catch (err) {
    flashCopied(btn, false);
    alert("Não foi possível copiar automaticamente.\nCopie manualmente: " + codigo);
  }
});

// ==========================================================
// 🔹 Modal de Detalhes — versão final com miniaturas dinâmicas
// ==========================================================
async function verDetalhes(id) {
  modalTitulo.textContent = "Carregando...";
  modalCorpo.innerHTML = "<p class='text-center my-4'>Buscando informações...</p>";
  modal.show();

  try {
    const res = await fetch(`/api/catalogo/${id}`); // 🔓 sem token
    if (!res.ok) throw new Error("Erro ao buscar detalhes");
    const p = await res.json();

    // 🖼️ Carrega imagens do produto (via API pública)
    let imagens = [];

    try {
      const resImgs = await fetch(`/api/catalogo/${id}/imagens`);
      if (resImgs.ok) {
        imagens = await resImgs.json();
        imagens = imagens.map((i) => i.url_imagem);
      } else {
        console.warn("⚠️ Falha ao carregar galeria pública:", resImgs.status);
      }
    } catch (e) {
      console.warn("⚠️ Erro ao buscar galeria pública:", e);
    }

    // Garante pelo menos 1 imagem principal
    if (!imagens || imagens.length === 0) {
      imagens = [p.imagem_url || "/static/img/no-image.png"];
    }

    // HTML da galeria principal
    const galleryTopHTML = imagens
      .map(
        (url) => `
        <div class="swiper-slide">
          <img src="${url}" alt="${p.nome}">
        </div>`
      )
      .join("");

    // HTML das miniaturas (só se houver mais de 1 imagem)
    const galleryThumbsHTML =
      imagens.length > 1
        ? imagens
            .map(
              (url) => `
              <div class="swiper-slide">
                <img src="${url}" alt="${p.nome}">
              </div>`
            )
            .join("")
        : "";

    // 🛒 Botão conforme tipo de usuário
    const perfilLower = (perfilUsuario || "").toString().toLowerCase();
    let botaoAcao = "";
    if (["master", "admin", "vendedor"].includes(perfilLower)) {
      botaoAcao = `
        <button class="btn btn-primary mt-3"
                style="background:#6f42c1;border:none;"
                onclick="comprarInterno(${p.id}, '${p.nome}', ${p.preco_venda})">
          🛒 Comprar agora
        </button>`;
    } else {
      botaoAcao = `
        <button class="btn btn-success mt-3"
                style="background:#25d366;border:none;"
                onclick="comprarWhatsApp('${p.nome}', ${p.preco_venda}, '${p.codigo_interno || ''}', '${p.codigo_barras || ''}')">
          💬 Comprar pelo WhatsApp
        </button>`;
    }

    // 🧱 Monta o conteúdo do modal
    modalTitulo.textContent = p.nome;
    modalCorpo.innerHTML = `
      <div class="gallery-container">
        <div class="swiper gallery-top mb-2">
          <div class="swiper-wrapper">${galleryTopHTML}</div>
        </div>
        ${
          imagens.length > 1
            ? `<div class="swiper gallery-thumbs mb-3"><div class="swiper-wrapper">${galleryThumbsHTML}</div></div>`
            : ""
        }

      <div class="text-center">
        <p>${p.descricao || ""}</p>
        <div style="color:#c49b63;font-weight:700;font-size:20px;">
          R$ ${Number(p.preco_venda || 0).toFixed(2).replace(".", ",")}
        </div>
        <div style="font-size:13px;color:#444;">
          ${
            p.texto_parcelamento
              ? p.texto_parcelamento
              : p.parcelas_sem_juros > 1
              ? `${p.parcelas_sem_juros}x de R$ ${(p.valor_parcela || (p.preco_venda / p.parcelas_sem_juros))
                  .toFixed(2)
                  .replace(".", ",")} sem juros`
              : "💳 À vista"
          }
        </div>

        <p>
          Cód. Interno #${p.codigo_interno || "--"} 
          <button class="btn-copy" data-codigo="${p.codigo_interno || ""}" title="Copiar código interno">📋</button>
          &nbsp;|&nbsp;
          EAN ${p.codigo_barras || "--"}
          <button class="btn-copy" data-codigo="${p.codigo_barras || ""}" title="Copiar EAN">📋</button>
        </p>
        <div style="color:green;">Em estoque: ${p.estoque_atual || 0} unidades</div>
        ${botaoAcao}
      </div>`;

    // 🎠 Swiper – inicialização condicional
    const enableLoop = imagens.length > 2;

    const thumbs = imagens.length > 1
      ? new Swiper(".gallery-thumbs", {
          spaceBetween: 8,
          slidesPerView: Math.min(imagens.length, 5),
          freeMode: true,
          watchSlidesProgress: true,
        })
      : null;

    new Swiper(".gallery-top", {
      loop: enableLoop,
      spaceBetween: 10,
      navigation: false,
      thumbs: thumbs ? { swiper: thumbs } : {},
    });

  } catch (err) {
    console.error("❌ Erro ao carregar detalhes:", err);
    modalCorpo.innerHTML =
      "<p class='text-center text-danger'>Erro ao carregar detalhes.</p>";
  }
}



// ==========================================================
// 📷 Leitor de código de barras
// ==========================================================
const modalScanner = new bootstrap.Modal(document.getElementById("scannerModal"));
const erroEl = document.getElementById("scannerErro");
let html5QrCode = null;

document.getElementById("scannerModal").addEventListener("hidden.bs.modal", async () => {
  try {
    if (html5QrCode) {
      await html5QrCode.stop();
      await html5QrCode.clear();
    }
  } catch {
    console.warn("Câmera já parada");
  }
  document.getElementById("reader").innerHTML = "";
});

// ==========================================================
// 🔍 Menu multifuncional de busca (Buscar / Ler Código / Filtros)
// ==========================================================
const btnMenuBusca = document.getElementById("btnMenuBusca");
const menuBusca = document.getElementById("menuBuscaOpcoes");
const acaoBuscar = document.getElementById("acaoBuscar");
const acaoScanner = document.getElementById("acaoScanner");
const acaoFiltros = document.getElementById("acaoFiltros");

btnMenuBusca.addEventListener("click", () => {
  menuBusca.style.display = menuBusca.style.display === "block" ? "none" : "block";
});

document.addEventListener("click", (e) => {
  if (!btnMenuBusca.contains(e.target) && !menuBusca.contains(e.target)) {
    menuBusca.style.display = "none";
  }
});

acaoBuscar.addEventListener("click", () => {
  menuBusca.style.display = "none";
  const termo = campoBusca.value.trim();
  carregarProdutos({ busca: termo || "" });
});

acaoScanner.addEventListener("click", () => {
  menuBusca.style.display = "none";
  modalScanner.show();
  erroEl.style.display = "none";
  setTimeout(() => {
    if (!html5QrCode) html5QrCode = new Html5Qrcode("reader");
    const config = { fps: 10, qrbox: { width: 250, height: 100 } };
    html5QrCode
      .start(
        { facingMode: "environment" },
        config,
        (decodedText) => {
          campoBusca.value = decodedText;
          html5QrCode.stop().then(() => {
            modalScanner.hide();
            carregarProdutos({ busca: decodedText });
          });
        },
        () => {}
      )
      .catch((err) => {
        console.error("Erro câmera:", err);
        erroEl.style.display = "block";
      });
  }, 400);
});

acaoFiltros?.addEventListener("click", () => {
  menuBusca.style.display = "none";
  const offcanvas = new bootstrap.Offcanvas(document.getElementById("offcanvasFiltros"));
  offcanvas.show();
});

// ==========================================================
// 🎯 Filtros rápidos: Desktop (botões) + Mobile (select)
// ==========================================================
document.querySelectorAll(".btn-filtro").forEach(btn => {
  btn.addEventListener("click", () => {
    document.querySelectorAll(".btn-filtro").forEach(b => b.classList.remove("ativo"));
    btn.classList.add("ativo");
    carregarProdutos({ categoria: btn.dataset.categoria || "todos" });
  });
});

const selectMobile = document.getElementById("selectCategoriaMobile");
if (selectMobile) {
  selectMobile.addEventListener("change", e => {
    carregarProdutos({ categoria: e.target.value || "todos" });
  });
}

// ==========================================================
// 🎛️ FILTROS AVANÇADOS (offcanvas) — categorias / fornecedores
// ==========================================================
async function carregarFiltros() {
  try {
    // 🔸 Categoria
    const respCat = await fetch("/api/categorias");
    if (respCat.ok) {
      const categorias = await respCat.json();
      const selectCat = document.getElementById("filtroCategoria");
      if (selectCat) {
        selectCat.innerHTML = '<option value="">Todas</option>';
        categorias.forEach((c) => {
          const opt = document.createElement("option");
          opt.value = c.nome || c.id || "";
          opt.textContent = c.nome;
          selectCat.appendChild(opt);
        });
      }
    }

    // 🔸 Fornecedor
    const respFor = await fetch("/api/fornecedores");
    if (respFor.ok) {
      const fornecedores = await respFor.json();
      const selectFor = document.getElementById("filtroFornecedor");
      if (selectFor) {
        selectFor.innerHTML = '<option value="">Todos</option>';
        fornecedores.forEach((f) => {
          const opt = document.createElement("option");
          opt.value = f.nome_fantasia || f.razao_social || f.nome || "";
          opt.textContent = f.nome_fantasia || f.razao_social || f.nome;
          selectFor.appendChild(opt);
        });
      }
    }
  } catch (err) {
    console.error("❌ Erro ao carregar filtros:", err);
  }
}

// 🔍 Aplicar filtros avançados e recarregar catálogo
async function aplicarFiltros() {
  const nome = document.getElementById("filtroNome")?.value.trim() || "";
  const categoria = document.getElementById("filtroCategoria")?.value || "";
  const fornecedor = document.getElementById("filtroFornecedor")?.value || "";
  const precoMin = document.getElementById("filtroPrecoMin")?.value || "";
  const precoMax = document.getElementById("filtroPrecoMax")?.value || "";

  const params = new URLSearchParams();
  if (nome) params.append("busca", nome);
  if (categoria) params.append("categoria", categoria);
  if (fornecedor) params.append("fornecedor", fornecedor);
  if (precoMin) params.append("preco_min", precoMin);
  if (precoMax) params.append("preco_max", precoMax);

  lista.innerHTML = "<p class='text-center mt-5'>🔎 Filtrando produtos...</p>";

  try {
    const res = await fetch(`/api/catalogo?${params.toString()}`); // 🔓 sem token
    if (!res.ok) throw new Error("Erro ao aplicar filtros");
    const data = await res.json();
    const produtos = data.produtos || [];

    if (produtos.length === 0) {
      lista.innerHTML =
        "<p class='text-center mt-5 text-muted'>Nenhum produto encontrado com esses filtros.</p>";
      return;
    }

    // Renderiza produtos filtrados
    lista.innerHTML = produtos
      .map((p) => {
        const imagensHTML =
          p.imagens && p.imagens.length > 0
            ? p.imagens
                .map((img) => `<div class='swiper-slide'><img src='${img}' alt='${p.nome}'></div>`)
                .join("")
            : `<div class='swiper-slide'><img src='${p.imagem_url || "/static/img/no-image.png"}' alt='${p.nome}'></div>`;

        let botaoComprar = "";
        if (["master", "admin", "vendedor"].includes(perfilUsuario)) {
          botaoComprar = `
            <button class="btn w-100 mt-2" style="background:#6f42c1;color:#fff;font-weight:600;border:none;"
                    onclick="comprarInterno(${p.id}, '${p.nome}', ${p.preco_venda})">🛒 Comprar agora</button>`;
        } else {
          botaoComprar = `
            <button class="btn w-100 mt-2" style="background:#25d366;color:#fff;font-weight:600;border:none;"
                    onclick="comprarWhatsApp('${p.nome}', ${p.preco_venda}, '${p.codigo_interno || ''}', '${p.codigo_barras || ''}')">💬 Comprar pelo WhatsApp</button>`;
        }

        return `
        <div class="card produto-card" data-categoria="${p.categoria || ''}">
          <div class="swiper produto-swiper">
            <div class="swiper-wrapper">${imagensHTML}</div>
            <div class="swiper-pagination"></div>
          </div>
          <div class="descricao">
            <h3>${p.nome}</h3>
            <div class="preco">R$ ${Number(p.preco_venda || 0).toFixed(2).replace(".", ",")}</div>
            <p class="text-muted small mb-1">${p.categoria || ""} • ${p.fornecedor_nome || ""}</p>
            <div class="botoes">
              ${botaoComprar}
              <button class="btn w-100 mt-2" style="background:#c49b63;color:#fff;font-weight:600;border:none;"
                      onclick="verDetalhes(${p.id})">🔍 Ver detalhes</button>
            </div>
          </div>
        </div>`;
      })
      .join("");

    // reinicializa carrosséis
    document.querySelectorAll(".produto-swiper").forEach((el) => {
      new Swiper(el, {
        loop: true,
        pagination: { el: el.querySelector(".swiper-pagination"), clickable: true },
        autoplay: { delay: 3000 },
      });
    });

    // Fecha painel lateral
    const canvasEl = document.getElementById("offcanvasFiltros");
    const canvas = bootstrap.Offcanvas.getInstance(canvasEl);
    canvas?.hide();
    setTimeout(() => {
      document.querySelectorAll(".offcanvas-backdrop.show").forEach((el) => el.remove());
      document.body.style.overflow = "auto";
    }, 300);
  } catch (err) {
    console.error("❌ Erro ao aplicar filtros:", err);
    lista.innerHTML = "<p class='text-center text-danger mt-5'>Erro ao aplicar filtros.</p>";
  }
}

// 🧹 Limpar filtros e recarregar todos os produtos
async function limparFiltros() {
  document.getElementById("filtroNome").value = "";
  document.getElementById("filtroCategoria").value = "";
  document.getElementById("filtroFornecedor").value = "";
  document.getElementById("filtroPrecoMin").value = "";
  document.getElementById("filtroPrecoMax").value = "";
  await carregarProdutos(); // volta para /api/catalogo (todos)

  // Fecha painel lateral
  const canvasEl = document.getElementById("offcanvasFiltros");
  const canvas = bootstrap.Offcanvas.getInstance(canvasEl);
  canvas?.hide();

  // Corrige backdrop visual
  setTimeout(() => {
    document.querySelectorAll(".offcanvas-backdrop.show").forEach((el) => el.remove());
    document.body.style.overflow = "auto";
  }, 300);
}

// ==========================================================
// 🚀 Inicialização
// ==========================================================
document.addEventListener("DOMContentLoaded", async () => {
  // Carrega catálogo e opções dos selects
  perfilUsuario = localStorage.getItem("tipo_usuario") || null;
  await carregarProdutos();   // -> /api/catalogo (todos)
  carregarFiltros();
});

// ==========================================================
// 🔚 Fim
// ==========================================================
