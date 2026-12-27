"""Monta o cardápio de um dia. A ideia:
1. escolhe um modelo de refeição; 2. troca o que a pessoa não pode comer;
3. calcula as porções de proteína e carboidrato; 4. ajusta o total do dia.
"""
import csv

from regras import PASTA, arredonda, metas, motivos


def carregar_ingredientes():
    ingredientes = {}
    with open(PASTA / "ingredientes.csv", encoding="utf-8-sig", newline="") as arquivo:
        for linha in csv.DictReader(arquivo, delimiter=";"):
            for coluna in ("kcal", "proteina"):
                linha[coluna] = float(linha[coluna])
            for coluna in ("minimo", "maximo"):
                linha[coluna] = int(linha[coluna])
            ingredientes[linha["id"]] = linha
    return ingredientes


INGREDIENTES = carregar_ingredientes()

# Papéis: cb/cl = carboidrato (café / almoço e jantar), pb/pl = proteína, ls = laticínio do
# lanche, fr = fruta, vg = verdura, lg = leguminosa, cs = acompanhamento, sn = castanha/pasta,
# dr = bebida, go = gordura
MODELOS = {
    "cafe": ["tapioca ovo mamao cafe", "pao_sg mussarela laranja cafe", "aveia leite_sl banana cha_g",
             "cuscuz ovo melao cafe", "pao_sg ovo kiwi cha_g", "aveia leite_sl morango cafe",
             "tapioca minas abacaxi cafe"],
    "lanche": ["mexerica nozes", "kiwi iog_sl", "biscarroz pasta_am", "banana amendoim",
               "pipoca laranja", "goiaba abobora_s", "morango iog_sl", "melao macadamia",
               "abacaxi abobora_s"],
    "almoco": ["arroz frango cenoura alface lentilha", "batata patinho vagem tomate",
               "arroz_int tilapia abobrinha couve", "quinoa lombo cabotia rucula",
               "polenta frango berinjela pepino", "arroz salmao chuchu agriao",
               "arroz mandioca patinho repolho tomate"],
    "jantar": ["batata ovo_pl espinafre cenoura", "mac atum tomate abobrinha",
               "arroz inhame frango chuchu vagem", "arroz tilapia brocolis cenoura",
               "mac patinho berinjela alface", "batata frango abobrinha cenoura",
               "quinoa salmao vagem pepino"],
}

# (nome, modelo, parte da energia do dia, parte da proteína do dia)
REFEICOES = [
    ("Café da manhã", "cafe", 0.22, 0.20), ("Lanche da manhã", "lanche", 0.10, 0.08),
    ("Almoço", "almoco", 0.31, 0.33), ("Lanche da tarde", "lanche", 0.11, 0.08),
    ("Jantar", "jantar", 0.26, 0.31),
]

# Refeições a mais para quem precisa de muita energia
EXTRAS = [
    ("Ceia", "banana aveia abobora_s"), ("Reforço da manhã", "biscarroz pasta_am kiwi"),
    ("Reforço da tarde", "tapioca ovo amendoim"), ("Reforço da noite", "pipoca macadamia mamao"),
]


def arredonda5(x):
    return arredonda(x / 5) * 5


def limita(valor, minimo, maximo):
    return min(maximo, max(minimo, valor))


def kcal_de(item):
    return INGREDIENTES[item["id"]]["kcal"] * item["g"] / 100


def proteina_de(item):
    return INGREDIENTES[item["id"]]["proteina"] * item["g"] / 100


def papel(item):
    return INGREDIENTES[item["id"]]["papel"]


def permitido(codigo, perfil):
    proibido, atencao = motivos(INGREDIENTES[codigo], perfil)
    return not proibido and not atencao


def escolher(codigo, perfil, giro, frutas_usadas):
    """Mantém o ingrediente se puder; senão pega outro com o mesmo papel."""
    funcao = INGREDIENTES[codigo]["papel"]
    if permitido(codigo, perfil) and not (funcao == "fr" and codigo in frutas_usadas):
        return codigo

    def opcoes(p):
        return [c for c, ing in INGREDIENTES.items()
                if ing["papel"] == p and permitido(c, perfil)
                and not (p == "fr" and c in frutas_usadas)]

    lista = opcoes(funcao)
    if not lista and funcao == "ls":
        lista = opcoes("sn")
    if not lista and funcao == "pl":
        lista = opcoes("lg")
    return lista[giro % len(lista)] if lista else None


def montar_dia(dia, perfil, trocas=None):
    """dia vai de 0 (segunda) a 6 (domingo)."""
    trocas = trocas or {}
    meta_kcal, meta_proteina = metas(perfil)
    frutas_usadas = set()
    refeicoes = []

    for numero, (nome, tipo, parte_kcal, parte_prot) in enumerate(REFEICOES):
        modelos = MODELOS[tipo]
        base = dia * 2 + (1 if numero == 3 else 0) if tipo == "lanche" else dia
        modelo = modelos[(base + trocas.get(f"{dia}-{numero}", 0)) % len(modelos)]

        itens = []
        for posicao, codigo in enumerate(modelo.split()):
            escolhido = escolher(codigo, perfil, dia + numero + posicao, frutas_usadas)
            if escolhido and all(i["id"] != escolhido for i in itens):
                itens.append({"id": escolhido, "g": INGREDIENTES[escolhido]["minimo"]})
                if INGREDIENTES[escolhido]["papel"] == "fr":
                    frutas_usadas.add(escolhido)

        if tipo in ("almoco", "jantar"):
            # vegetarianos e veganos ganham uma leguminosa na porção segura
            if perfil["dieta"] != "tudo" and not any(papel(i) == "lg" for i in itens):
                extra = escolher("lentilha" if numero == 2 else "grao", perfil, dia, frutas_usadas)
                if extra:
                    itens.append({"id": extra, "g": INGREDIENTES[extra]["minimo"]})
            itens.append({"id": "azeite", "g": 8})

        proteinas = [i for i in itens if papel(i) in ("pb", "pl")]
        carboidratos = [i for i in itens if papel(i) in ("cb", "cl")]
        for item in proteinas:
            ing = INGREDIENTES[item["id"]]
            resto = sum(proteina_de(i) for i in itens if i is not item and i not in carboidratos)
            gramas = (meta_proteina * parte_prot - resto) / ing["proteina"] * 100
            item["g"] = limita(arredonda5(gramas), ing["minimo"], ing["maximo"])
        for item in carboidratos:
            ing = INGREDIENTES[item["id"]]
            resto = sum(kcal_de(i) for i in itens if i is not item)
            gramas = (meta_kcal * parte_kcal - resto) / ing["kcal"] * 100
            item["g"] = limita(arredonda5(gramas), ing["minimo"], ing["maximo"])

        refeicoes.append({"nome": nome, "numero": numero, "itens": itens})

    ajustar_total(refeicoes, meta_kcal)
    acrescentar_extras(refeicoes, meta_kcal, dia, perfil, frutas_usadas)

    todos = [i for r in refeicoes for i in r["itens"]]
    return {
        "refeicoes": refeicoes,
        "kcal": arredonda(sum(kcal_de(i) for i in todos) / 10) * 10,
        "proteina": arredonda(sum(proteina_de(i) for i in todos)),
        "meta_kcal": meta_kcal,
        "meta_proteina": meta_proteina,
    }


def ajustar_total(refeicoes, meta_kcal):
    """Aumenta ou diminui aos poucos os carboidratos e depois o azeite."""
    todos = [i for r in refeicoes for i in r["itens"]]
    diferenca = meta_kcal - sum(kcal_de(i) for i in todos)
    carboidratos = [i for i in todos if papel(i) in ("cb", "cl")]
    azeites = [i for i in todos if i["id"] == "azeite"]

    for grupo, passo in ((carboidratos, 5), (azeites, 4)):
        mudou = True
        while abs(diferenca) > 50 and mudou:
            mudou = False
            direcao = 1 if diferenca > 0 else -1
            for item in grupo:
                ing = INGREDIENTES[item["id"]]
                novo = limita(item["g"] + direcao * passo, ing["minimo"], ing["maximo"])
                if novo != item["g"] and abs(diferenca) > 50:
                    diferenca -= ing["kcal"] * (novo - item["g"]) / 100
                    item["g"] = novo
                    mudou = True


def acrescentar_extras(refeicoes, meta_kcal, dia, perfil, frutas_usadas):
    def falta():
        return meta_kcal - sum(kcal_de(i) for r in refeicoes for i in r["itens"])

    for n, (nome, modelo) in enumerate(EXTRAS):
        if falta() <= 200:
            break
        itens, resta = [], falta()
        for codigo in modelo.split():
            if resta < 80:
                break
            escolhido = escolher(codigo, perfil, dia + n, frutas_usadas)
            if not escolhido or any(i["id"] == escolhido for i in itens):
                continue
            ing = INGREDIENTES[escolhido]
            gramas = ing["maximo"]
            if ing["papel"] in ("cb", "pb"):
                gramas = limita(arredonda5(resta / ing["kcal"] * 100), ing["minimo"], ing["maximo"])
            itens.append({"id": escolhido, "g": gramas})
            resta -= ing["kcal"] * gramas / 100
            if ing["papel"] == "fr":
                frutas_usadas.add(escolhido)
        if itens:
            refeicoes.append({"nome": nome, "numero": 5 + n, "itens": itens})


def nome_de(codigo):
    return INGREDIENTES[codigo]["nome"].replace(" (ml)", "")


def unidade_de(codigo):
    return "ml" if INGREDIENTES[codigo]["nome"].endswith("(ml)") else "g"


def medida(item):
    """Ex.: '2 ovos · 100 g'."""
    ing = INGREDIENTES[item["id"]]
    texto = f"{item['g']} {unidade_de(item['id'])}"
    if ing["peso_unidade"]:
        quantidade = max(0.5, arredonda(item["g"] / int(ing["peso_unidade"]) * 2) / 2)
        unidade = ing["unidade_plural"] if quantidade > 1 else ing["unidade"]
        texto = f"{quantidade:g}".replace(".", ",") + f" {unidade} · {texto}"
    return texto


def lista_de_compras(perfil, trocas=None):
    totais = {}
    for dia in range(7):
        for refeicao in montar_dia(dia, perfil, trocas)["refeicoes"]:
            for item in refeicao["itens"]:
                totais[item["id"]] = totais.get(item["id"], 0) + item["g"]

    linhas = []
    for codigo in sorted(totais, key=nome_de):
        gramas = totais[codigo]
        if codigo in ("ovo", "ovo_pl"):
            quantidade = f"{-(-gramas // 50)} unidades"
        else:
            quantidade = f"{gramas} {unidade_de(codigo)}"
        linhas.append(f"{nome_de(codigo)}: {quantidade}")
    return linhas
