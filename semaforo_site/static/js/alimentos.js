"use strict";
let pedido = 0;
let espera;
let resultados = [];
let pagina = 0;
const porPagina = 24;

function mostrarPagina() {
  const inicio = pagina * porPagina;
  const fatia = resultados.slice(inicio, inicio + porPagina);
  const nos = fatia.map(a => el("details", { class: "alimento" },
    el("summary", {},
      el("span", { class: "categoria-alimento" }, a.categoria),
      el("strong", {}, a.nome),
      el("span", { class: "selo " + a.selo }, a.situacao)),
    a.porcao && el("p", {}, "Porção de referência: " + a.porcao),
    a.fodmap && el("p", {}, "FODMAP: " + a.fodmap),
    a.selo === "N" && el("p", {}, "Classificação ainda não verificada para esta preparação."),
    a.para_voce && el("p", {}, "Atenção ao perfil: " + a.para_voce),
    a.observacao && el("p", {}, a.observacao)));
  if (!nos.length) nos.push(el("div", { class: "cartao" },
    el("h3", {}, "Nenhum alimento encontrado"),
    el("p", { class: "fraco" }, "Tente outro nome ou limpe os filtros.")));
  $("#lista").replaceChildren(...nos);
  const paginas = Math.ceil(resultados.length / porPagina);
  $("#paginacao").hidden = paginas <= 1;
  $("#pagina-atual").textContent = `Página ${pagina + 1} de ${Math.max(1, paginas)}`;
  $("#anterior").disabled = pagina === 0;
  $("#proxima").disabled = pagina >= paginas - 1;
  $("#contagem").textContent = resultados.length
    ? `Mostrando ${inicio + 1}–${inicio + fatia.length} de ${resultados.length} alimentos. Abra um cartão para ver detalhes.`
    : "Nenhum resultado para estes filtros.";
}

async function filtrar() {
  const meu = ++pedido;
  try {
    const r = await api("/api/alimentos", {
      perfil: dados.perfil, testes: dados.testes, busca: $("#busca").value,
      cor: $("#cor").value, categoria: $("#categoria").value, so_posso: $("#so-posso").checked,
    });
    if (meu !== pedido) return;
    resultados = r.alimentos;
    pagina = 0;
    mostrarPagina();
  } catch (e) {
    if (meu === pedido) $("#contagem").textContent = e.message;
  }
}

$("#busca").addEventListener("input", () => { clearTimeout(espera); ++pedido; espera = setTimeout(filtrar, 250); });
for (const seletor of ["#cor", "#categoria", "#so-posso"]) $(seletor).addEventListener("change", filtrar);
$("#limpar").addEventListener("click", () => {
  $("#busca").value = ""; $("#cor").value = ""; $("#categoria").value = ""; $("#so-posso").checked = false;
  filtrar();
});
for (const [id, passo] of [["#anterior", -1], ["#proxima", 1]]) {
  $(id).addEventListener("click", () => {
    pagina = Math.max(0, Math.min(Math.ceil(resultados.length / porPagina) - 1, pagina + passo));
    mostrarPagina();
    $("#contagem").scrollIntoView({ block: "start", behavior: "smooth" });
  });
}
$("#analisar").addEventListener("click", async () => {
  const caixa = $("#resultado");
  try {
    const r = await api("/api/rotulo", { perfil: dados.perfil, texto: $("#rotulo").value });
    const nos = [];
    if (r.alergenos.length) nos.push(aviso("Alérgenos encontrados para o perfil: " + r.alergenos.join(", "), "vermelho"));
    if (r.fodmap.length) nos.push(aviso("Ingredientes a conferir: " + r.fodmap.join(", ")));
    if (!nos.length) nos.push(aviso("Nenhuma palavra da lista foi encontrada. Isso não garante que o produto seja seguro."));
    caixa.replaceChildren(...nos);
  } catch (e) { caixa.replaceChildren(aviso(e.message)); }
});
filtrar();
