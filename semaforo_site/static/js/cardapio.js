"use strict";
const DIAS = ["Seg", "Ter", "Qua", "Qui", "Sex", "Sáb", "Dom"];
let dia = (new Date().getDay() + 6) % 7;
let compras = [];
let pedido = 0; // evita que uma resposta antiga apague uma nova

async function mostrar() {
  const mensagem = $("#mensagem");
  if (!dados.perfil) return pedirPerfil(mensagem);
  const meu = ++pedido;
  if ($("#plano").hidden) mensagem.textContent = "Montando o cardápio…";
  let r;
  try {
    r = await api("/api/cardapio", { perfil: dados.perfil, trocas: dados.trocas, dia });
  } catch (e) {
    $("#plano").hidden = true;
    return mensagem.replaceChildren(aviso(e.message, "vermelho"),
      el("button", { type: "button", onclick: mostrar }, "Tentar de novo"));
  }
  if (meu !== pedido) return;
  if (r.bloqueio) return mostrarBloqueio(mensagem, r.bloqueio);
  mensagem.replaceChildren();
  $("#plano").hidden = false;

  $("#metas").textContent = `Meta para manter o peso: ${r.meta_kcal} kcal e ${r.meta_proteina} g de proteína por dia. ` +
    `IMC ${String(r.imc).replace(".", ",")}. Valores aproximados.`;
  const avisos = r.avisos.map((t) => aviso(t));
  if (r.proteina < r.meta_proteina * 0.8) avisos.push(aviso("Com suas restrições, a proteína deste dia ficou abaixo da meta. Fale com um nutricionista."));
  if (r.kcal < r.meta_kcal * 0.9) avisos.push(aviso("As porções seguras não chegaram à sua meta de energia. Fale com um nutricionista."));
  $("#avisos").replaceChildren(...avisos);
  $("#dias").replaceChildren(...DIAS.map((nome, i) => el("button",
    { type: "button", "aria-pressed": String(i === dia), onclick: () => { dia = i; mostrar(); } }, nome)));
  $("#total").textContent = `${r.kcal} kcal · ${r.proteina} g de proteína`;

  $("#refeicoes").replaceChildren(...r.refeicoes.map((ref) => el("section", { class: "cartao" },
    el("div", { class: "linha entre" }, el("h3", {}, ref.nome),
      ref.pode_trocar && el("button", { type: "button", onclick: () => trocar(ref.numero) }, "Trocar")),
    el("ul", { class: "itens" }, ...ref.itens.map((i) => el("li", {}, el("span", {}, i.nome), el("span", {}, i.medida.replace(/ (g|ml)$/, "\u00a0$1"))))))));

  compras = r.compras;
  $("#compras").replaceChildren(...compras.map((linha) => el("li", {}, linha)));
}

function trocar(numero) {
  const chave = `${dia}-${numero}`;
  dados.trocas[chave] = (dados.trocas[chave] || 0) + 1;
  salvar();
  mostrar();
}

$("#copiar").addEventListener("click", async (evento) => {
  try {
    await navigator.clipboard.writeText(compras.join("\n"));
    evento.target.textContent = "Copiado";
  } catch (e) {
    evento.target.textContent = "Não foi possível copiar. Use Baixar lista.";
  }
});
$("#baixar-lista").addEventListener("click", () => baixarArquivo("compras.txt", compras.join("\n"), "text/plain"));

mostrar();
