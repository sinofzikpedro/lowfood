"""Testes das regras e das rotas. Rode:  python testes.py  (depois de qualquer mudança)."""
import unittest

import cardapio
import regras
from app import app


def perfil(**mudancas):
    base = {"sexo": "F", "idade": 30, "peso": 62.0, "altura": 165, "atividade": 1.375,
            "dieta": "tudo", "condicoes": ["sii"], "alertas": [], "outra": ""}
    return {**base, **mudancas}


class Regras(unittest.TestCase):
    def test_cardapio_nunca_tem_alimento_proibido(self):
        conjuntos = [[], ["celiaca"], ["aplv"], ["ovo"], ["diabetes"], ["refluxo"], ["soja"],
                     ["amendoim", "castanhas"], ["peixe", "frutosmar"],
                     ["celiaca", "aplv", "ovo", "soja", "refluxo", "diabetes"]]
        for dieta in ("tudo", "vegetariano", "vegano"):
            for extras in conjuntos:
                p = perfil(dieta=dieta, condicoes=["sii"] + extras)
                for dia in range(7):
                    for refeicao in cardapio.montar_dia(dia, p)["refeicoes"]:
                        for item in refeicao["itens"]:
                            self.assertTrue(cardapio.permitido(item["id"], p), (dieta, extras, item["id"]))

    def test_bloqueios(self):
        for condicao in ("ta", "renal", "gravida"):
            self.assertTrue(regras.bloqueio(perfil(condicoes=[condicao])))
        for p in (perfil(idade=16), perfil(peso=45.0, altura=175), perfil(alertas=["sangue"])):
            self.assertTrue(regras.bloqueio(p))
        self.assertIsNone(regras.bloqueio(perfil()))


class Site(unittest.TestCase):
    def setUp(self):
        self.site = app.test_client()

    def post(self, rota, corpo):
        return self.site.post(rota, json=corpo)

    def test_paginas(self):
        for rota in ("/", "/cardapio", "/alimentos", "/fases", "/diario", "/saude",
                     "/static/estilo.css", "/static/js/comum.js"):
            with self.site.get(rota) as resposta:
                self.assertEqual(resposta.status_code, 200, rota)
        self.assertEqual(self.site.get("/nao-existe").status_code, 404)

    def test_cardapio(self):
        r = self.post("/api/cardapio", {"perfil": perfil(), "dia": 0, "trocas": {}}).get_json()
        self.assertIsNone(r["bloqueio"])
        self.assertGreaterEqual(len(r["refeicoes"]), 5)
        self.assertTrue(r["compras"])

    def test_cardapio_bloqueado_nao_mostra_numeros(self):
        r = self.post("/api/cardapio", {"perfil": perfil(condicoes=["ta"]), "dia": 0}).get_json()
        self.assertEqual(list(r), ["bloqueio"])
        lista = self.post("/api/alimentos", {"perfil": perfil(condicoes=["ta"])}).get_json()
        self.assertTrue(all(a["porcao"] == "" for a in lista["alimentos"]))

    def test_dados_errados_sao_recusados(self):
        ruins = [{}, {"perfil": perfil(peso=5)}, {"perfil": perfil(idade="30")},
                 {"perfil": perfil(condicoes=["xyz"])}, {"perfil": perfil(condicoes=[{}])},
                 {"perfil": perfil(), "dia": 9}]
        for corpo in ruins:
            self.assertEqual(self.post("/api/cardapio", corpo).status_code, 400, corpo)
        self.assertEqual(self.site.post("/api/cardapio", data="abc").status_code, 400)
        self.assertEqual(self.post("/api/rotulo", {"texto": "a" * 70000}).status_code, 413)

    def test_alimentos(self):
        r = self.post("/api/alimentos", {"busca": "pao"}).get_json()
        self.assertTrue(any("Pão" in a["nome"] for a in r["alimentos"]))
        r = self.post("/api/alimentos", {"perfil": perfil(condicoes=["celiaca"]), "so_posso": True}).get_json()
        self.assertFalse(any("espelta" in a["nome"] for a in r["alimentos"]))

    def test_leitor_de_rotulo(self):
        texto = "Farinha de arroz, leite de coco, sem lactose, cebola em pó, sorbitol. PODE CONTER LEITE."
        r = self.post("/api/rotulo", {"perfil": perfil(condicoes=["aplv"]), "texto": texto}).get_json()
        self.assertEqual(r["fodmap"], ["Cebola", "Poliol (adoçante)"])
        self.assertEqual(r["alergenos"], ["Leite"])

    def test_fases(self):
        r = self.post("/api/fases", {"perfil": perfil(condicoes=["celiaca"])}).get_json()
        self.assertTrue(next(t for t in r["testes"] if t["id"] == "trigo")["retirado"])


if __name__ == "__main__":
    unittest.main()
