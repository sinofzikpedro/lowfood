"""Confere tudo o que chega do navegador antes de o Python usar."""
import math

from regras import ALERTAS, CONDICOES, TESTES

IDS_DE_TESTE = {t[0] for t in TESTES}


def numero(valor, nome, minimo, maximo):
    if isinstance(valor, bool) or not isinstance(valor, (int, float)) or not math.isfinite(valor):
        raise ValueError(f"Preencha o campo {nome}.")
    if not minimo <= valor <= maximo:
        raise ValueError(f"{nome} deve ficar entre {minimo} e {maximo}.")
    return valor


def lista_de(valor, permitidos, nome):
    if not isinstance(valor, list) or any(v not in list(permitidos) for v in valor):
        raise ValueError(f"Valor inválido em {nome}.")
    return list(dict.fromkeys(valor))


def validar_perfil(p):
    if not isinstance(p, dict):
        raise ValueError("Preencha o perfil.")
    if p.get("sexo") not in ("F", "M"):
        raise ValueError("Escolha o sexo biológico.")
    if p.get("dieta") not in ("tudo", "vegetariano", "vegano"):
        raise ValueError("Escolha o tipo de alimentação.")
    atividade = p.get("atividade")
    if atividade not in (1.2, 1.375, 1.55, 1.725):
        raise ValueError("Escolha o nível de atividade.")
    outra = p.get("outra", "")
    if not isinstance(outra, str):
        raise ValueError("Texto inválido.")
    return {
        "sexo": p["sexo"],
        "idade": int(numero(p.get("idade"), "Idade", 2, 110)),
        "peso": float(numero(p.get("peso"), "Peso (kg)", 20, 300)),
        "altura": int(round(numero(p.get("altura"), "Altura (cm)", 80, 230))),
        "atividade": atividade,
        "dieta": p["dieta"],
        "condicoes": lista_de(p.get("condicoes", []), CONDICOES, "condições"),
        "alertas": lista_de(p.get("alertas", []), ALERTAS, "sinais de alerta"),
        "outra": outra.strip()[:200],
    }


def validar_testes(testes):
    if not isinstance(testes, dict):
        return {}
    return {k: v for k, v in testes.items() if k in IDS_DE_TESTE and v in ("ok", "meio", "nao")}


def validar_trocas(trocas):
    if not isinstance(trocas, dict):
        return {}
    return {k: v % 1000 for k, v in list(trocas.items())[:60]
            if isinstance(v, int) and not isinstance(v, bool) and v >= 0}
