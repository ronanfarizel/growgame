"""Diagnóstico da planta para a tela de inspeção: o que a folha mostra, como estão os tricomas e o que fazer.

Python puro (sem pygame), para dar para testar.
"""
from __future__ import annotations

from game.plant import LOW, SOAKED, NUTRIENT_USE, Plant

LEAF_TEXT = {
    "saudavel": "Folhas firmes e verdes.",
    "fome": "Folhas de baixo amarelando: falta nutriente.",
    "sede": "Folhas murchas e caídas: falta água.",
    "queimada": "Pontas queimadas: adubo demais.",
    "encharcada": "Folhas pálidas e pesadas: água demais.",
    "acaro": "Pontinhos e teia fina nas folhas: ácaro.",        # pragas: arte pronta, mecânica ainda não
    "fungo": "Pó branco por cima das folhas: fungo (oídio).",
    "mofo": "Miolo do bud cinza e mole: mofo.",
    "morta": "Planta seca. Não tem mais o que fazer.",
}

BUD_TEXT = {
    None: "Ainda sem flor. Os buds aparecem na floração.",
    "cedo": "Pistilos brancos, quase sem resina: começo da floração.",
    "transparente": "Tricomas transparentes: dá pra colher cedo, mas rende menos e perde 1 cor.",
    "leitoso": "Tricomas leitosos: ponto certo de colheita!",
    "ambar": "Tricomas âmbar: passou do ponto. Efeito pesado (a Dona Marta gosta), mas rende menos.",
}


def leaf_state(p: Plant) -> str:
    """O que a lupa mostra na folha. Prioridade: o problema mais grave primeiro."""
    if not p.alive:
        return "morta"
    if p.water > SOAKED:
        return "encharcada"
    if p.nutrients > SOAKED:
        return "queimada"
    if p.water < LOW:
        return "sede"
    if p.nutrients < LOW and p.stage in NUTRIENT_USE:
        return "fome"
    return "saudavel"


def bud_state(p: Plant) -> str | None:
    """Tricomas pela fase: cedo -> transparente -> leitoso (no ponto) -> âmbar (passou). None antes da flor."""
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
    if p.harvestable:
        return "Colha agora (com tesoura não perde qualidade)." if p.stage == "pronta" else "Colha já, antes que perca mais."
    tips = {"encharcada": "Pare de regar até secar.", "queimada": "Pare o adubo por um tempo.",
            "sede": "Regue agora.", "fome": "Adube agora."}
    if leaf in tips:
        return tips[leaf]
    if p.water < 0.4:
        return "Logo vai precisar de água."
    if p.early_ok:
        return "Espere ficar leitoso: colher agora rende menos."
    if p.stage == "vegetativo" and p.progress() >= 1:
        return "Pronta para florar: troque o timer para 12/12."
    if p.stage in ("semente", "muda"):
        return "Mantenha a terra úmida e espere crescer."
    return "Está tudo bem. Só esperar."
