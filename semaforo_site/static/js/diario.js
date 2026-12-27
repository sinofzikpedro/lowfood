"use strict";
const form = $("#form-diario");
const NOMES_TESTE = { lactose: "Lactose", frutose: "Frutose", sorbitol: "Sorbitol", manitol: "Manitol",
  gos: "GOS", trigo: "Frutanos do trigo", cebola: "Frutanos da cebola", alho: "Frutanos do alho" };

form.elements.data.value = hoje();

function atualizarNumeros() {
  for (const barra of form.querySelectorAll("input[type=range]")) {
    barra.parentElement.querySelector("output").textContent = barra.value;
  }
}
form.addEventListener("input", atualizarNumeros);

form.addEventListener("submit", (evento) => {
  evento.preventDefault();
  const data = form.elements.data.value;
  if (!data) return;
  const registro = { obs: form.elements.obs.value.trim() };
  for (const campo of ["bristol", "dor", "inchaco", "gases", "estresse"]) {
    registro[campo] = Number(form.elements[campo].value);
  }
  dados.diario[data] = registro;
  const ok = salvar();
  $("#msg").textContent = ok ? "Dia salvo." : "O navegador não deixou salvar.";
  form.reset();
  form.elements.data.value = hoje();
  atualizarNumeros();
  desenhar();
});

const media = (lista, campo) => (lista.reduce((s, r) => s + r[campo], 0) / lista.length).toFixed(1).replace(".", ",");

// Arquivo para o nutricionista (abre no Excel).
function relatorio() {
  const celula = (valor) => {
    let texto = String(valor ?? "");
    if (/^[=+\-@]/.test(texto)) texto = "'" + texto; // impede que vire fórmula
    return '"' + texto.replace(/"/g, '""') + '"';
  };
  const linhas = [["Data", "Dor", "Inchaço", "Gases", "Estresse", "Bristol", "Observações"],
    ...Object.keys(dados.diario).sort().map((d) => {
      const r = dados.diario[d];
      return [dataBR(d), r.dor, r.inchaco, r.gases, r.estresse, r.bristol, r.obs];
    }),
    [], ["Teste de reintrodução", "Resultado"],
    ...Object.entries(dados.testes).map(([id, v]) => [NOMES_TESTE[id] || id,
      { ok: "tolerou", meio: "parcial", nao: "não tolerou" }[v]])];
  return "\ufeff" + linhas.map((l) => l.map(celula).join(";")).join("\r\n");
}

function apagar(evento, data) {
  if (evento.target.textContent !== "Confirmar") {
    evento.target.textContent = "Confirmar";
    return;
  }
  delete dados.diario[data];
  salvar();
  desenhar();
}

function desenhar() {
  const datas = Object.keys(dados.diario).sort().reverse();
  const ultimos = datas.slice(0, 7).map((d) => dados.diario[d]);
  $("#medias").replaceChildren(datas.length
    ? el("div", { class: "cartao" },
      el("h3", {}, `Média dos últimos ${ultimos.length} registros`),
      el("p", {}, `Dor ${media(ultimos, "dor")} · Inchaço ${media(ultimos, "inchaco")} · Gases ${media(ultimos, "gases")}`),
      el("button", { type: "button", id: "relatorio",
        onclick: () => baixarArquivo("relatorio-fodmap.csv", relatorio(), "text/csv;charset=utf-8") },
      "Baixar relatório para o nutricionista"))
    : el("p", { class: "fraco" }, "Nenhum registro ainda. Salve o de hoje para começar a comparar."));

  $("#registros").replaceChildren(...datas.slice(0, 60).map((d) => {
    const r = dados.diario[d];
    return el("section", { class: "cartao" },
      el("div", { class: "linha entre" }, el("h3", {}, dataBR(d)),
        el("button", { type: "button", onclick: (e) => apagar(e, d) }, "Apagar")),
      el("p", {}, `Dor ${r.dor} · Inchaço ${r.inchaco} · Gases ${r.gases} · Estresse ${r.estresse} · Bristol ${r.bristol || "não evacuou"}`),
      r.obs && el("p", { class: "fraco texto-livre" }, r.obs));
  }));
}
desenhar();
