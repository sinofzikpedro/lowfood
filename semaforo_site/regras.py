"""Regras de saúde: o que cada pessoa não pode comer e quando não montar cardápio."""
import csv
import math
import re
import unicodedata
from pathlib import Path

PASTA = Path(__file__).parent / "dados"

CONDICOES = {
    "sii": "SII (intestino irritável) diagnosticada", "sibo": "SIBO", "dii": "Crohn ou retocolite",
    "celiaca": "Doença celíaca", "trigo": "Alergia a trigo", "lactose": "Intolerância à lactose",
    "aplv": "Alergia à proteína do leite", "ovo": "Alergia a ovo", "peixe": "Alergia a peixe",
    "frutosmar": "Alergia a frutos do mar", "amendoim": "Alergia a amendoim",
    "castanhas": "Alergia a castanhas", "soja": "Alergia a soja", "gergelim": "Alergia a gergelim",
    "diabetes": "Diabetes ou pré-diabetes", "pressao": "Pressão alta",
    "colesterol": "Colesterol ou triglicérides altos", "refluxo": "Refluxo ou gastrite",
    "renal": "Doença renal", "ta": "Transtorno alimentar (atual ou passado)",
    "gravida": "Gravidez ou amamentação",
}

ALERTAS = {
    "peso": "Perdi peso sem querer", "sangue": "Sangue nas fezes ou fezes pretas", "anemia": "Anemia",
    "febre": "Febre com sintomas intestinais", "noite": "Dor ou diarreia que me acorda à noite",
    "idade": "Sintomas começaram depois dos 50 anos",
    "familia": "Família com câncer de intestino, celíaca, Crohn ou retocolite",
}

# (condição, marca do alimento, motivo mostrado)
PROIBIDO = [
    ("celiaca", "G", "tem glúten"), ("trigo", "W", "tem trigo"), ("aplv", "D", "tem leite"),
    ("ovo", "E", "tem ovo"), ("peixe", "P", "tem peixe"), ("frutosmar", "C", "tem frutos do mar"),
    ("amendoim", "A", "tem amendoim"), ("castanhas", "N", "tem castanhas"), ("soja", "S", "tem soja"),
    ("gergelim", "Z", "tem gergelim"),
]
ATENCAO = [
    ("diabetes", "q", "muito açúcar"), ("pressao", "h", "muito sódio"),
    ("colesterol", "t", "muita gordura"), ("refluxo", "r", "pode piorar o refluxo"),
]


def arredonda(x):
    """Arredonda 0,5 sempre para cima (o round do Python não faz isso)."""
    return math.floor(x + 0.5)


def carregar_alimentos():
    with open(PASTA / "alimentos.csv", encoding="utf-8-sig", newline="") as arquivo:
        return list(csv.DictReader(arquivo, delimiter=";"))


def motivos(alimento, perfil):
    """Devolve duas listas: motivos para proibir e motivos para ter atenção."""
    proibido, atencao = [], []
    if not perfil:
        return proibido, atencao
    condicoes, marcas = perfil["condicoes"], alimento["marcas"]

    for condicao, marca, texto in PROIBIDO:
        if condicao in condicoes and marca in marcas:
            proibido.append(texto)
    if "lactose" in condicoes and "L" in alimento.get("grupos", ""):
        proibido.append("tem lactose")

    # m = carne, P = peixe, C = crustáceo, D = leite, E = ovo, o = outro de origem animal
    if perfil["dieta"] != "tudo" and any(m in marcas for m in "mPC"):
        proibido.append("não é vegetariano")
    elif perfil["dieta"] == "vegano" and any(m in marcas for m in "DEo"):
        proibido.append("não é vegano")

    for condicao, marca, texto in ATENCAO:
        if condicao in condicoes and marca in marcas:
            atencao.append(texto)
    return proibido, atencao


def imc(perfil):
    return perfil["peso"] / (perfil["altura"] / 100) ** 2


def esconder_numeros(perfil):
    """Não mostrar porções para transtorno alimentar e menores de 18 anos."""
    return bool(perfil) and ("ta" in perfil["condicoes"] or perfil["idade"] < 18)


def bloqueio(perfil):
    """Devolve (título, texto) se o app NÃO deve montar cardápio. Senão, None."""
    condicoes = perfil["condicoes"]
    if "ta" in condicoes:
        return ("Cardápio desativado", "Dietas restritivas podem piorar um transtorno alimentar. "
                "Por isso o app não monta cardápio nem mostra porções. Converse com o médico ou "
                "nutricionista que acompanha você antes de mudar a alimentação.")
    if perfil["idade"] < 18:
        return ("É preciso acompanhamento", "Para menores de 18 anos, a dieta low FODMAP só deve ser "
                "feita com médico e nutricionista, por causa do crescimento.")
    if "gravida" in condicoes:
        return ("É preciso acompanhamento", "Na gravidez e na amamentação, fale com seu obstetra e um "
                "nutricionista antes de restringir alimentos.")
    if "renal" in condicoes:
        return ("É preciso nutricionista", "Doença renal exige controle de proteína, potássio e fósforo "
                "que este app não calcula. Não coma carambola.")
    if imc(perfil) < 18.5:
        return ("Procure um nutricionista", "Seu peso está abaixo do recomendado para sua altura. "
                "Restringir alimentos agora pode fazer mal.")
    if perfil["alertas"]:
        return ("Vá ao médico antes", "Você marcou sinais de alerta que precisam ser investigados antes "
                "de qualquer dieta. Marque uma consulta nos próximos dias. Sangue em quantidade, fezes "
                "pretas com tontura ou dor forte pedem pronto-socorro.")
    return None


def avisos(perfil):
    c, lista = perfil["condicoes"], []
    if not any(x in c for x in ("sii", "sibo", "dii")):
        lista.append("A low FODMAP é indicada para quem tem SII diagnosticada por médico. Faça a "
                     "avaliação antes, inclusive o exame de doença celíaca, que precisa ser feito "
                     "enquanto você ainda come trigo.")
    if "dii" in c:
        lista.append("Em Crohn ou retocolite, só use na fase sem crise e com seu gastroenterologista.")
    if "sibo" in c:
        lista.append("No SIBO a dieta pode aliviar sintomas, mas não substitui o tratamento médico.")
    if "diabetes" in c:
        lista.append("O cardápio não conta carboidratos para insulina. Se usa insulina ou remédio que "
                     "baixa a glicose, confirme com seu médico antes de mudar a alimentação.")
    if any(condicao in c for condicao, _, _ in PROIBIDO):
        lista.append("Alergia e doença celíaca: confira sempre o aviso de alérgenos no rótulo e o risco "
                     "de contaminação.")
    if perfil["idade"] >= 65:
        lista.append("Acima de 65 anos, faça com acompanhamento para não perder peso e massa muscular.")
    if perfil["outra"]:
        lista.append(f'O app não leva em conta "{perfil["outra"]}". Mostre o cardápio a um profissional.')
    return lista


def metas(perfil):
    """Energia (fórmula de Mifflin-St Jeor) e proteína para MANTER o peso."""
    basal = 10 * perfil["peso"] + 6.25 * perfil["altura"] - 5 * perfil["idade"]
    basal += 5 if perfil["sexo"] == "M" else -161
    kcal = max(1400, arredonda(basal * perfil["atividade"] / 50) * 50)

    peso_referencia = min(perfil["peso"], 27 * (perfil["altura"] / 100) ** 2)
    por_quilo = 1.3 if perfil["sexo"] == "M" or perfil["atividade"] > 1.5 else 1.2
    return kcal, arredonda(peso_referencia * por_quilo)


# ---------- Reintrodução ----------
# (id, nome, alimento do teste, porções dos dias 1 a 3, condições que retiram o teste)
TESTES = [
    ("lactose", "Lactose", "Leite comum", ["60 ml", "125 ml", "250 ml"], ["aplv"]),
    ("frutose", "Frutose", "Manga", ["35 g", "70 g", "140 g"], []),
    ("sorbitol", "Sorbitol", "Amora", ["2 unidades", "5 unidades", "10 unidades"], []),
    ("manitol", "Manitol", "Couve-flor", ["1/4 de xícara", "1/2 xícara", "1 xícara"], []),
    ("gos", "GOS", "Grão-de-bico em lata", ["1/2 xícara", "3/4 de xícara", "1 xícara"], []),
    ("trigo", "Frutanos do trigo", "Pão de trigo", ["1 fatia", "2 fatias", "3 fatias"], ["celiaca", "trigo"]),
    ("cebola", "Frutanos da cebola", "Cebola", ["1 col. sopa", "1 1/2 col. sopa", "2 col. sopa"], []),
    ("alho", "Frutanos do alho", "Alho", ["1/4 de dente", "1/2 dente", "1 dente"], []),
]
TESTE_DO_GRUPO = {"G": "gos", "L": "lactose", "U": "frutose", "S": "sorbitol", "M": "manitol"}


def tolerado(alimento, testes):
    """True se a pessoa passou nos testes de todos os FODMAPs deste alimento."""
    if alimento["nivel"] == "V" or not alimento["grupos"]:
        return False

    def passou(nome_teste):
        return testes.get(nome_teste) == "ok"

    for grupo in alimento["grupos"]:
        if grupo != "F":
            if not passou(TESTE_DO_GRUPO[grupo]):
                return False
        elif alimento["nome"].startswith("Alho"):
            if not passou("alho"):
                return False
        elif alimento["nome"].startswith("Cebol"):
            if not passou("cebola"):
                return False
        elif "W" in alimento["marcas"]:
            if not passou("trigo"):
                return False
        elif not (passou("alho") and passou("cebola") and passou("trigo")):
            return False
    return True


# ---------- Leitor de rótulo ----------
RISCO = [
    (r"cebola", "Cebola"), (r"alho(?![- ]poro)", "Alho"), (r"alho[- ]poro", "Alho-poró"),
    (r"inulina|chicoria|oligofrutose|frutooligossacarideos?|fos", "Inulina ou FOS"),
    (r"frutose|agave", "Frutose ou agave"), (r"mel", "Mel"),
    (r"sorbitol|manitol|xilitol|maltitol|isomalte?|lactitol", "Poliol (adoçante)"),
    (r"lactose|leite em po|soro de leite|leite condensado", "Lactose"),
    (r"trigo|centeio|cevada", "Trigo, centeio ou cevada (pesam se forem ingrediente principal)"),
    (r"(suco|polpa|concentrado) de (maca|pera|manga)", "Fruta alta em FODMAP"),
    (r"farinha de soja", "Farinha de soja"),
]
ALERGENOS = [
    ("celiaca", r"trigo|centeio|cevada|malte|aveia|espelta|contem gluten", "Glúten"),
    ("trigo", r"trigo|espelta|semola", "Trigo"),
    ("aplv", r"leite|lactose|soro|caseina|caseinato|manteiga|queijo|whey", "Leite"),
    ("ovo", r"ovos?|albumina", "Ovo"), ("peixe", r"peixes?|atum|anchova", "Peixe"),
    ("frutosmar", r"camarao|crustaceos?|moluscos?", "Frutos do mar"),
    ("amendoim", r"amendoim", "Amendoim"),
    ("castanhas", r"castanhas?|amendoas?|nozes|noz|avela|pistache|macadamia|peca", "Castanhas"),
    ("soja", r"soja", "Soja"), ("gergelim", r"gergelim|tahine", "Gergelim"),
]


def sem_acento(texto):
    separado = unicodedata.normalize("NFD", texto)
    return "".join(c for c in separado if not unicodedata.combining(c)).lower()


def ler_rotulo(texto, condicoes):
    """Devolve (ingredientes com FODMAP, alérgenos importantes para a pessoa)."""
    t = sem_acento(texto)
    t = re.sub(r"(nao contem|sem|zero|0%) (de )?(gluten|lactose|leite|acucar)", " ", t)
    t = re.sub(r"leite de (coco|amendoas?|arroz)|manteiga de cacau", " ", t)

    def achou(padrao):
        return re.search(rf"\b({padrao})\b", t) is not None

    fodmap = [nome for padrao, nome in RISCO if achou(padrao)]
    alergenos = [nome for cond, padrao, nome in ALERGENOS if cond in condicoes and achou(padrao)]
    return fodmap, alergenos
