"""Diagnóstico da planta para a tela de inspeção: o que a folha mostra, como estão os tricomas e o que fazer.

Python puro (sem pygame), para dar para testar.
"""
from __future__ import annotations

from game.plant import LOW, SOAKED, Plant

LEAF_TEXT = {
    "saudavel": "Folhas firmes e verdes.",
    "sede": "Folhas murchas e caídas: falta água.",
    "encharcada": "Folhas pálidas e pesadas: água demais.",
    "acaro": "Pontinhos e teia fina nas folhas: ácaro.",        # pragas: game/pragas.py
    "fungo": "Pó branco por cima das folhas: fungo (oídio).",
    "mofo": "Miolo do bud cinza e mole: mofo.",
    "morta": "Planta seca. Não tem mais o que fazer.",
}

BUD_TEXT = {
    None: "Ainda sem flor. Os buds aparecem na floração.",
    "cedo": "Pistilos brancos, quase sem resina: começo da floração.",
    "transparente": "Tricomas transparentes: a resina tá começando. Ainda falta.",
    "leitoso": "Tricomas leitosos, bem brancos: tá quase. Espere virar âmbar.",
    "ambar": "Tricomas âmbar: ponto certo de colheita!",
}


def leaf_state(p: Plant) -> str:
    """O que a lupa mostra na folha. Prioridade: o problema mais grave primeiro."""
    if not p.alive:
        return "morta"
    if p.praga:
        return p.praga
    if p.water > SOAKED:
        return "encharcada"
    if p.water < LOW:
        return "sede"
    return "saudavel"


def bud_state(p: Plant) -> str | None:
    """Tricomas pela fase: cedo -> transparente -> leitoso (quase) -> âmbar (pronta). None antes da flor."""
    if p.stage == "pre_floracao":
        return "cedo"
    if p.stage == "floracao":
        return p.trichomes() or "cedo"
    return p.trichomes()


def advice(p: Plant) -> str:
    """Uma frase curta do que fazer agora."""
    leaf = leaf_state(p)
    if leaf == "morta":
        return "Tire a planta do vaso com a mão."
    if p.praga:
        return "Passe neem (Loja) antes que estrague."
    if p.harvestable:
        return "Pronta: colha com a tesoura de poda." if p.stage == "pronta" else "Passou do ponto: o efeito fica mais pesado. Colha."
    tips = {"encharcada": "Pare de regar até secar.", "sede": "Regue agora."}
    if leaf in tips:
        return tips[leaf]
    if p.water < 0.4:
        return "Logo vai precisar de água."
    if p.trichomes() == "transparente":
        return "Tricoma transparente: ainda falta."
    if p.trichomes() == "leitoso":
        return "Tricoma leitoso: quase! Durma, e ela amanhece âmbar."
    if p.stage in ("semente", "muda"):
        return "Mantenha a terra úmida e espere crescer."
    return "Está tudo bem. Só esperar."
