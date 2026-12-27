"use strict";
const form = $("#form-perfil");

function preencher(perfil) {
  if (!perfil) return;
  for (const campo of ["sexo", "idade", "peso", "altura", "atividade", "dieta", "outra"]) {
    form.elements[campo].value = perfil[campo] ?? "";
  }
  for (const caixa of form.querySelectorAll("input[type=checkbox]")) {
    caixa.checked = (perfil[caixa.name] || []).includes(caixa.value);
  }
}
preencher(dados.perfil);

form.addEventListener("submit", async (evento) => {
  evento.preventDefault();
  const numero = (campo) => form.elements[campo].value === "" ? null : Number(form.elements[campo].value);
  const marcados = (nome) => [...form.querySelectorAll(`[name=${nome}]:checked`)].map((c) => c.value);
  let altura = numero("altura");
  if (altura !== null && altura < 3) altura = Math.round(altura * 100); // digitou em metros
  const perfil = {
    sexo: form.elements.sexo.value, idade: numero("idade"), peso: numero("peso"), altura,
    atividade: numero("atividade"), dieta: form.elements.dieta.value,
    condicoes: marcados("condicoes"), alertas: marcados("alertas"), outra: form.elements.outra.value,
  };
  const erro = $("#erro");
  erro.hidden = true;
  try {
    dados.perfil = (await api("/api/perfil", { perfil })).perfil;
    dados.trocas = {};
    if (!salvar()) throw new Error("O navegador bloqueou o armazenamento. Saia do modo privado e tente de novo.");
    location.href = "/cardapio";
  } catch (e) {
    erro.textContent = e.message;
    erro.hidden = false;
    erro.scrollIntoView({ block: "center" });
  }
});

// ---------- Baixar, carregar e apagar dados ----------
$("#baixar").addEventListener("click", () => {
  baixarArquivo("meus_dados.json", JSON.stringify(dados, null, 2), "application/json");
});

const ehObjeto = (x) => x !== null && typeof x === "object" && !Array.isArray(x);

// Só aceita do arquivo o que tem o formato esperado.
function limparArquivo(novo) {
  if (!ehObjeto(novo) || !("perfil" in novo) || !ehObjeto(novo.diario)) throw new Error("formato");
  const limpo = dadosVazios();
  if (/^\d{4}-\d{2}-\d{2}$/.test(novo.inicio)) limpo.inicio = novo.inicio;
  if (ehObjeto(novo.testes)) limpo.testes = novo.testes;
  if (ehObjeto(novo.trocas)) limpo.trocas = novo.trocas;
  for (const [data, r] of Object.entries(novo.diario)) {
    if (!/^\d{4}-\d{2}-\d{2}$/.test(data) || !ehObjeto(r)) continue;
    const n = (v) => Math.min(10, Math.max(0, Math.round(Number(v)) || 0));
    limpo.diario[data] = { dor: n(r.dor), inchaco: n(r.inchaco), gases: n(r.gases),
      estresse: n(r.estresse), bristol: Math.min(7, n(r.bristol)), obs: String(r.obs || "").slice(0, 500) };
  }
  return limpo;
}

$("#arquivo").addEventListener("change", async (evento) => {
  const msg = $("#msg-dados");
  try {
    const novo = JSON.parse(await evento.target.files[0].text());
    const limpo = limparArquivo(novo);
    if (novo.perfil) limpo.perfil = (await api("/api/perfil", { perfil: novo.perfil })).perfil;
    Object.assign(dados, limpo);
    salvar();
    form.reset();
    preencher(dados.perfil);
    msg.textContent = "Dados carregados.";
  } catch (e) {
    msg.textContent = "Este arquivo não é válido.";
  }
  evento.target.value = "";
});

$("#apagar").addEventListener("click", (evento) => {
  const botao = evento.target;
  if (botao.textContent !== "Confirmar: apagar tudo") {
    botao.textContent = "Confirmar: apagar tudo";
    return;
  }
  Object.assign(dados, dadosVazios());
  salvar();
  form.reset();
  botao.textContent = "Apagar tudo deste aparelho";
  $("#msg-dados").textContent = "Dados apagados.";
});
