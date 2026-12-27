"use strict";
// Funções usadas por todas as páginas.

const CHAVE = "semaforo_fodmap";
const $ = (seletor) => document.querySelector(seletor);

function dadosVazios() {
  return { perfil: null, trocas: {}, inicio: "", testes: {}, diario: {} };
}

function carregar() {
  try { return { ...dadosVazios(), ...JSON.parse(localStorage.getItem(CHAVE)) }; }
  catch (e) { return dadosVazios(); }
}

const dados = carregar();

function salvar() {
  try { localStorage.setItem(CHAVE, JSON.stringify(dados)); return true; }
  catch (e) { return false; } // navegador em modo privado ou sem espaço
}

// Cria um elemento. O texto entra como texto puro, nunca como HTML (mais seguro).
function el(tag, atributos = {}, ...filhos) {
  const elemento = document.createElement(tag);
  for (const [nome, valor] of Object.entries(atributos)) {
    if (nome.startsWith("on")) elemento.addEventListener(nome.slice(2), valor);
    else elemento.setAttribute(nome, valor);
  }
  elemento.append(...filhos.filter((f) => f !== null && f !== false && f !== ""));
  return elemento;
}

// Chama o Python e devolve a resposta.
async function api(rota, corpo) {
  let resposta;
  try {
    resposta = await fetch(rota, {
      method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(corpo),
    });
  } catch (e) {
    throw new Error("Sem conexão com o servidor. Tente de novo.");
  }
  const json = await resposta.json().catch(() => ({}));
  if (!resposta.ok) throw new Error(json.erro || "O servidor não respondeu. Tente de novo.");
  return json;
}

function aviso(texto, cor = "") {
  return el("p", { class: "aviso " + cor }, texto);
}

function baixarArquivo(nome, conteudo, tipo) {
  const link = el("a", { href: URL.createObjectURL(new Blob([conteudo], { type: tipo })), download: nome });
  document.body.append(link);
  link.click();
  setTimeout(() => { URL.revokeObjectURL(link.href); link.remove(); }, 1000);
}

// Data de hoje no fuso da pessoa, no formato AAAA-MM-DD.
function hoje() {
  const d = new Date();
  return new Date(d - d.getTimezoneOffset() * 60000).toISOString().slice(0, 10);
}

const dataBR = (iso) => iso.split("-").reverse().join("/");

// Mostra um bloqueio de saúde ou o pedido para preencher o perfil.
function mostrarBloqueio(caixa, bloqueio) {
  caixa.replaceChildren(el("div", { class: "aviso vermelho" },
    el("h3", {}, bloqueio.titulo), el("p", {}, bloqueio.texto)));
}

function pedirPerfil(caixa) {
  caixa.replaceChildren(el("div", { class: "cartao" },
    el("p", {}, "Primeiro preencha seu perfil."), el("a", { href: "/" }, "Ir para o perfil")));
}
