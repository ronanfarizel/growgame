

def test_mensagem_chega_sem_abrir_a_conversa():
    """No quarto, na área de trabalho ou na lista: ninguém espera o clique (Ronan, 22/12)."""
    from game import contatos
    from game.pc import PCScene
    from main import Game
    g = Game(headless=True)
    gs = g.scenes[0]
    w = gs.world
    contatos.show(w, "vitin"), contatos.show(w, "antonio")
    lidas = {c: len(w.contatos[c]["chat"]) for c in ("vitin", "antonio")}
    for c in lidas:
        w.contatos[c]["lido"] = lidas[c]
        contatos.ele(w, c, "Opa.", "Tá aí?")
    assert contatos.unread(w, "vitin") == 0                    # ainda digitando: não conta como mensagem
    for _ in range(60 * 2):
        g.step([], 1 / 60)                                     # com o PC desligado
    assert contatos.unread(w, "vitin") == contatos.unread(w, "antonio") == 1
    pc = PCScene(g, gs)
    g.push(pc)
    for _ in range(60 * 4):
        g.step([], 1 / 60)                                     # na área de trabalho, nenhuma conversa aberta
    assert pc.detail is None and contatos.unread(w, "vitin") == contatos.unread(w, "antonio") == 2
