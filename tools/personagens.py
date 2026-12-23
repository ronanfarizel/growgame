r"""O contexto padrão dos personagens: quem é cada um, a imagem que manda e o pedido pronto para o Gemini.

    .venv\Scripts\python tools\personagens.py fichas                       refaz docs/personagens/ (imagens e FICHAS.md)
    .venv\Scripts\python tools\personagens.py pedido <pasta> --quem ronnie:casa,marta --cena cena.txt [--quadros 4]
    .venv\Scripts\python tools\personagens.py conferir <prancha.png> <saida.png> --quem ronnie,marta --rostos "300,80,220;900,100,220"

`pedido` grava na pasta o pedido.txt e as imagens para anexar, na ordem. O traço fixo do personagem nunca se escreve à mão:
sai daqui. `conferir` põe a prancha ampliada ao lado da ficha, com a lista do que olhar e
cada rosto ampliado (`--rostos`: x,y,lado na prancha, um por rosto). Na prancha inteira a cabeça fica pequena e o erro passa.
A fonte é sempre o retrato do diálogo. Cena só entra como fonte depois de conferida contra ele: a ficha antiga do Ronnie saía
da cena da colheita, que tinha topete, e toda arte nova copiava o topete.
"""
import argparse
import os
import sys
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import pygame  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
PNG = RAIZ / "assets" / "png"
FICHAS = RAIZ / "docs" / "personagens"
FUNDO = (120, 125, 130)
LADO = 480

# imagens: (arquivo em assets/png, recorte ou None). A primeira é a que manda.
Q = (0, 0, 160, 224)            # primeiro quadro de um retrato animado
ELENCO = {
    "ronnie": {
        "nome": "Ronnie", "retratos": ("eu",),
        "imagens": [("retratos/eu_anim", Q), ("cenas/elevador", (160, 20, 290, 150)), ("cenas/onibus_0", (240, 20, 370, 150)),
                    ("player/idle_s_0", None), ("player/l_0", None)],
        "fixo": "homem de uns 30 anos, pele clara e lisa, sem rugas; cabelo castanho escuro RASPADO BAIXINHO com máquina: topo liso, baixo e "
                "arredondado, colado na cabeça, linha da testa reta, degradê nas laterais; barba castanha cheia e aparada, "
                "sobrancelhas grossas, olhos castanhos; braços fortes, sem tatuagem",
        "nunca": "topete, franja, cabelo penteado, fio espetado, volume na frente, rosto envelhecido, tatuagem, brinco",
        "roupas": {"casa": "regata preta lisa e calça preta",
                   "trabalho": "colete laranja com faixas refletivas claras por cima de camiseta cinza, calça escura, crachá sem texto",
                   "rua": "moletom preto de capuz e mochila preta"},
        "conferir": ["cabelo raspado, topo liso e arredondado, sem topete", "linha da testa reta e degradê na lateral",
                     "uns 30 anos, pele lisa", "barba cheia e aparada", "roupa certa para o lugar"],
    },
    "marta": {
        "nome": "Dona Marta", "retratos": ("vizinha",),
        "imagens": [("retratos/vizinha_anim", Q), ("cenas/vassoura_2", (190, 95, 400, 330))],
        "fixo": "senhora de uns 70 anos, baixinha e gordinha, rosto redondo e simpático; cabelo grisalho cacheado e volumoso na altura das "
                "orelhas; óculos de armação fina, brinco dourado pequeno; uma gata tricolor (branca, laranja e preta) dormindo em cima da cabeça",
        "nunca": "coque, cabelo liso, cabelo branco curto de homem, avental, a gata sumindo da cabeça ou trocando de cor",
        "roupas": {"casa": "blusa azul clara de manga curta com flores rosadas, saia cinza e chinelo marrom"},
        "conferir": ["cabelo grisalho cacheado e volumoso", "óculos finos inteiros", "gata tricolor dormindo na cabeça",
                     "blusa azul clara florida"],
    },
    "antonio": {
        "nome": "Antonio", "retratos": ("motoboy",),
        "imagens": [("retratos/motoboy_anim", Q)],
        "fixo": "rapaz de uns 25 anos, magro, pele morena; cabelo preto raspado com degradê e linha da testa reta; bigodinho ralo; "
                "óculos esportivos de armação prateada com lentes espelhadas coloridas, sempre no rosto",
        "nunca": "barba cheia, boné, capacete no rosto, óculos comuns, olhos aparecendo, marca ou texto na mochila",
        "roupas": {"entrega": "corta-vento branco com zíper e mochila de entrega vermelha e preta, sem marca"},
        "conferir": ["óculos espelhados coloridos no rosto", "cabelo raspado com degradê", "só um bigodinho ralo",
                     "corta-vento branco e mochila vermelha sem marca"],
    },
    "atravessador": {
        "nome": "Atravessador Sinistro", "retratos": ("atravessador",),
        "imagens": [("retratos/atravessador_anim", Q)],
        "fixo": "homem de uns 50 anos, rosto comprido e duro, maçãs marcadas; barba grisalha por fazer; sobrancelhas grossas e pretas; "
                "gorro cinza escuro de tricô com dobra, nunca tira",
        "nunca": "sorriso, barba comprida, cabelo aparecendo no topo, arma",
        "roupas": {"rua": "jaqueta de couro preta aberta sobre camiseta cinza escura"},
        "conferir": ["gorro cinza escuro de tricô", "barba grisalha por fazer", "jaqueta de couro preta", "cara fechada"],
    },
    "sindico": {
        "nome": "Síndico", "retratos": ("sindico",),
        "imagens": [("retratos/sindico_neutro", None), ("retratos/sindico_bravo", None)],
        "fixo": "homem de uns 65 anos, barrigudo; careca no topo com cabelo grisalho só nas laterais; bigode grisalho grosso; "
                "óculos pequenos na ponta do nariz; prancheta marrom e molho de chaves nas mãos",
        "nunca": "cabelo no topo, barba, terno, uniforme de polícia",
        "roupas": {"prédio": "camisa polo bege com caneta no bolso"},
        "conferir": ["careca no topo", "bigode grisalho, sem barba", "óculos na ponta do nariz", "polo bege, prancheta e chaves"],
    },
    "comprador": {
        "nome": "Comprador (o da porta)", "retratos": ("comprador",),
        "imagens": [("retratos/comprador_anim", Q)],
        "fixo": "homem de uns 30 anos, sorridente, barba castanha escura aparada; boné preto de aba reta; argola dourada na orelha e "
                "corrente dourada com pingente",
        "nunca": "escudo, marca ou número na camisa, boné virado, rosto igual ao do Ronnie",
        "roupas": {"rua": "camisa listrada na vertical em verde, branco e preto, sem escudo"},
        "conferir": ["boné preto de aba reta", "corrente e argola douradas", "listras verdes, brancas e pretas, sem escudo"],
    },
    "cachinhos": {
        "nome": "Cachinhos / Cabelo", "retratos": ("comprador_b",),
        "imagens": [("retratos/comprador_b_anim", Q)],
        "fixo": "pessoa de uns 25 anos, pele morena; cabelo castanho escuro cacheado preso num coque alto, com cachos soltos no rosto; "
                "argola dourada pequena",
        "nunca": "cabelo liso ou solto, óculos",
        "roupas": {"rua": "jaqueta jeans azul sobre camiseta creme"},
        "conferir": ["coque alto cacheado com cachos soltos", "jaqueta jeans e camiseta creme"],
    },
    "professor": {
        "nome": "Professor", "retratos": ("comprador_c",),
        "imagens": [("retratos/comprador_c_anim", Q)],
        "fixo": "homem de uns 60 anos, cabelo grisalho curto e penteado de lado; bigode grisalho grosso, sem barba; óculos retangulares finos",
        "nunca": "careca, barba, terno, ficar parecido com o Síndico",
        "roupas": {"rua": "camisa polo azul acinzentada"},
        "conferir": ["cabelo grisalho no topo (não é careca)", "óculos retangulares", "polo azul"],
    },
    "galego": {
        "nome": "Galego / Gringo / Biscoito", "retratos": ("comprador_d",),
        "imagens": [("retratos/comprador_d_anim", Q)],
        "fixo": "rapaz de uns 22 anos, pele clara, sem barba; cabelo loiro descolorido bem curto, laterais escuras em degradê; corrente prateada",
        "nunca": "barba, cabelo comprido, corrente dourada",
        "roupas": {"rua": "camiseta verde musgo larga"},
        "conferir": ["loiro curto com lateral escura", "sem barba", "corrente prateada", "camiseta verde musgo"],
    },
    "foguinho": {
        "nome": "Foguinho", "retratos": ("comprador_e",),
        "imagens": [("retratos/comprador_e_anim", Q)],
        "fixo": "pessoa de uns 22 anos, pele clara; cabelo ruivo escuro, curto e liso, com franja de lado; óculos redondos de armação fina",
        "nunca": "cabelo comprido, óculos quadrados, barba",
        "roupas": {"rua": "moletom mostarda de capuz"},
        "conferir": ["ruivo escuro curto com franja de lado", "óculos redondos", "moletom mostarda"],
    },
    "mingau": {
        "nome": "Mingau (gato)", "retratos": ("mingau",),
        "imagens": [("retratos/mingau_anim", (0, 0, 160, 224)), ("retratos/mingau_pego", None)],
        "fixo": "gato gordo, laranja rajado, com focinho, peito e barriga brancos e cara de poucos amigos",
        "nunca": "coleira, roupa, olhos arregalados de desenho",
        "roupas": {},
        "conferir": ["laranja rajado com peito branco", "gordo e emburrado"],
    },
}

ESTILO = ("Pixel art de verdade, de jogo 2D: contorno escuro duro de 1 pixel, cores chapadas em poucos tons, pixels quadrados visíveis e todos do "
          "mesmo tamanho. Sem suavização, sem degradê, sem textura de pintura, sem brilho de render 3D. Nenhum texto, logotipo ou marca.")


def imagem(nome: str, recorte) -> pygame.Surface:
    img = pygame.image.load(str(PNG / f"{nome}.png")).convert_alpha()
    if recorte:
        x, y, x2, y2 = recorte
        img = img.subsurface((x, y, x2 - x, y2 - y))
    return img.subsurface(img.get_bounding_rect()).copy()


def ficha(quem: str) -> pygame.Surface:
    """As imagens certas do personagem lado a lado, ampliadas em número inteiro (pixel quadrado)."""
    ims = [imagem(*i) for i in ELENCO[quem]["imagens"]]
    f = pygame.Surface((LADO * len(ims), LADO))
    f.fill(FUNDO)
    for i, im in enumerate(ims):
        z = max(1, min((LADO - 10) // im.get_width(), (LADO - 10) // im.get_height()))
        g = pygame.transform.scale(im, (im.get_width() * z, im.get_height() * z))
        f.blit(g, g.get_rect(midbottom=(i * LADO + LADO // 2, LADO - 5)))
    return f


def separa(txt: str) -> list[tuple[str, str]]:
    """"ronnie:casa,marta" -> [("ronnie", "casa"), ("marta", "casa")]. Uma roupa só dispensa dizer qual; duas ou mais, não."""
    r = []
    for item in txt.split(","):
        quem, _, roupa = item.strip().partition(":")
        if quem not in ELENCO:
            raise SystemExit(f"Personagem sem ficha: {quem}. Tem: {', '.join(ELENCO)}")
        roupas = ELENCO[quem]["roupas"]
        if not roupa and len(roupas) == 1:
            roupa = next(iter(roupas))
        if roupas and roupa not in roupas:
            raise SystemExit(f"Diga a roupa: {quem}:{'|'.join(roupas)}")
        r.append((quem, roupa))
    return r


def texto(quem: list[tuple[str, str]], cena: str, quadros: int = 4) -> str:
    p = [cena.strip(), "", "PERSONAGENS (não mude nada disto):"]
    for i, (q, roupa) in enumerate(quem, 1):
        e = ELENCO[q]
        p.append(f"- Imagem {i} = {e['nome']}. Serve só para a aparência: copie rosto, cabelo e proporção, não o fundo nem a pose. "
                 f"É {e['fixo']}." + (f" Nesta cena veste {e['roupas'][roupa]}." if roupa else "") + f" Nunca: {e['nunca']}.")
    if quadros > 1:
        p.append(f"- O personagem é o mesmo nos {quadros} quadros: mesmo cabelo, idade e roupa. Só mudam a expressão e o gesto.")
    return "\n".join([*p, "", "ESTILO: " + ESTILO, "O quinto de baixo de cada quadro fica livre, sem rosto nem objeto importante (ali vai a legenda).", ""])


def fichas_md() -> str:
    r = ["# Fichas dos personagens", "", "Gerado por `tools/personagens.py fichas`: mude lá, não aqui. É o que vai em todo pedido ao Gemini.", ""]
    for q, e in ELENCO.items():
        r += [f"## {e['nome']} (`{q}`)", "", f"![{e['nome']}]({q}.png)", "", f"- **Sempre:** {e['fixo']}.", f"- **Nunca:** {e['nunca']}."]
        r += [f"- **Roupa `{n}`:** {t}." for n, t in e["roupas"].items()]
        r += [f"- **Conferir:** {'; '.join(e['conferir'])}.", ""]
    return "\n".join(r)


def grava_fichas(pasta: Path = FICHAS) -> None:
    pasta.mkdir(parents=True, exist_ok=True)
    for q in ELENCO:
        pygame.image.save(ficha(q), str(pasta / f"{q}.png"))
    (pasta / "FICHAS.md").write_text(fichas_md(), encoding="utf-8", newline="\n")


def grava_pedido(pasta: Path, quem: list[tuple[str, str]], cena: str, quadros: int = 4) -> None:
    pasta.mkdir(parents=True, exist_ok=True)
    for i, (q, _) in enumerate(quem, 1):
        pygame.image.save(ficha(q), str(pasta / f"{i}_{q}.png"))
    (pasta / "pedido.txt").write_text(texto(quem, cena, quadros), encoding="utf-8", newline="\n")


def conferencia(prancha: pygame.Surface, quem: list[str], rostos: list[tuple[int, int, int]]) -> pygame.Surface:
    """A prancha em cima, a ficha e a lista de cada personagem no meio e os rostos ampliados embaixo."""
    w = 1440
    p = pygame.transform.scale(prancha, (w, w * prancha.get_height() // prancha.get_width()))
    base = p.get_height() + 260 * len(quem)
    f = pygame.Surface((w, base + 360 * ((len(rostos) + 3) // 4)))
    f.fill((30, 30, 36))
    f.blit(p, (0, 0))
    pygame.font.init()
    fonte = pygame.font.SysFont("arial", 22)
    for i, q in enumerate(quem):
        y = p.get_height() + 260 * i + 10
        im = ficha(q)
        im = pygame.transform.scale(im, (im.get_width() // 2, im.get_height() // 2)).subsurface((0, 0, min(im.get_width() // 2, 720), LADO // 2))
        f.blit(im, (0, y))
        for j, t in enumerate([ELENCO[q]["nome"].upper(), *("[  ] " + c for c in ELENCO[q]["conferir"])]):
            f.blit(fonte.render(t, True, (255, 230, 90) if j == 0 else (235, 235, 235)), (740, y + j * 34))
    for i, (x, y, lado) in enumerate(rostos):
        r = pygame.Rect(x, y, lado, lado).clamp(prancha.get_rect())
        f.blit(pygame.transform.scale(prancha.subsurface(r), (355, 355)), (i % 4 * 360, base + i // 4 * 360))
    return f


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="acao", required=True)
    sub.add_parser("fichas")
    a = sub.add_parser("pedido")
    a.add_argument("pasta", type=Path)
    a.add_argument("--quem", required=True)
    a.add_argument("--cena", type=Path, required=True, help="arquivo de texto só com o que acontece, o lugar e a luz")
    a.add_argument("--quadros", type=int, default=4)
    a = sub.add_parser("conferir")
    a.add_argument("prancha", type=Path)
    a.add_argument("saida", type=Path)
    a.add_argument("--quem", required=True)
    a.add_argument("--rostos", required=True, help="x,y,lado;x,y,lado... na prancha, um por rosto")
    o = ap.parse_args()
    pygame.display.set_mode((1, 1))
    if o.acao == "fichas":
        grava_fichas()
        print("ok:", FICHAS)
    elif o.acao == "pedido":
        grava_pedido(o.pasta, separa(o.quem), o.cena.read_text(encoding="utf-8"), o.quadros)
        print("ok:", o.pasta)
    else:
        nomes = [i.strip().partition(":")[0] for i in o.quem.split(",")]
        if falta := [n for n in nomes if n not in ELENCO]:
            raise SystemExit(f"Personagem sem ficha: {', '.join(falta)}")
        pygame.image.save(conferencia(pygame.image.load(str(o.prancha)), nomes, [tuple(map(int, r.split(","))) for r in o.rostos.split(";")]), str(o.saida))
        print("ok:", o.saida)


if __name__ == "__main__":
    sys.exit(main())
