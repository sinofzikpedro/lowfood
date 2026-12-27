"""Servidor do site. Para rodar no computador:  python app.py

O servidor NÃO guarda dados das pessoas. O perfil, o diário e os testes ficam no
navegador de cada uma. O navegador envia só o necessário para o Python calcular.
"""
import os

from flask import Flask, jsonify, render_template, request
from werkzeug.exceptions import HTTPException

import cardapio
import regras
from validacao import validar_perfil, validar_testes, validar_trocas

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 64 * 1024  # recusa envios grandes demais

ALIMENTOS = regras.carregar_alimentos()
CATEGORIAS = list(dict.fromkeys(a["categoria"] for a in ALIMENTOS))
CORES = {"V": "Baixo FODMAP", "A": "Porção pequena", "R": "Alto FODMAP", "N": "Sem dados"}
GRUPOS = {"F": "frutanos", "G": "GOS", "L": "lactose", "U": "frutose em excesso",
          "S": "sorbitol ou outro poliol", "M": "manitol"}


# ---------- Páginas ----------
@app.get("/")
def pagina_perfil():
    return render_template("perfil.html", pagina="perfil", condicoes=regras.CONDICOES,
                           alertas=regras.ALERTAS)


@app.get("/cardapio")
def pagina_cardapio():
    return render_template("cardapio.html", pagina="cardapio")


@app.get("/alimentos")
def pagina_alimentos():
    return render_template("alimentos.html", pagina="alimentos", categorias=CATEGORIAS,
                           cores=CORES, total=len(ALIMENTOS))


@app.get("/fases")
def pagina_fases():
    return render_template("fases.html", pagina="fases")


@app.get("/diario")
def pagina_diario():
    return render_template("diario.html", pagina="diario")


@app.get("/saude")
def saude():
    """A hospedagem usa este endereço para saber se o site está no ar."""
    return {"ok": True}


# ---------- API (o JavaScript chama estas rotas) ----------
def corpo():
    dados = request.get_json(silent=True)
    if not isinstance(dados, dict):
        raise ValueError("Envio inválido.")
    return dados


def perfil_opcional(dados):
    return validar_perfil(dados["perfil"]) if dados.get("perfil") else None


@app.post("/api/perfil")
def api_perfil():
    return jsonify(perfil=validar_perfil(corpo().get("perfil")))


@app.post("/api/cardapio")
def api_cardapio():
    dados = corpo()
    perfil = validar_perfil(dados.get("perfil"))
    bloqueio = regras.bloqueio(perfil)
    if bloqueio:
        return jsonify(bloqueio={"titulo": bloqueio[0], "texto": bloqueio[1]})

    trocas = validar_trocas(dados.get("trocas"))
    dia = dados.get("dia", 0)
    if not isinstance(dia, int) or not 0 <= dia <= 6:
        raise ValueError("Dia inválido.")

    plano = cardapio.montar_dia(dia, perfil, trocas)
    refeicoes = [{
        "nome": r["nome"],
        "numero": r["numero"],
        "pode_trocar": r["numero"] < 5,
        "itens": [{"nome": cardapio.nome_de(i["id"]), "medida": cardapio.medida(i)}
                  for i in r["itens"]],
    } for r in plano["refeicoes"]]

    return jsonify(
        bloqueio=None, avisos=regras.avisos(perfil), refeicoes=refeicoes,
        kcal=plano["kcal"], proteina=plano["proteina"],
        meta_kcal=plano["meta_kcal"], meta_proteina=plano["meta_proteina"],
        imc=round(regras.imc(perfil), 1),
        compras=cardapio.lista_de_compras(perfil, trocas),
    )


@app.post("/api/alimentos")
def api_alimentos():
    dados = corpo()
    perfil = perfil_opcional(dados)
    testes = validar_testes(dados.get("testes"))
    busca = regras.sem_acento(str(dados.get("busca", ""))[:80])
    cor, categoria = dados.get("cor"), dados.get("categoria")
    so_posso = dados.get("so_posso") is True
    esconder = regras.esconder_numeros(perfil)

    lista = []
    for a in ALIMENTOS:
        if busca and busca not in regras.sem_acento(a["nome"]):
            continue
        if cor and a["nivel"] != cor:
            continue
        if categoria and a["categoria"] != categoria:
            continue
        proibido, atencao = regras.motivos(a, perfil)
        tolera = regras.tolerado(a, testes)
        if so_posso and (proibido or atencao or not (a["nivel"] == "V" or tolera)):
            continue

        if proibido:
            selo, texto = "R", f"Não pode: {proibido[0]}"
        elif tolera:
            selo, texto = "V", "Você tolera"
        else:
            selo, texto = a["nivel"], CORES[a["nivel"]]
        lista.append({
            "nome": a["nome"], "categoria": a["categoria"], "selo": selo, "situacao": texto,
            "porcao": "" if esconder else a["porcao"],
            "fodmap": ", ".join(GRUPOS[g] for g in a["grupos"]),
            "para_voce": ", ".join(proibido + atencao),
            "atencao": bool(atencao) and not proibido,
            "observacao": a["observacao"],
        })
    return jsonify(alimentos=lista, total=len(ALIMENTOS))


@app.post("/api/rotulo")
def api_rotulo():
    dados = corpo()
    texto = str(dados.get("texto", "")).strip()
    if not texto:
        raise ValueError("Cole os ingredientes primeiro.")
    perfil = perfil_opcional(dados)
    fodmap, alergenos = regras.ler_rotulo(texto[:5000], perfil["condicoes"] if perfil else [])
    return jsonify(fodmap=fodmap, alergenos=alergenos)


@app.post("/api/fases")
def api_fases():
    perfil = validar_perfil(corpo().get("perfil"))
    bloqueio = regras.bloqueio(perfil)
    if bloqueio:
        return jsonify(bloqueio={"titulo": bloqueio[0], "texto": bloqueio[1]})
    testes = [{
        "id": codigo, "nome": nome, "alimento": alimento, "porcoes": porcoes,
        "retirado": any(c in perfil["condicoes"] for c in retira),
    } for codigo, nome, alimento, porcoes, retira in regras.TESTES]
    return jsonify(bloqueio=None, testes=testes)


# ---------- Erros e segurança ----------
@app.errorhandler(ValueError)
def erro_de_dados(erro):
    return jsonify(erro=str(erro)), 400


@app.errorhandler(HTTPException)
def erro_http(erro):
    if request.path.startswith("/api/"):
        return jsonify(erro="Não foi possível atender o pedido."), erro.code
    return render_template("erro.html", pagina="", codigo=erro.code), erro.code


@app.after_request
def cabecalhos(resposta):
    resposta.headers["Content-Security-Policy"] = (
        "default-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
    resposta.headers["X-Content-Type-Options"] = "nosniff"
    resposta.headers["Referrer-Policy"] = "no-referrer"
    if request.path.startswith("/api/"):
        resposta.headers["Cache-Control"] = "no-store"
    return resposta


if __name__ == "__main__":
    app.run(port=int(os.environ.get("PORT", 5000)))
