"""Dinheiro escrito de um jeito só no jogo inteiro: "$ 70", "$ 4.400", "-$ 4.245", "+$ 1.267"."""


def numero(v: float) -> str:
    """Só o número, sem centavos: 4400 -> "4.400"."""
    return f"{round(v):,}".replace(",", ".")


def grana(v: float, centavos: bool = False) -> str:
    """centavos: mostra os que houver (a fatura no Banco); valor redondo fica sem."""
    cheio = not centavos or abs(v - round(v)) < 0.005
    txt = numero(abs(v)) if cheio else f"{abs(v):,.2f}".translate(str.maketrans(",.", ".,"))
    return f"{'-' if v < 0 and txt != '0' else ''}$ {txt}"
