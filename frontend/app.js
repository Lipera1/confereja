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

async function carregarDocumentos() {
  const docs = await api("/documentos");
  const lista = $("lista-documentos");
  lista.innerHTML = "";
  docs.forEach((d) => {
    const li = document.createElement("li");
    const b = document.createElement("button");
    b.textContent = `${d.numero_origem} · ${d.etapa} · ${d.total_itens} itens`;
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
  $("titulo-conferencia").textContent = `Documento ${c.numero_origem} (${c.status})`;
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
  const r = await api(`/conferencias/${conferenciaAtual.id_conferencia}/leituras`, {
    method: "POST",
    body: JSON.stringify({ codigo_barras: codigo }),
  });
  const textos = {
    ok: "Item conferido",
    fora_do_pedido: `Produto ${codigo} NÃO pertence a este documento`,
    excedente: `Quantidade do produto ${codigo} já atingida`,
  };
  alertar(r.alerta ? "erro" : "ok", textos[r.resultado]);
  conferenciaAtual = await api(`/conferencias/${conferenciaAtual.id_conferencia}`);
  renderizar();
});

$("btn-concluir").addEventListener("click", async () => {
  try {
    conferenciaAtual = await api(`/conferencias/${conferenciaAtual.id_conferencia}/concluir`, {
      method: "POST",
    });
    renderizar();
    alertar("ok", "Conferência concluída e registrada na auditoria");
  } catch (err) {
    const d = err.corpo?.detail;
    alertar("aviso", typeof d === "object" ? `Faltam: ${d.pendentes}` : d);
  }
});

$("btn-voltar").addEventListener("click", carregarDocumentos);

if ("serviceWorker" in navigator) {
  navigator.serviceWorker.register("sw.js").catch(() => {});
}
