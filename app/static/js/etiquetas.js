// ======================================================
// 💎 etiquetas.js — Controle da tela de geração de etiquetas
// ======================================================

document.addEventListener("DOMContentLoaded", () => {
  const form = document.getElementById("formGerarEtiquetas");
  const msgBox = document.getElementById("msgResultado");
  const campoLote = document.getElementById("lote");

  // =============================================
  // 🕒 1. Gera nome automático do lote
  // =============================================
  if (campoLote && !campoLote.value) {
    const agora = new Date();
    const pad = (n) => n.toString().padStart(2, "0");
    const nome = `Lote_${agora.getFullYear()}${pad(agora.getMonth() + 1)}${pad(agora.getDate())}_${pad(
      agora.getHours()
    )}${pad(agora.getMinutes())}${pad(agora.getSeconds())}`;
    campoLote.value = nome;
  }
  // ============================================================
    // 📜 Carregar histórico de etiquetas no modal
    // ============================================================
    const modalHistorico = document.getElementById("modalHistorico");
    const historicoContainer = document.getElementById("historicoContainer");

    if (modalHistorico) {
    modalHistorico.addEventListener("show.bs.modal", async () => {
        try {
        historicoContainer.innerHTML = `
            <div class="text-center py-4 text-muted">
            <i class="bx bx-loader-alt bx-spin fs-2"></i><br>
            Carregando histórico...
            </div>`;

        const resp = await fetch("/etiquetas/historico");
        if (!resp.ok) throw new Error("Falha ao carregar histórico.");

        const html = await resp.text();
        historicoContainer.innerHTML = html;
        } catch (err) {
        historicoContainer.innerHTML = `
            <div class="alert alert-danger text-center">
            <i class="bx bx-error"></i> Erro ao carregar histórico.
            </div>`;
        console.error("Erro ao carregar histórico:", err);
        }
    });
    }

  // =============================================
  // 🔄 2. Controle de reimpressão (ativa/desativa campos)
  // =============================================
  const switchReimp = document.getElementById("ativarReimpressao");
  const blocoCampos = document.getElementById("camposReimpressao");
  const code = document.getElementById("repeat_code");
  const qtd = document.getElementById("repeat_count");

  if (switchReimp) {
    switchReimp.addEventListener("change", () => {
      const ativo = switchReimp.checked;
      blocoCampos.style.display = ativo ? "block" : "none";
      code.disabled = !ativo;
      qtd.disabled = !ativo;
      if (!ativo) {
        code.value = "";
        qtd.value = "";
      }
    });
  }

    //// =============================================
    // 🧠 3. Envio do formulário e comunicação com backend
    // =============================================
    if (!form) return;

    form.addEventListener("submit", async (e) => {
    e.preventDefault();

    const formData = new FormData(form);

    msgBox.innerHTML = `
        <div class="alert alert-info text-center">
        <i class="bx bx-loader-alt bx-spin"></i> Gerando etiquetas, aguarde...
        </div>`;

    // 🔄 Reseta o botão PDF enquanto gera
    const btnPdf = document.getElementById("btnGerarPDF");
    if (btnPdf) {
        btnPdf.href = "#";
        btnPdf.classList.add("disabled");
        btnPdf.setAttribute("aria-disabled", "true");
    }

    try {
        const resp = await fetch("/etiquetas/gerar", {
        method: "POST",
        body: formData,
        });

        const data = await resp.json();

        if (data.success) {
        // 1️⃣ Mensagem de sucesso
        const htmlLink = data.html_url
            ? `<a href="${data.html_url}" target="_blank" class="btn btn-success btn-sm mt-2">
                <i class="bx bx-barcode"></i> Abrir etiquetas (HTML)
            </a>`
            : "";

        msgBox.innerHTML = `
            <div class="alert alert-success text-center">
            <i class="bx bx-check-circle"></i> ${data.message || "Etiquetas geradas com sucesso."}
            ${htmlLink}
            </div>`;

        // 2️⃣ Prioriza PDF (WeasyPrint)
        const btnPdf = document.getElementById("btnGerarPDF");

        // Aceita várias chaves possíveis do backend
        const pdfUrlRaw = data.pdf_url || data.pdf || data.pdfPath || data.pdf_link;
        const htmlUrlRaw = data.html_url || data.html || data.htmlPath || data.html_link;

        // 🧭 Converte caminhos locais (Windows) em URLs acessíveis
        const normalizePath = (path) => {
            if (!path) return null;
            // extrai apenas o nome do arquivo
            const fileName = path.replace(/^.*[\\/]/, "");
            // monta URL servida pelo FastAPI (/etiquetas/)
            return `/etiquetas/${fileName}`;
        };

        const pdfUrl = normalizePath(pdfUrlRaw);
        const htmlUrl = normalizePath(htmlUrlRaw);

        if (btnPdf) {
            if (pdfUrl) {
            // ✅ PDF gerado — ativa botão e aponta para o arquivo
            btnPdf.href = pdfUrl;
            btnPdf.classList.remove("disabled");
            btnPdf.setAttribute("aria-disabled", "false");
            } else if (htmlUrl) {
            // ⚙️ Fallback: abre o HTML se PDF não existir
            btnPdf.href = htmlUrl;
            btnPdf.classList.remove("disabled");
            btnPdf.setAttribute("aria-disabled", "false");
            } else {
            // ❌ Nenhum link válido
            btnPdf.href = "#";
            btnPdf.classList.add("disabled");
            btnPdf.setAttribute("aria-disabled", "true");
            }
        }
        } else {
        // ❌ Erro de resposta do backend
        msgBox.innerHTML = `
            <div class="alert alert-danger text-center">
            <i class="bx bx-error"></i> ${data.message || "Erro desconhecido."}
            </div>`;
        }
    } catch (err) {
        // ⚠️ Falha na comunicação com o servidor
        msgBox.innerHTML = `
        <div class="alert alert-danger text-center">
            <i class="bx bx-error"></i> Falha na comunicação com o servidor.
        </div>`;
        console.error("Erro ao enviar requisição:", err);
    }
    });
    });

