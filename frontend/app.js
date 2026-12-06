// ConfereJá - cliente PWA mínimo (uso em coletor com leitor de código de barras)
const API = "/api";
let token = null;
let conferenciaAtual = null;

const $ = (id) => document.getElementById(id);

function mostrar(tela) {
  document.querySelectorAll(".tela").forEach((t) => (t.hidden = t.id !== tela));
}

async function api(caminho, opcoes = {}) {
  const resp = await fetch(API + caminho, {
    ...opcoes,
    headers: {
      "Content-Type": "application/json",
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    },
  });
  const corpo = await resp.json().catch(() => ({}));
  if (!resp.ok) throw { status: resp.status, corpo };
  return corpo;
}

// Alerta acessível: não depende só de cor (ícone + texto + som + vibração)
function alertar(tipo, texto) {
  const el = $("alerta");
  const icones = { ok: "✔", erro: "✖", aviso: "⚠" };
  el.className = `alerta ${tipo}`;
  el.textContent = `${icones[tipo]} ${texto}`;
  if (tipo !== "ok") {
    try {
      const ctx = new AudioContext();
      const osc = ctx.createOscillator();
      osc.frequency.value = 440;
      osc.connect(ctx.destination);
      osc.start();
      osc.stop(ctx.currentTime + 0.4);
    } catch (_) {}
    if (navigator.vibrate) navigator.vibrate([200, 100, 200]);
  }
}

$("form-login").addEventListener("submit", async (e) => {
  e.preventDefault();
  $("erro-login").textContent = "";
  try {
    const r = await api("/auth/login", {
      method: "POST",
      body: JSON.stringify({ matricula: $("matricula").value, senha: $("senha").value }),
    });
    token = r.access_token;
    $("usuario").textContent = r.nome;
    $("senha").value = "";
    carregarDocumentos();
  } catch (err) {
    $("erro-login").textContent = err.corpo?.detail || "Falha ao entrar";
  }
});

// Rótulos legíveis para o conferente (ajuste da rodada 1 de avaliação)
const ETAPAS = { recebimento: "Recebimento", separacao: "Separação", expedicao: "Expedição" };
const STATUS = {
  em_andamento: "em andamento",
  aguardando_aprovacao: "aguardando supervisor",
  concluida: "concluída",
};

// Mantém o foco no campo do leitor para não perder a próxima bipagem
function focarLeitor() {
  setTimeout(() => $("leitor").focus(), 0);
}

function nomeDoItem(codigo) {
  const item = conferenciaAtual?.itens.find((i) => i.codigo_barras === codigo);
  return item?.descricao || codigo;
}

async function carregarDocumentos() {
  const docs = await api("/documentos");
  const lista = $("lista-documentos");
  lista.innerHTML = "";
  docs.forEach((d) => {
    const li = document.createElement("li");
    const b = document.createElement("button");
    b.textContent = `${d.numero_origem} · ${ETAPAS[d.etapa] || d.etapa} · ${d.total_itens} itens`;
    b.onclick = () => abrirConferencia(d.id_documento);
    li.appendChild(b);
    lista.appendChild(li);
  });
  mostrar("tela-lista");
}

async function abrirConferencia(idDocumento) {
  conferenciaAtual = await api(`/documentos/${idDocumento}/conferencias`, { method: "POST" });
  renderizar();
  mostrar("tela-conferencia");
  $("alerta").textContent = "";
  $("leitor").focus();
}

function renderizar() {
  const c = conferenciaAtual;
  $("titulo-conferencia").textContent = `Documento ${c.numero_origem} (${STATUS[c.status] || c.status})`;
  const total = c.itens.reduce((s, i) => s + i.esperado, 0);
  const lidos = c.itens.reduce(
    (s, i) => s + (i.excecao_aprovada ? i.esperado : Math.min(i.lido, i.esperado)),
    0
  );
  $("progresso").textContent = `${lidos} de ${total} unidades conferidas`;
  $("barra").value = lidos;
  $("barra").max = total;
  // Ajuste da rodada 2: conferência concluída não aceita mais leituras
  const concluida = c.status === "concluida";
  $("leitor").disabled = concluida;
  $("btn-concluir").disabled = concluida;
  $("btn-voltar").textContent = concluida ? "Voltar para a lista de documentos" : "Voltar";
  $("btn-voltar").classList.toggle("secundario", !concluida);
  $("itens").innerHTML = c.itens
    .map((i) => {
      const completo = i.lido >= i.esperado || i.excecao_aprovada;
      return `<tr class="${completo ? "completo" : ""}">
        <td>${i.descricao || i.codigo_barras}</td>
        <td>${completo ? "✔ " : ""}${i.lido} / ${i.esperado}${i.excecao_aprovada ? " (exceção)" : ""}</td>
      </tr>`;
    })
    .join("");
}

$("leitor").addEventListener("keydown", async (e) => {
  if (e.key !== "Enter") return;
  const codigo = e.target.value.trim();
  e.target.value = "";
  if (!codigo) return;
  let r;
  try {
    r = await api(`/conferencias/${conferenciaAtual.id_conferencia}/leituras`, {
      method: "POST",
      body: JSON.stringify({ codigo_barras: codigo }),
    });
  } catch (err) {
    // Ajuste da rodada 2: falha na leitura nunca fica silenciosa
    const motivo = typeof err.corpo?.detail === "string" ? err.corpo.detail : "falha de comunicação";
    alertar("aviso", `Leitura de ${codigo} não registrada: ${motivo}. Bipe novamente ou chame o supervisor.`);
    focarLeitor();
    return;
  }
  const textos = {
    ok: `${nomeDoItem(codigo)} conferido`,
    fora_do_pedido: `Produto ${codigo} NÃO pertence a este documento. Separe-o e não envie.`,
    excedente: `${nomeDoItem(codigo)}: quantidade já atingida. Devolva a unidade extra.`,
  };
  alertar(r.alerta ? "erro" : "ok", textos[r.resultado]);
  conferenciaAtual = await api(`/conferencias/${conferenciaAtual.id_conferencia}`);
  renderizar();
  focarLeitor();
});

$("btn-concluir").addEventListener("click", async () => {
  try {
    conferenciaAtual = await api(`/conferencias/${conferenciaAtual.id_conferencia}/concluir`, {
      method: "POST",
    });
    renderizar();
    alertar("ok", "Conferência concluída e registrada na auditoria");
    $("btn-voltar").focus();
    return;
  } catch (err) {
    const d = err.corpo?.detail;
    if (typeof d === "object") {
      const faltando = conferenciaAtual.itens
        .filter((i) => !i.excecao_aprovada && i.lido < i.esperado)
        .map((i) => `${i.descricao || i.codigo_barras} (faltam ${i.esperado - i.lido})`)
        .join(", ");
      alertar("aviso", `Ainda não dá para concluir. Faltam: ${faltando}`);
    } else {
      alertar("aviso", d);
    }
  }
  focarLeitor();
});

$("btn-voltar").addEventListener("click", carregarDocumentos);

if ("serviceWorker" in navigator) {
  navigator.serviceWorker.register("sw.js").catch(() => {});
}
