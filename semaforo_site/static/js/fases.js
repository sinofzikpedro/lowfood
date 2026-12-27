"use strict";
const RESULTADOS = [["ok", "Tolerei"], ["meio", "Mais ou menos"], ["nao", "Não tolerei"]];
let testes = [];

function situacaoDaEliminacao() {
  if (!dados.inicio) return "Marque o dia em que começou.";
  const n = Math.floor((Date.parse(hoje()) - Date.parse(dados.inicio)) / 86400000) + 1;
  if (n < 1) return "A data está no futuro.";
  if (n <= 14) return `Dia ${n}. Dê pelo menos 2 semanas antes de julgar o resultado.`;
  if (n <= 42) return `Dia ${n}. Se melhorou, pode começar a reintrodução. Se não melhorar até 6 semanas, volte ao médico.`;
  return `Dia ${n}. Passou de 6 semanas: não continue restringindo. Faça a reintrodução ou procure um nutricionista.`;
}

function marcar(id, valor) {
  if (dados.testes[id] === valor) delete dados.testes[id];
  else dados.testes[id] = valor;
  salvar();
  desenhar();
}

function desenhar() {
  $("#situacao").textContent = situacaoDaEliminacao();
  $("#testes").replaceChildren(...testes.map((t) => el("section", { class: "cartao" },
    el("h3", {}, t.nome),
    ...(t.retirado ? [el("p", { class: "fraco" }, "Teste retirado por causa da sua condição de saúde.")] : [
      el("p", {}, t.alimento),
      el("ul", { class: "itens" }, ...t.porcoes.map((p, i) => el("li", {}, el("span", {}, `Dia ${i + 1}`), el("span", {}, p)))),
      el("div", { class: "linha" }, ...RESULTADOS.map(([v, texto]) => el("button",
        { type: "button", "data-teste": t.id, "data-valor": v, "aria-pressed": String(dados.testes[t.id] === v),
          onclick: () => marcar(t.id, v) }, texto))),
    ]))));

  const grupos = [["ok", "Pode voltar ao normal", "V"], ["meio", "Use com moderação", "A"],
    ["nao", "Limite e teste de novo em alguns meses", "R"]];
  const resumo = grupos.flatMap(([v, texto, cor]) => {
    const nomes = testes.filter((t) => !t.retirado && dados.testes[t.id] === v).map((t) => t.nome);
    return nomes.length ? [el("p", {}, el("span", { class: "selo " + cor }, texto), " " + nomes.join(", "))] : [];
  });
  $("#resumo").replaceChildren(...(resumo.length ? resumo
    : [el("p", {}, "Os resultados dos testes aparecem aqui e atualizam a lista de alimentos.")]));
}

async function iniciar() {
  const mensagem = $("#mensagem");
  if (!dados.perfil) return pedirPerfil(mensagem);
  let r;
  try {
    r = await api("/api/fases", { perfil: dados.perfil });
  } catch (e) {
    return mensagem.replaceChildren(aviso(e.message, "vermelho"));
  }
  if (r.bloqueio) return mostrarBloqueio(mensagem, r.bloqueio);
  testes = r.testes;
  $("#fases").hidden = false;
  $("#inicio").value = dados.inicio;
  desenhar();
}

$("#inicio").addEventListener("change", (evento) => {
  dados.inicio = evento.target.value;
  salvar();
  desenhar();
});

iniciar();
