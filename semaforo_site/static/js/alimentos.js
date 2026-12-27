"use strict";
let pedido = 0;
let espera;

async function filtrar() {
  const meu = ++pedido;
  let r;
  try {
    r = await api("/api/alimentos", {
      perfil: dados.perfil, testes: dados.testes, busca: $("#busca").value,
      cor: $("#cor").value, categoria: $("#categoria").value, so_posso: $("#so-posso").checked,
    });
  } catch (e) {
    $("#contagem").textContent = e.message;
    return;
  }
  if (meu !== pedido) return;

  $("#contagem").textContent = r.alimentos.length
    ? `${r.alimentos.length} de ${r.total} alimentos. Toque para ver detalhes.`
    : "Nada encontrado. Se for um produto de mercado, use o leitor de rótulo.";

  const nos = [];
  let categoria = "";
  for (const a of r.alimentos) {
    if (a.categoria !== categoria) {
      categoria = a.categoria;
      nos.push(el("h2", {}, categoria));
    }
    nos.push(el("details", { class: "alimento" },
      el("summary", {},
        el("span", {}, a.nome, a.atencao && " ", a.atencao && el("span", { class: "selo A" }, "atenção")),
        el("span", { class: "selo " + a.selo }, a.situacao)),
      a.porcao && el("p", {}, "Porção por refeição: " + a.porcao),
      a.fodmap && el("p", {}, "FODMAP: " + a.fodmap),
      a.selo === "N" && el("p", {}, "Sem dados confiáveis. Na eliminação, prefira não usar."),
      a.para_voce && el("p", {}, "Para você: " + a.para_voce),
      a.observacao && el("p", {}, a.observacao)));
  }
  $("#lista").replaceChildren(...nos);
}

$("#busca").addEventListener("input", () => { clearTimeout(espera); espera = setTimeout(filtrar, 250); });
for (const seletor of ["#cor", "#categoria", "#so-posso"]) $(seletor).addEventListener("change", filtrar);

$("#analisar").addEventListener("click", async () => {
  const caixa = $("#resultado");
  try {
    const r = await api("/api/rotulo", { perfil: dados.perfil, texto: $("#rotulo").value });
    const nos = [];
    if (r.alergenos.length) nos.push(aviso("Não consuma. Para o seu perfil: " + r.alergenos.join(", "), "vermelho"));
    if (r.fodmap.length) nos.push(aviso("Ingredientes que podem pesar: " + r.fodmap.join(", ")));
    if (!nos.length) nos.push(aviso("Não achei ingredientes de risco na minha lista. Isso não garante que o produto seja seguro: leia o rótulo inteiro e o aviso de alérgenos.", "verde"));
    caixa.replaceChildren(...nos);
  } catch (e) {
    caixa.replaceChildren(aviso(e.message));
  }
});

filtrar();
