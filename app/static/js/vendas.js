// ======================================================
// 💎 VENDAS.JS — NOVO FLUXO | Step 1 + Step 2 integrados
// ======================================================

document.addEventListener("DOMContentLoaded", async () => {
  console.log("%c[Step 1 – Produto] Inicializando...", "color:#6f42c1;font-weight:bold;");

  // ======================================================
  // 🌍 Estado global
  // ======================================================
  const state = {
    produto: null,
    cliente: null,
    pagamento: null,
    promissoria: null,
    resumo: {},
  };

  // ======================================================
  // 🔹 Controle de etapas
  // ======================================================
  const steps = ["step1","step2","step3","step4","step5","resumoVenda"];
  function showStep(id){
    steps.forEach(s=>{
      const el=document.getElementById(s);
      if(el) el.style.display=s===id?"block":"none";
    });
    console.log(`➡️ Etapa atual: ${id}`);
  }
  showStep("step1");

  // ======================================================
  // 🎯 CLIQUE NAS ETAPAS VISUAIS (nav superior)
  // ======================================================

  // Mapeia os botões/ícones da barra superior pelo atributo data-step
  const stepNav = {
    step1: document.querySelector('[data-step="step1"]'),
    step2: document.querySelector('[data-step="step2"]'),
    step3: document.querySelector('[data-step="step3"]'),
    step4: document.querySelector('[data-step="step4"]'),
    step5: document.querySelector('[data-step="step5"]'),
  };

  // Atualiza a cor/estado ativo dos ícones
  function atualizarEtapasAtivas(stepAtual) {
    Object.keys(stepNav).forEach((id) => {
      const el = stepNav[id];
      if (!el) return;
      el.classList.toggle("ativo", id === stepAtual);
    });
  }

  // Clique nos ícones do topo
  Object.entries(stepNav).forEach(([id, el]) => {
    if (!el) return;

    el.addEventListener("click", () => {
      // ⚙️ Regras de navegação
      if (id === "step1") {
        showStep("step1");
        atualizarEtapasAtivas("step1");
        return;
      }

      if (id === "step2") {
        if (!state.produto) {
          Swal.fire("Atenção", "Selecione um produto antes de avançar.", "info");
          return;
        }
        showStep("step2");
        atualizarEtapasAtivas("step2");
        return;
      }

      if (id === "step3") {
        if (!state.cliente) {
          Swal.fire("Atenção", "Escolha ou cadastre um cliente antes de prosseguir.", "info");
          return;
        }
        showStep("step3");
        atualizarEtapasAtivas("step3");
        return;
      }

      if (id === "step4") {
        if (!state.pagamento) {
          Swal.fire("Atenção", "Informe o método de pagamento primeiro.", "info");
          return;
        }
        showStep("step4");
        atualizarEtapasAtivas("step4");
        return;
      }

      if (id === "step5") {
        if (!state.resumo || !state.pagamento) {
          Swal.fire("Atenção", "Finalize as etapas anteriores antes de continuar.", "info");
          return;
        }
        showStep("step5");
        atualizarEtapasAtivas("step5");
      }
    });
  });

  // ======================================================
  // 🛒 Parâmetros via URL
  // ======================================================
  const p=new URLSearchParams(window.location.search);
  const produtoId=p.get("id");
  const produtoNome=p.get("nome");
  const produtoPreco=parseFloat(p.get("preco"))||0;
  const produtoDescricao=p.get("descricao")||"";
  const produtoImagem=p.get("imagem")||"/static/img/no-image.png";

  // ======================================================
  // 🎯 Seletores – Step 1
  // ======================================================
  const imgEl=document.getElementById("produtoImagem");
  const nomeEl=document.getElementById("produtoNome");
  const descEl=document.getElementById("produtoDescricao");
  const precoEl=document.getElementById("produtoPreco");
  const estoqueEl=document.getElementById("estoqueDisponivel");
  const qtdEl=document.getElementById("qtdProduto");
  const btnMais=document.getElementById("btnAumentarQtd");
  const btnMenos=document.getElementById("btnDiminuirQtd");
  const btnAvancar=document.getElementById("btnAvancarProduto");

  // ======================================================
  // 🔍 Modal – ampliar imagem
  // ======================================================
  imgEl?.addEventListener("click",()=>{
    const modal=new bootstrap.Modal(document.getElementById("modalImagemProduto"));
    const modalImg=document.getElementById("imagemAmpliada");
    const modalTitle=document.getElementById("tituloModalImagem");
    modalImg.src=state.produto?.imagem||imgEl.src;
    modalTitle.textContent=state.produto?.nome||"Visualização do Produto";
    modal.show();
  });

  // ======================================================
  // 🔍 Zoom, arraste e pinch-zoom
  // ======================================================
  const modalImg=document.getElementById("imagemAmpliada");
  let isZoomed=false,isDragging=false,startX=0,startY=0,currentScale=1;

  modalImg?.addEventListener("dblclick",()=>{
    isZoomed=!isZoomed;
    modalImg.style.transform=isZoomed?"scale(2)":"scale(1)";
    modalImg.classList.toggle("zoomed",isZoomed);
  });

  modalImg?.addEventListener("wheel",e=>{
    e.preventDefault();
    const scale=e.deltaY<0?1.1:0.9;
    const m=modalImg.style.transform.match(/scale\(([\d.]+)\)/);
    const cur=m?parseFloat(m[1]):1;
    const newScale=Math.min(Math.max(cur*scale,1),3);
    modalImg.style.transform=`scale(${newScale})`;
    isZoomed=newScale>1;
  });

  modalImg?.addEventListener("mousedown",e=>{
    if(!isZoomed)return;
    isDragging=true;
    startX=e.pageX-modalImg.offsetLeft;
    startY=e.pageY-modalImg.offsetTop;
  });
  document.addEventListener("mouseup",()=>isDragging=false);
  document.addEventListener("mousemove",e=>{
    if(!isDragging||!isZoomed)return;
    e.preventDefault();
    const x=e.pageX-startX,y=e.pageY-startY;
    modalImg.style.left=`${x}px`;modalImg.style.top=`${y}px`;
  });

  // Pinch mobile
  let initialDistance=0;
  function getDist(t){const[a,b]=t;return Math.hypot(a.pageX-b.pageX,a.pageY-b.pageY);}
  modalImg?.addEventListener("touchstart",e=>{
    if(e.touches.length===2){e.preventDefault();initialDistance=getDist(e.touches);}
  });
  modalImg?.addEventListener("touchmove",e=>{
    if(e.touches.length===2){
      e.preventDefault();
      const nd=getDist(e.touches);
      let s=Math.min(Math.max(currentScale*(nd/initialDistance),1),3);
      modalImg.style.transform=`scale(${s})`;
    }
  });
  modalImg?.addEventListener("touchend",e=>{
    if(e.touches.length===0){
      const m=modalImg.style.transform.match(/scale\(([\d.]+)\)/);
      currentScale=m?parseFloat(m[1]):1;
      if(currentScale<=1.05){modalImg.style.transform="scale(1)";currentScale=1;}
    }
  });

  // ======================================================
  // 🧩 Dados iniciais
  // ======================================================
  nomeEl.textContent=produtoNome||"Produto não informado";
  descEl.textContent=produtoDescricao||"Carregando...";
  precoEl.textContent=`R$ ${produtoPreco.toFixed(2).replace(".",",")}`;
  imgEl.src=produtoImagem;
  let estoqueAtual=0,precoAtual=produtoPreco;

  // ======================================================
  // 📦 Busca dados reais backend
  // ======================================================
  if(produtoId){
    try{
      const r=await fetch(`/api/catalogo/${produtoId}`);
      if(r.ok){
        const d=await r.json();
        estoqueAtual=parseInt(d.estoque_atual||0);
        estoqueEl.textContent=estoqueAtual||"0";
        if(d.descricao)descEl.textContent=d.descricao;
        if(d.imagem_url)imgEl.src=d.imagem_url;
        if(d.preco){precoAtual=parseFloat(d.preco);precoEl.textContent=`R$ ${precoAtual.toFixed(2).replace(".",",")}`;}
      }
    }catch(err){console.error("❌ Erro produto:",err);}
  }

  // ======================================================
  // 🔢 Quantidade + validação
  // ======================================================
  function validarQuantidade(){
    let q=parseInt(qtdEl.value)||1;
    if(estoqueAtual>0&&q>estoqueAtual)q=estoqueAtual;
    if(q<1)q=1;
    qtdEl.value=q;validarProduto();
  }
  btnMais?.addEventListener("click",()=>{qtdEl.value=(parseInt(qtdEl.value)||1)+1;validarQuantidade();});
  btnMenos?.addEventListener("click",()=>{qtdEl.value=Math.max(1,(parseInt(qtdEl.value)||1)-1);validarQuantidade();});
  qtdEl?.addEventListener("input",validarQuantidade);

  function validarProduto(){
    const idValido=!!produtoId;
    const qtdValida=parseInt(qtdEl.value)>=1&&(estoqueAtual===0||parseInt(qtdEl.value)<=estoqueAtual);
    const ok=idValido&&qtdValida;
    btnAvancar.disabled=!ok;
    if(ok){
      const qtd=parseInt(qtdEl.value)||1;
      state.produto={id:produtoId,nome:nomeEl.textContent,descricao:descEl.textContent,preco:precoAtual,imagem:imgEl.src,estoque:estoqueAtual,qtd};
      state.resumo.valor_bruto=precoAtual*qtd;
    }
  }
  validarProduto();

  // ======================================================
  // ⏩ Avançar Step 2
  // ======================================================
  btnAvancar?.addEventListener("click",e=>{
    e.preventDefault();
    if(btnAvancar.disabled||!state.produto)return alert("Selecione um produto válido.");
    console.log("➡️ Avançando para Step 2 (Cliente)...");
    showStep("step2");
  });

  // ======================================================
  // 👤 STEP 2 — CLIENTE (Busca + Cadastro + Botões condicionais)
  // ======================================================

  // 🔐 Helper global
  function getAuthHeaders(isJson = true) {
    const token =
      sessionStorage.getItem("access_token") ||
      localStorage.getItem("access_token");

    if (!token) {
      Swal.fire({
        icon: "warning",
        title: "Sessão expirada",
        text: "Faça login novamente.",
        confirmButtonText: "Ir para o login",
        confirmButtonColor: "#6f42c1",
      }).then(() => (window.location.href = "/login"));
      return null;
    }

    return isJson
      ? { "Content-Type": "application/json", Authorization: `Bearer ${token}` }
      : { Authorization: `Bearer ${token}` };
  }

  // 🎯 Seletores
  const cpfInput = document.getElementById("cpfCliente");
  const btnBuscarCliente = document.getElementById("btnBuscarCliente");
  const btnNovoCliente = document.getElementById("btnNovoCliente");
  const resultadoCliente = document.getElementById("resultadoCliente");
  const btnVoltarProduto = document.getElementById("btnVoltarProduto");
  const btnAvancarCliente = document.getElementById("btnAvancarCliente");

  // Inicialmente oculta botões de navegação
  btnVoltarProduto.style.display = "none";
  btnAvancarCliente.style.display = "none";
  btnNovoCliente.style.display = "none";

  // ======================================================
  // 🧩 Utilitários
  // ======================================================
  function limparCPF(cpf) { return (cpf || "").replace(/\D/g, ""); }
  function formatarCPF(cpf) {
    const c = (cpf || "").replace(/\D/g, "");
    return c.length === 11 ? c.replace(/^(\d{3})(\d{3})(\d{3})(\d{2})$/, "$1.$2.$3-$4") : cpf;
  }

  // ======================================================
  // 🔍 Buscar cliente por CPF
  // ======================================================
  btnBuscarCliente?.addEventListener("click", async () => {
    const cpfLimpo = limparCPF(cpfInput?.value || "");
    if (!cpfLimpo || cpfLimpo.length !== 11) {
      Swal.fire("CPF inválido", "Digite um CPF válido com 11 dígitos.", "warning");
      return;
    }

    resultadoCliente.innerHTML = `<div class="text-center text-muted py-3">🔎 Buscando cliente...</div>`;
    btnAvancarCliente.disabled = true;

    const headers = getAuthHeaders(false);
    if (!headers) return;

    try {
      const resp = await fetch(`/api/clientes/buscar?cpf=${cpfLimpo}`, { headers });

      if (resp.ok) {
        const data = await resp.json();
        if (data && data.id) {
          resultadoCliente.innerHTML = `
            <div class="card border-success shadow-sm animate__animated animate__fadeIn">
              <div class="card-body">
                <h6 class="fw-bold text-success mb-1">Cliente encontrado ✅</h6>
                <p><b>Nome:</b> ${data.nome}</p>
                <p><b>CPF:</b> ${formatarCPF(data.cpf)}</p>
                <p><b>Telefone:</b> ${data.telefone || "—"}</p>
                <p><b>Email:</b> ${data.email || "—"}</p>
              </div>
            </div>`;
          btnNovoCliente.style.display = "none";
          btnVoltarProduto.style.display = "inline-block";
          btnAvancarCliente.style.display = "inline-block";
          btnAvancarCliente.disabled = false;
          state.cliente = data;
        }
      } else if (resp.status === 404) {
        resultadoCliente.innerHTML = `
          <div class="alert alert-warning text-center animate__animated animate__fadeIn">
            Nenhum cliente encontrado com este CPF.
          </div>`;
        btnNovoCliente.style.display = "inline-block";
        btnVoltarProduto.style.display = "none";
        btnAvancarCliente.style.display = "none";
      } else if (resp.status === 401) {
        Swal.fire("Sessão expirada", "Faça login novamente.", "warning");
      } else {
        resultadoCliente.innerHTML = `
          <div class="alert alert-danger text-center">
            Erro ao buscar cliente. Tente novamente.
          </div>`;
        btnNovoCliente.style.display = "inline-block";
        btnVoltarProduto.style.display = "none";
        btnAvancarCliente.style.display = "none";
      }
    } catch (err) {
      resultadoCliente.innerHTML = `
        <div class="alert alert-danger text-center">
          Erro de conexão com o servidor.
        </div>`;
      btnNovoCliente.style.display = "inline-block";
      btnVoltarProduto.style.display = "none";
      btnAvancarCliente.style.display = "none";
      console.error("❌ Erro ao buscar cliente:", err);
    }
  });

  // ======================================================
  // 🧾 Modal Novo Cliente — inicialização robusta
  // ======================================================
  let modalNovoCliente = null;

  window.addEventListener("load", () => {
    // garante que o Bootstrap já foi carregado
    if (typeof bootstrap === "undefined") {
      console.error("⚠️ Bootstrap ainda não carregado!");
      return;
    }

    const modalEl = document.getElementById("modalNovoCliente");
    if (modalEl) {
      modalNovoCliente = new bootstrap.Modal(modalEl);
      console.log("🧾 Modal Novo Cliente inicializado ✅ via window.load");
    } else {
      console.warn("⚠️ Modal Novo Cliente não encontrado no DOM.");
    }
  });


  // ======================================================
  // 🆕 Cadastro de novo cliente (garante inicialização dinâmica)
  // ======================================================
  btnNovoCliente?.addEventListener("click", () => {
    try {
      // se ainda não existe, cria a instância do modal agora
      if (!modalNovoCliente) {
        const modalEl = document.getElementById("modalNovoCliente");
        if (modalEl && typeof bootstrap !== "undefined") {
          modalNovoCliente = new bootstrap.Modal(modalEl);
          console.log("🧾 Modal Novo Cliente inicializado dinamicamente ✅");
        }
      }

      // tenta abrir o modal
      if (modalNovoCliente) {
        modalNovoCliente.show();
      } else {
        Swal.fire(
          "Erro",
          "O modal não pôde ser inicializado. Verifique se o Bootstrap Bundle está carregado.",
          "error"
        );
        console.error("❌ Modal Novo Cliente não inicializado ou Bootstrap ausente.");
      }
    } catch (err) {
      console.error("⚠️ Erro ao tentar abrir o modal:", err);
    }
  });


  // 💾 Após salvar cliente, exibe botões
  document.getElementById("btnSalvarCliente")?.addEventListener("click", async () => {
    // (aqui entra sua lógica de POST /api/clientes/)
    // Depois do sucesso:
    btnNovoCliente.style.display = "none";
    btnVoltarProduto.style.display = "inline-block";
    btnAvancarCliente.style.display = "inline-block";
    btnAvancarCliente.disabled = false;
  });

  // ======================================================
  // 🔙 Voltar / Avançar — STEP 1 e STEP 2
  // ======================================================
  btnVoltarProduto?.addEventListener("click", (e) => {
    e.preventDefault();
    showStep("step1");
  });

  btnAvancarCliente?.addEventListener("click", (e) => {
    e.preventDefault();
    if (!state.cliente?.id) {
      Swal.fire("Atenção", "Selecione ou cadastre um cliente antes de prosseguir.", "info");
      return;
    }
    console.log("➡️ Avançando para Step 3 (Pagamento)...");
    showStep("step3");
  });

  console.log("%c[Step 1 + Step 2] Prontos ✅", "color:#28a745;font-weight:bold;");

  // ======================================================
  // 💳 [STEP 3] Pagamento — Inicialização/Exibição + Cálculos
  // ======================================================

  // Seletores (Step 3)
  const tipoPagamentoSelect = document.getElementById("tipoPagamento");
  const blocoEntrada = document.getElementById("blocoEntrada");
  const blocoParcelas = document.getElementById("blocoParcelas");
  const blocoDesconto = document.getElementById("blocoDesconto");
  const valorBrutoEl = document.getElementById("valorBrutoPagamento");
  const valorLiquidoEl = document.getElementById("valorLiquidoPagamento");
  const mensagemPagamento = document.getElementById("mensagemPagamento");
  const btnAvancarPagamento = document.getElementById("btnAvancarPagamento");
  const descontoPercentInput = document.getElementById("descontoPercent");
  const motivoDescontoInput = document.getElementById("motivoDesconto");
  const valorEntradaInput = document.getElementById("valorEntrada");
  const parcelasSelect = document.getElementById("parcelasPagamento");

  // Estado local do Step 3
  let valorBruto = 0;
  let valorLiquido = 0;
  let valorEntrada = 0;
  let descontoPercent = 0;

  // 🔁 Renderiza valores na tela
  function renderValores() {
    if (valorBrutoEl) {
      valorBrutoEl.textContent = valorBruto.toLocaleString("pt-BR", { style: "currency", currency: "BRL" });
    }
    if (valorLiquidoEl) {
      valorLiquidoEl.textContent = valorLiquido.toLocaleString("pt-BR", { style: "currency", currency: "BRL" });
    }
  }

  // 🧮 Recalcula descontos e entrada
  function recalcularTotais() {
    descontoPercent = parseFloat(descontoPercentInput?.value || "0");
    if (isNaN(descontoPercent) || descontoPercent < 0) descontoPercent = 0;
    if (descontoPercent > 100) descontoPercent = 100;

    const descontoValor = (valorBruto * descontoPercent) / 100;
    valorEntrada = parseFloat(valorEntradaInput?.value || "0");
    if (isNaN(valorEntrada) || valorEntrada < 0) valorEntrada = 0;

    // 💰 Agora o valor líquido considera desconto + entrada
    valorLiquido = Math.max(valorBruto - descontoValor - valorEntrada, 0);

    // ✅ A entrada não pode ser maior que o valor total (bruto), não o líquido
    if (valorEntrada > valorBruto) {
      Swal.fire({
        icon: "warning",
        title: "Entrada inválida",
        text: "A entrada não pode ser maior que o valor total da venda.",
        confirmButtonColor: "#6f42c1",
      });

      // 🔒 Mantém o campo visível e não o apaga
      valorEntrada = valorBruto;
      if (valorEntradaInput) {
        valorEntradaInput.value = valorBruto.toFixed(2);
      }
    }


    // Motivo obrigatório se houver desconto
    if (descontoPercent > 0) {
      motivoDescontoInput?.setAttribute("required", "true");
    } else {
      motivoDescontoInput?.removeAttribute("required");
    }

    renderValores();

    // Atualiza o state para as próximas etapas
    const qtdParcelas = Number(parcelasSelect?.value || 1);

    // O saldo deve ser o valor bruto menos a entrada (não o líquido)
    const saldo = Math.max(valorBruto - valorEntrada, 0);

    // Evita divisão por zero
    const valorParcela = qtdParcelas > 0 ? saldo / qtdParcelas : 0;

    state.pagamento = {
      valor_bruto: valorBruto,
      desconto_percentual: descontoPercent,
      valor_liquido: valorLiquido,
      valor_entrada: valorEntrada,
      motivo_desconto: motivoDescontoInput?.value || "",
      tipo_pagamento: tipoPagamentoSelect?.value || "",
      tipo_entrada: document.getElementById("tipoEntrada")?.value || "",
      parcelas: qtdParcelas,
      saldo_restante: saldo,
      valor_parcela: valorParcela
    };

    // ======================================================
    // 📅 Gera as datas de vencimento das parcelas com validação
    // ======================================================
    function gerarDatasParcelas(qtdParcelas) {
      // 🛑 Proteção: se não há número válido de parcelas, não gera nada
      if (!qtdParcelas || isNaN(qtdParcelas) || Number(qtdParcelas) <= 0) {
        return []; // ✅ Nenhum vencimento gerado
      }

      const datas = [];
      const hoje = new Date();

      for (let i = 0; i < Number(qtdParcelas); i++) {
        const vencimento = new Date(hoje);
        vencimento.setMonth(hoje.getMonth() + i);
        const dataFormatada = vencimento.toLocaleDateString("pt-BR", {
          day: "2-digit",
          month: "2-digit",
          year: "numeric",
        });
        datas.push(dataFormatada);
      }

      return datas;
    }


    /// 🧾 Atualiza o resumo visual de pagamento (com informações dinâmicas)
    const resumoDiv = document.getElementById("mensagemPagamento");
    if (resumoDiv) {
      const tipo = tipoPagamentoSelect?.value || "";
      const tipoEntrada = document.getElementById("tipoEntrada")?.value || "";
      const desconto = descontoPercent > 0 ? `${descontoPercent.toFixed(0)}%` : "0%";
      const motivo = motivoDescontoInput?.value || "—";
      const valorEntradaTxt = valorEntrada > 0
        ? valorEntrada.toLocaleString("pt-BR", { style: "currency", currency: "BRL" })
        : "—";
      const parcelasTxt = qtdParcelas > 1
        ? `${qtdParcelas}× de ${valorParcela.toLocaleString("pt-BR", { style: "currency", currency: "BRL" })}`
        : "À vista";

      let htmlResumo = "";

      // ✅ garantir escopo visível até o final da função
      let parcelasNum = parseInt(document.getElementById("parcelasPagamento")?.value || "0");

      switch (tipo) {
        // 💠 PIX ASAAS
        case "pix_asaas":
          htmlResumo = `
            💠 Pagamento via <b>Pix (Asaas)</b><br>
            🔻 Desconto: <b>${desconto}</b><br>
            📝 Motivo: <b>${motivo}</b>
          `;
          break;

        // 💵 DINHEIRO
        case "dinheiro":
          htmlResumo = `
            💵 Pagamento em <b>dinheiro</b><br>
            🔻 Desconto: <b>${desconto}</b><br>
            📝 Motivo: <b>${motivo}</b>
          `;
          break;

        // 🔁 PERMUTA
        case "permuta":
          htmlResumo = `
            🔁 Venda registrada como <b>permuta</b><br>
            📝 Motivo: <b>${motivo}</b>
          `;
          break;

        // 🧾 BOLETO ASAAS
        case "boleto_asaas": {
          // atualiza a variável visível fora do switch
          parcelasNum = parseInt((qtdParcelas || "0"), 10);

          if (parcelasNum > 0) {
            const datasParcelas = gerarDatasParcelas(parcelasNum);
            const listaVencimentos = datasParcelas
              .map((d, i) => `• ${i + 1}ª Parcela — <b>${d}</b>`)
              .join("<br>");

            htmlResumo = `
              🧾 <b>Boleto Asaas</b><br>
              💰 Tipo de entrada: <b>${tipoEntrada || "—"}</b><br>
              ${tipoEntrada !== "sem_entrada" && tipoEntrada ? `Valor da entrada: <b>${valorEntradaTxt}</b><br>` : ""}
              📅 Vencimentos:<br>
              ${listaVencimentos}
            `;
          } else {
            htmlResumo = `
              🧾 <b>Boleto Asaas</b><br>
              ⚠️ <span class="text-warning">Selecione o número de parcelas para continuar.</span>
            `;
          }
          break;
        }

        // 💳 CARTÃO ASAAS
        case "cartao_asaas":
          // Exibe blocos de entrada e parcelas
          blocoEntrada?.classList.remove("d-none");
          document.getElementById("valorEntrada")?.closest(".form-floating")?.classList.remove("d-none");
          blocoParcelas?.classList.remove("d-none");

          // Atualiza mensagem inicial
          mensagemPagamento.innerHTML = `
            <div class="text-muted small animate__animated animate__fadeIn">
              💳 Forma de pagamento: <b>Cartão de Crédito (Asaas)</b><br>
              Configure a entrada e o parcelamento.
            </div>
          `;
          break
          ;
      }

      // 🔹 Renderiza tudo mantendo o layout original
      if (parcelasNum > 0) {
        resumoDiv.innerHTML = `
          <div class="text-muted small">
            ${htmlResumo}
            <hr class="my-2">
            💰 Saldo de <b>${saldo.toLocaleString("pt-BR",{ style:"currency", currency:"BRL" })}</b>
            em <b>${parcelasTxt}</b> sem juros.
          </div>
        `;
      } else {
        // ❗Sem parcelas definidas: NÃO mostra vencimentos nem bloco de saldo
        resumoDiv.innerHTML = `
          <div class="text-muted small">
            ${htmlResumo}
          </div>
        `;
      }
    }

  console.log("🧮 Recalculo Step 3:", state.pagamento);
  }

  // 🔧 Mostra/oculta blocos por tipo de pagamento (corrigido com lógica de entrada)
  function aplicarVisibilidadePorTipo(tipo) {
    if (!mensagemPagamento) return;

    // 🔹 Garante que o card base do Step 3 fique sempre visível
    const step3Card = document.querySelector("#step3");
    if (step3Card) step3Card.classList.remove("d-none");

    // 🔹 Limpa campos
    [descontoPercentInput, motivoDescontoInput, valorEntradaInput].forEach((el) => {
      if (el) el.value = "";
    });
    descontoPercent = 0;
    valorEntrada = 0;
    valorLiquido = valorBruto;
    renderValores();

    // 🔹 Esconde todos os blocos dinâmicos no início
    [blocoEntrada, blocoParcelas, blocoDesconto].forEach((el) =>
      el?.classList.add("d-none")
    );

    mensagemPagamento.classList.remove("text-success", "text-danger", "text-info");

    switch (tipo) {
      case "pix_asaas":
        blocoDesconto?.classList.remove("d-none");
        mensagemPagamento.innerHTML =
          "💠 Pagamento via <b>Pix (Asaas)</b> — à vista.";
        break;

      case "dinheiro":
        blocoDesconto?.classList.remove("d-none");
        mensagemPagamento.innerHTML =
          "💵 Venda registrada como paga em <b>dinheiro</b>.";
        break;

      case "boleto_asaas":
        // 👉 Mostra apenas tipo de entrada (valor e parcelas aguardam seleção)
        blocoEntrada?.classList.remove("d-none");
        // oculta campo valorEntrada e parcelas até o tipo ser escolhido
        document.getElementById("valorEntrada")?.closest(".form-floating")?.classList.add("d-none");
        blocoParcelas?.classList.add("d-none");
        mensagemPagamento.innerHTML =
          tipo === "boleto_asaas"
            ? "🧾 O boleto será gerado no próximo passo."
            : "💳 O link de pagamento será criado no Asaas.";
        break;

      case "permuta":
        blocoDesconto?.classList.remove("d-none");
        mensagemPagamento.innerHTML =
          "🔁 Venda registrada como <b>permuta</b> (sem cobrança).";
        break;

      default:
        mensagemPagamento.innerHTML =
          "Selecione uma forma de pagamento para ver detalhes.";
    }

    recalcularTotais();
    btnAvancarPagamento && (btnAvancarPagamento.disabled = !tipo);
  }

  // 🚀 Inicializa Step 3 com base em state.produto
  function initStep3FromState() {
    if (!state?.produto) {
      console.warn("⚠️ state.produto ausente ao entrar no Step 3.");
      valorBruto = 0;
    } else {
      const preco = Number(state.produto.preco) || 0;
      const qtd = Number(state.produto.qtd) || 1;
      valorBruto = preco * qtd;
    }

    valorLiquido = valorBruto;
    descontoPercent = 0;
    valorEntrada = 0;

    // 🧹 Limpa inputs
    if (descontoPercentInput) descontoPercentInput.value = "";
    if (motivoDescontoInput) motivoDescontoInput.value = "";
    if (valorEntradaInput) valorEntradaInput.value = "";
    if (parcelasSelect) parcelasSelect.value = "";
    if (document.getElementById("tipoEntrada")) {
      document.getElementById("tipoEntrada").value = "";
    }

    // 🔁 Renderiza os valores de início
    renderValores();

    // 🔧 Atualiza a visibilidade inicial (de acordo com o tipo já selecionado, se houver)
    const tipoAtual = tipoPagamentoSelect?.value || "";
    aplicarVisibilidadePorTipo(tipoAtual);

    // 🧾 Mensagem inicial
    if (mensagemPagamento) {
      mensagemPagamento.textContent =
        tipoAtual
          ? "Selecione os detalhes de pagamento para continuar."
          : "Selecione uma forma de pagamento para ver detalhes.";
    }

    console.log(`💰 [Step 3] Valor bruto carregado: ${valorBruto}`);
  }

  // ⚙️ Mostra o Step 3 completo logo ao abrir (corrige tela vazia)
  document.addEventListener("DOMContentLoaded", () => {
    const step3 = document.getElementById("step3");
    if (step3) step3.classList.remove("d-none");
  });

  // ======================================================
  // 💳 LIMPEZA COMPLETA DO STEP 3 — PAGAMENTO
  // Executa sempre que o usuário muda a forma de pagamento
  // ======================================================
  if (tipoPagamentoSelect) {
    tipoPagamentoSelect.addEventListener("change", (e) => {
      const tipo = e.target.value;
      resetarCamposPagamento(); // 🧹 limpa tudo antes de aplicar novo tipo
      aplicarVisibilidadePorTipo(tipo);
      recalcularTotais();
    });
  }

  // ------------------------------------------------------
  // 🧹 Função central para limpar todos os campos do step
  // ------------------------------------------------------
  function resetarCamposPagamento() {
    console.log("🔄 Limpando todos os campos de pagamento...");

    // 1️⃣ Seletores principais
    const tipoEntrada = document.getElementById("tipoEntrada");
    const valorEntrada = document.getElementById("valorEntrada");
    const parcelas = document.getElementById("parcelasPagamento");
    const descontoPercentInput = document.getElementById("descontoPercent");
    const motivoDescontoInput = document.getElementById("motivoDesconto");
    const resumoPagamento = document.getElementById("mensagemPagamento");
    const btnAvancarPagamento = document.getElementById("btnAvancarPagamento");
    const alertaBox = document.getElementById("alertaPagamento");

    // 2️⃣ Limpa valores visuais
    [tipoEntrada, valorEntrada, parcelas, descontoPercentInput, motivoDescontoInput].forEach((el) => {
      if (el) el.value = "";
    });

    if (resumoPagamento) resumoPagamento.innerHTML = "";

    // 3️⃣ Limpa sessionStorage
    sessionStorage.removeItem("valorEntrada");
    sessionStorage.removeItem("tipoEntrada");
    sessionStorage.removeItem("parcelamentoSelecionado");

    // 4️⃣ Zera variáveis globais do step
    window.valorEntrada = 0;
    window.valorLiquido = 0;
    window.descontoPercent = 0;

    // 5️⃣ Desativa botão “Próximo” até repreechimento
    if (btnAvancarPagamento) {
      btnAvancarPagamento.disabled = true;
      btnAvancarPagamento.classList.add("btn-secondary");
      btnAvancarPagamento.classList.remove("btn-primary");
    }

    // 6️⃣ Exibe mensagem amigável
    if (alertaBox) {
      alertaBox.innerHTML = `
        <div class="alert alert-warning text-center py-2 animate__animated animate__fadeIn">
          💡 <b>Forma de pagamento alterada.</b><br>
          Revise os dados antes de continuar.
        </div>
      `;
    }

    console.log("✅ Campos de pagamento resetados com sucesso.");
  }
  // ------------------------------------------------------
  // ⚙️ MONITORAMENTO DE CAMPOS — INTEGRA REGRA CENTRAL
  // ------------------------------------------------------
  function monitorarCamposPagamento() {
    // Lista dos campos que, ao mudar, disparam a verificação de fluxo
    const campos = [
      "tipoPagamento",
      "tipoEntrada",
      "valorEntrada",
      "parcelasPagamento",
    ].map((id) => document.getElementById(id));

    // Adiciona listeners em todos os campos observados
    campos.forEach((campo) => {
      if (!campo) return;
      campo.addEventListener("input", verificarFluxoPagamento);
      campo.addEventListener("change", verificarFluxoPagamento);
    });

    // 🔁 Executa verificação inicial ao carregar Step 3
    verificarFluxoPagamento();
  }

  // 🟣 Inicializa o monitoramento logo após carregar o Step 3
  monitorarCamposPagamento();

  // ------------------------------------------------------
  // ⚙️ REGRA PRINCIPAL DE FLUXO DO STEP 3 — PAGAMENTO
  // ------------------------------------------------------
  function verificarFluxoPagamento() {
    const tipoPagamento = document.getElementById("tipoPagamento")?.value || "";
    const tipoEntrada = document.getElementById("tipoEntrada")?.value || "";
    const valorEntrada = parseFloat(document.getElementById("valorEntrada")?.value || "0");
    const parcelas = document.getElementById("parcelasPagamento")?.value || "";
    const descontoTxt = (document.getElementById("descontoPercent")?.value || "").trim();
    const motivoTxt = (document.getElementById("motivoDesconto")?.value || "").trim();

    const resumoPagamento = document.getElementById("mensagemPagamento");
    const btnAvancar = document.getElementById("btnAvancarPagamento");

    let liberar = false;
    let resumo = "";

    // =====================================================
    // 💠 PIX / 💵 DINHEIRO / 🔁 PERMUTA — À vista
    // =====================================================
    if (["pix_asaas", "dinheiro", "permuta"].includes(tipoPagamento)) {
      liberar = true;

      let nomeForma = "";
      if (tipoPagamento === "pix_asaas") nomeForma = "PIX (Asaas)";
      else if (tipoPagamento === "dinheiro") nomeForma = "Dinheiro";
      else if (tipoPagamento === "permuta") nomeForma = "Permuta";

      resumo = `
        💠 Forma de pagamento: <b>${nomeForma}</b><br>
        🟢 Pagamento à vista
        ${descontoTxt ? `<br>🔻 Desconto: <b>${descontoTxt}%</b>` : ""}
        ${motivoTxt ? `<br>📝 Motivo: <b>${motivoTxt}</b>` : ""}
      `;
    }

    // =====================================================
    // 🧾 BOLETO ASAAS — Regras com/sem entrada
    // =====================================================
    else if (tipoPagamento === "boleto_asaas") {
      const parcelasNum = parseInt(parcelas || "0");
      let extra = ""; // detalhes como vencimentos/saldo só quando houver parcelas

      if (parcelasNum > 0) {
        // aqui você pode montar os vencimentos reais quando já existir parcelamento calculado
        // ex: extra = `<br>📅 Vencimentos:<br>• 1ª Parcela — ${dataPrimeiraParcela}`;
        // por ora, mantemos vazio até o cálculo real
      }

      if (tipoEntrada === "sem_entrada" && parcelasNum > 0) {
        liberar = true;
        resumo = `
          🧾 <b>Boleto Asaas</b><br>
          📅 Parcelamento: ${parcelasNum}x<br>
          💰 Sem entrada
          ${extra}
        `;
      } else if (["pix", "dinheiro"].includes(tipoEntrada) && valorEntrada > 0 && parcelasNum > 0) {
        liberar = true;
        resumo = `
          🧾 <b>Boleto Asaas</b><br>
          💰 Entrada: R$ ${valorEntrada.toLocaleString("pt-BR",{minimumFractionDigits:2})}<br>
          📅 Parcelamento: ${parcelasNum}x
          ${extra}
        `;
      } else {
        liberar = false;
        resumo = `<span class="text-warning">⚠️ Selecione o número de parcelas para continuar.</span>`;
      }
    }


    // =====================================================
    // 💳 CARTÃO ASAAS — Regras com/sem entrada
    // =====================================================
    else if (tipoPagamento === "cartao_asaas") {
      const parcelasNum = parseInt(parcelas || "0");

      // 🔸 Sem entrada — precisa ter parcelamento válido (>0)
      if (tipoEntrada === "sem_entrada" && parcelasNum > 0) {
        liberar = true;
        resumo = `
          💳 <b>Cartão de Crédito (Asaas)</b><br>
          📅 Parcelamento: ${parcelasNum}x<br>
          💰 Sem entrada
        `;
      }

      // 🔸 Com entrada (Pix ou Dinheiro)
      else if (["pix", "dinheiro"].includes(tipoEntrada) && valorEntrada > 0 && parcelasNum > 0) {
        liberar = true;
        resumo = `
          💳 <b>Cartão de Crédito (Asaas)</b><br>
          💰 Entrada: R$ ${valorEntrada.toLocaleString("pt-BR",{minimumFractionDigits:2})}<br>
          📅 Parcelamento: ${parcelasNum}x
        `;
      }

      // 🔸 Ainda não selecionou parcelas
      else {
        liberar = false;
        resumo = `<span class="text-warning">⚠️ Selecione o número de parcelas para continuar.</span>`;
      }
    }

    // =====================================================
    // 🚫 Caso incompleto ou nenhum tipo selecionado
    // =====================================================
    else if (!tipoPagamento) {
      liberar = false;
      resumo = `<span class="text-warning">⚠️ Selecione a forma de pagamento para continuar.</span>`;
    }

    // 🔘 Atualiza botão
    if (btnAvancar) {
      btnAvancar.disabled = !liberar;
      btnAvancar.classList.toggle("btn-primary", liberar);
      btnAvancar.classList.toggle("btn-secondary", !liberar);
    }

    // 🧾 Atualiza resumo visual
    if (resumoPagamento) {
      resumoPagamento.innerHTML = `
        <div class="text-muted small animate__animated animate__fadeIn">
          ${resumo}
        </div>
      `;
    }

    return liberar;
  }


  // ------------------------------------------------------
  // 🟣 INICIALIZAÇÃO DO MONITORAMENTO E RESUMO DO STEP 3
  // ------------------------------------------------------

  // ⏳ Inicia a escuta de todos os campos e aplica a regra principal
  monitorarCamposPagamento();

  // 💡 Também recalcula valores visuais (desconto, entrada, etc.)
  // sem interferir nas regras de liberação do botão
  descontoPercentInput?.addEventListener("input", () => {
    recalcularTotais();
    verificarFluxoPagamento(); // mantém resumo e botão sincronizados
  });

  valorEntradaInput?.addEventListener("input", () => {
    recalcularTotais();
    verificarFluxoPagamento();
  });

  motivoDescontoInput?.addEventListener("input", () => {
    recalcularTotais();
    verificarFluxoPagamento();
  });

  // 🧩 Novo evento — recalcula quando o número de parcelas muda
  parcelasSelect?.addEventListener("change", recalcularTotais);

  // 🔔 Quando o tipo de entrada muda (com reset de valor e parcelas em Pix/Dinheiro)
  const tipoEntradaSelect = document.getElementById("tipoEntrada");

  tipoEntradaSelect?.addEventListener("change", (e) => {
    const novaEntrada = e.target.value;
    const tipoPagamentoAtual = document.getElementById("tipoPagamento")?.value || "";
    const inputEntrada = document.getElementById("valorEntrada");
    const campoValorEntrada = inputEntrada?.closest(".form-floating");
    const blocoParcelas = document.getElementById("blocoParcelas");
    const parcelasSelect = document.getElementById("parcelasPagamento");

    // 🧹 Sempre resetar parcelas e valor ao mudar tipo de entrada
    if (parcelasSelect) parcelasSelect.value = "";
    if (inputEntrada) inputEntrada.value = "";

    // 🔹 Caso especial: Pix ou Dinheiro → mostra campo, mas começa zerado
    if (["pix", "dinheiro"].includes(novaEntrada)) {
      campoValorEntrada?.classList.remove("d-none");
      blocoParcelas?.classList.remove("d-none");
      inputEntrada.disabled = false;

      valorEntrada = 0;
      recalcularTotais();
      verificarFluxoPagamento();
      return;
    }

    // 🔹 Caso "sem_entrada": oculta campo e mantém parcelas resetadas
    if (novaEntrada === "sem_entrada") {
      campoValorEntrada?.classList.add("d-none");
      blocoParcelas?.classList.remove("d-none");

      if (inputEntrada) {
        inputEntrada.value = "";
        inputEntrada.disabled = true;
        sessionStorage.removeItem("valorEntrada");
      }

      valorEntrada = 0;
      recalcularTotais();
      verificarFluxoPagamento();
      return;
    }

    // 🔹 Qualquer outro tipo → reset total (padrão)
    resetarCamposPagamento();
    recalcularTotais();
    verificarFluxoPagamento();
  });


  // Navegação para Step 3
  stepNav.step3?.addEventListener("click", () => {
    if (!state.cliente) {
      Swal.fire("Atenção", "Escolha ou cadastre um cliente antes de prosseguir.", "info");
      return;
    }
    initStep3FromState();
    showStep("step3");
    atualizarEtapasAtivas("step3");
  });

  // Botão Avançar do Step 2 — reforça init
  btnAvancarCliente?.addEventListener("click", (e) => {
    e.preventDefault();
    if (!state.cliente?.id) {
      Swal.fire("Atenção", "Selecione ou cadastre um cliente antes de prosseguir.", "info");
      return;
    }
    initStep3FromState();
    showStep("step3");
    atualizarEtapasAtivas("step3");
  });

  // ======================================================
  // 🔘 Avançar e Voltar — Step 3 (Pagamento)
  // ======================================================

  // Avançar para Step 4
  btnAvancarPagamento?.addEventListener("click", (e) => {
    e.preventDefault();

    if (!tipoPagamentoSelect?.value) {
      Swal.fire("Atenção", "Selecione uma forma de pagamento.", "info");
      return;
    }

    if (descontoPercent > 0 && !(motivoDescontoInput?.value || "").trim()) {
      Swal.fire("Motivo do Desconto", "Informe o motivo do desconto antes de continuar.", "info");
      return;
    }

    console.log("➡️ Avançando para Step 4 (Promissória)...");
    showStep("step4");
    atualizarEtapasAtivas("step4");
    window.scrollTo({ top: 0, behavior: "smooth" });
  });

  // 🔙 Voltar do Step 3 (Pagamento) → Step 2 (Cliente)
  const btnVoltarCliente = document.getElementById("btnVoltarCliente");

  btnVoltarCliente?.addEventListener("click", (e) => {
    e.preventDefault();
    console.log("↩️ Voltando para Step 2 (Cliente)...");
    showStep("step2");
    atualizarEtapasAtivas("step2");
    window.scrollTo({ top: 0, behavior: "smooth" });
  });

  console.log("%c[Step 3 – Pagamento] Pronto ✅", "color:#28a745;font-weight:bold;");

  // ======================================================
  // 🧾 STEP 4 — PROMISSÓRIA (INTENÇÃO DE GERAÇÃO COM CHECKBOX)
  // ======================================================

  const step4 = document.getElementById("step4");
  const chkPromissoria = document.getElementById("gerarPromissoria");
  const statusPromissoria = document.getElementById("statusPromissoria");
  const btnVoltarPagamento = document.getElementById("btnVoltarPagamento");
  const btnAvancarFinalizacao = document.getElementById("btnAvancarFinalizacao");

  // 🔹 Exibe Step 4 somente se pagamento for boleto Asaas
  function mostrarStep4SeNecessario() {
    const tipoPagamento = state?.pagamento?.tipo_pagamento;
    if (tipoPagamento === "boleto_asaas") {
      console.log("💠 Step 4 habilitado — pagamento via boleto Asaas.");
      showStep("step4");
      atualizarEtapasAtivas("step4");
    } else {
      console.log("⚪ Pagamento não é boleto — pulando Step 4.");
      showStep("step5");
      atualizarEtapasAtivas("step5");
    }
  }

  // 🖋️ Marcar/desmarcar intenção
  chkPromissoria?.addEventListener("change", (e) => {
    const marcado = e.target.checked;
    state.promissoria = { gerar: marcado };

    if (marcado) {
      statusPromissoria.innerHTML = `
        <div class="alert alert-info text-center py-3 rounded-3 shadow-sm animate__animated animate__fadeIn">
          📝 Promissória marcada para geração!<br>
          Ela será criada automaticamente no <b>resumo final</b>, junto com os links de pagamento do Asaas.
        </div>`;
    } else {
      statusPromissoria.innerHTML = `
        <div class="alert alert-secondary text-center py-3 rounded-3 shadow-sm animate__animated animate__fadeIn">
          ❎ Geração da promissória desativada.<br>
          Marque novamente se desejar incluí-la no resumo final.
        </div>`;
    }
  });

  // 🔙 Voltar → Step 3 (Pagamento)
  btnVoltarPagamento?.addEventListener("click", (e) => {
    e.preventDefault();
    console.log("↩️ Voltando para Step 3 (Pagamento)...");
    showStep("step3");
    atualizarEtapasAtivas("step3");
    window.scrollTo({ top: 0, behavior: "smooth" });
  });

  // ⏩ Avançar → Step 5 (Resumo Final)
  btnAvancarFinalizacao?.addEventListener("click", (e) => {
    e.preventDefault();
    console.log("➡️ Avançando para Step 5 (Resumo Final)...");
    showStep("step5");
    atualizarEtapasAtivas("step5");
    window.scrollTo({ top: 0, behavior: "smooth" });
  });

  // ======================================================
  // 🧾 STEP 5 — MONTAR RESUMO FINAL DA VENDA
  // ======================================================
  function preencherResumoFinal() {
    try {
      const produto = state?.produto || {};
      const cliente = state?.cliente || {};
      const pagamento = state?.pagamento || {};

      // 💎 Produto
      const resumoProduto = document.getElementById("resumoProduto");
      if (resumoProduto) {
        resumoProduto.innerHTML = `
          <b>Produto:</b> ${produto.nome || "—"}<br>
          <b>Quantidade:</b> ${produto.quantidade || 1}<br>
          <b>Valor Unitário:</b> R$ ${(produto.valor_unitario || 0).toLocaleString("pt-BR", {minimumFractionDigits:2})}<br>
          <b>Total:</b> R$ ${(produto.total || 0).toLocaleString("pt-BR", {minimumFractionDigits:2})}
        `;
      }

      // 👤 Cliente
      const resumoCliente = document.getElementById("resumoCliente");
      if (resumoCliente) {
        resumoCliente.innerHTML = `
          <b>Nome:</b> ${cliente.nome || "—"}<br>
          <b>CPF:</b> ${cliente.cpf || "—"}<br>
          <b>E-mail:</b> ${cliente.email || "—"}
        `;
      }

      // 💳 Pagamento
      const resumoPagamento = document.getElementById("resumoPagamentoDetalhes");
      if (resumoPagamento) {
        const tipo = formatarFormaPagamento(pagamento.tipoPagamento);
        const entrada = pagamento.valorEntrada > 0
          ? `Entrada: R$ ${pagamento.valorEntrada.toLocaleString("pt-BR", {minimumFractionDigits:2})} (${pagamento.tipoEntrada?.toUpperCase() || "-"})`
          : "Sem entrada";
        const desconto = pagamento.descontoPercent > 0
          ? `Desconto: ${pagamento.descontoPercent}% (${pagamento.motivoDesconto || "-"})`
          : "Sem desconto";
        const parcelas = pagamento.parcelas > 1
          ? `Parcelamento: ${pagamento.parcelas}x`
          : "À vista";
        const saldo = pagamento.valorLiquido > 0
          ? `Saldo a pagar: R$ ${pagamento.valorLiquido.toLocaleString("pt-BR", {minimumFractionDigits:2})}`
          : "";

        resumoPagamento.innerHTML = `
          <b>Forma:</b> ${tipo}<br>
          ${entrada}<br>
          ${desconto}<br>
          ${parcelas}<br>
          ${saldo}
        `;
      }

      // 🔗 Links de pagamento e promissória
      const blocoLinks = document.getElementById("blocoLinksPagamento");
      if (blocoLinks) {
        const links = [];

        // Pix / QRCode Asaas
        if (pagamento.asaas_qr_code_img_entrada || pagamento.asaas_qr_code_url) {
          links.push(`
            <a href="${pagamento.asaas_qr_code_url}" target="_blank" class="btn btn-outline-success w-100 mb-2">
              💠 Abrir QR Code PIX
            </a>
          `);
        }

        // Link boleto
        if (pagamento.asaas_invoice_url) {
          links.push(`
            <a href="${pagamento.asaas_invoice_url}" target="_blank" class="btn btn-outline-primary w-100 mb-2">
              🧾 Visualizar Boleto
            </a>
          `);
        }

        // PaymentLink cartão
        if (pagamento.asaas_payment_link) {
          links.push(`
            <a href="${pagamento.asaas_payment_link}" target="_blank" class="btn btn-outline-info w-100 mb-2">
              💳 Link de Pagamento (Cartão)
            </a>
          `);
        }

        // Promissória Clicksign
        if (pagamento.clicksign_url) {
          links.push(`
            <a href="${pagamento.clicksign_url}" target="_blank" class="btn btn-outline-warning w-100 mb-2">
              ✍️ Assinar Promissória Digital
            </a>
          `);
        }

        blocoLinks.innerHTML = links.length
          ? links.join("")
          : `<p class="small text-muted mb-0">Nenhum link de pagamento disponível.</p>`;
      }
    } catch (err) {
      console.error("❌ Erro ao montar resumo final:", err);
    }
  }

  // Helper para formatar tipo de pagamento
  function formatarFormaPagamento(tipo) {
    switch (tipo) {
      case "pix_asaas": return "Pix (Asaas)";
      case "boleto_asaas": return "Boleto (Asaas)";
      case "cartao_asaas": return "Cartão de Crédito (Asaas)";
      case "dinheiro": return "Dinheiro (à vista)";
      case "permuta": return "Permuta";
      default: return tipo || "—";
    }
  }

  // Dispara ao abrir o Step 5
  document.addEventListener("DOMContentLoaded", () => {
    const observer = new MutationObserver(() => {
      const step5 = document.getElementById("step5");
      if (step5?.classList.contains("active")) {
        preencherResumoFinal();
      }
    });

    observer.observe(document.body, { subtree: true, attributes: true, attributeFilter: ["class"] });
  });



}); // 🔚 ← fechamento movido para o final, englobando Step 1, 2 e 3
