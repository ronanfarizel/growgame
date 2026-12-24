"""Especificação da arte: todo PNG que o jogo lê, com o tamanho exato.

Fonte única para o conferidor (tools/checar_arte.py), para os testes e para os briefings.
Arquivo fora desta lista não é lido pelo jogo (o conferidor avisa).
"""
from __future__ import annotations

import re

SITE = ["green_crack", "green_poison", "white_widow", "og_kush", "sour_diesel", "purple_haze", "colombian_gold", "santa_marta"]
GENS = ["prensado", "rapida", "lenta"] + SITE
PLANT_PHASES = ["semente", "muda", "vegetativo", "floracao", "pronta", "morta"]
INSPECT_PHASES = ["muda", "vegetativo", "floracao", "pronta", "morta"]
LEAF_STATES = ["saudavel", "fome", "sede", "queimada", "encharcada", "acaro", "fungo", "mofo"]   # pragas: game/pragas.py
BUD_STATES = ["cedo", "transparente", "leitoso", "ambar"]
HUD_ICONS = ["adubo", "coracao", "estrela", "folha", "gota", "lampada_acesa", "lampada_apagada", "lua", "mao",
             "moeda", "pote", "regador", "regador_vazio", "semente_roxa", "semente_verde", "sol", "prensado", "semente_prensado",
             "ziplock", "tesoura", "saco", "saco_cheio", "varal", "terra", "neem"] + ["loja_" + i for i in (
                 "semente_rapida", "semente_lenta", "adubo", "adubo_premium", "ziplock", "tesoura", "varal",
                 "terra", "super_solo", "vaso", "regador", "lampada", "lampada_led", "lampada_quantum", "neem", "olho_magico", "cama", "regador_grande", "moto", "chave",
                 "frasco")] + ["semente_" + g for g in SITE]

_G = "(?:" + "|".join(["default"] + GENS) + ")"

# (expressão do caminho dentro de assets/png, tamanho, para que serve)
SPEC: list[tuple[str, tuple[int, int], str]] = [
    (rf"plants/{_G}_(?:{'|'.join(PLANT_PHASES)})", (64, 96), "planta no vaso, por fase"),
    (rf"plants/{_G}_(?:sede|fome)", (64, 96), "planta vegetativa com sede / com fome (desenhada)"),
    (r"player/[snlo]_[0-3]", (64, 96), "personagem andando"),
    (r"player/idle_(?:s_[01]|n_0|l_[01])", (64, 96), "personagem parado (idle_s_1 = respirando, idle_l_1 = piscando)"),
    (r"player/moletom_(?:[snl]_[0-3]|idle_[snl]_0|idle_l_1)", (64, 96), "chegando do trabalho, de moletom (tools/cenas_abertura.py)"),
    (r"player/tirar_moletom_[0-3]", (96, 96), "chegada do dia 0: tira o moletom, de frente (tools/ronnie_lote1.py)"),
    (r"player/fumar_[0-3]", (96, 96), "fumando: acende, traga, solta a fumaça, relaxa"),
    (r"player/(?:regar|encher|varrer|adubar|plantar|colher|dichavar)_[0-3]", (96, 96), "ação com a ferramenta, de perfil p/ direita (2 ou 4 quadros)"),
    (r"player/(?:comemora|ansioso)_[01]", (96, 96), "reação: venda boa / bairro esquentou (2 quadros)"),
    (r"world/vaso", (64, 52), "vaso"),
    (r"world/timer_(?:12|18)", (40, 80), "poste do timer"),
    (r"world/lampada_[123]_(?:on|off)", (128, 64), "lâmpada (1 HPS, 2 LED, 3 Quantum Bar)"),
    (r"world/quarto_piso_(?:taco_[a-d]|mancha|queimado|solto|claro)", (128, 64), "piso de taco (losango)"),
    (r"world/quarto_parede_(?:esq|dir)_(?:lisa|mancha_[abc]|janela|poster|rachadura|tomada|extra_[1-6])"
     r"|world/quarto_parede_dir_janela_grande_(?:dia|noite)_[01]|world/quarto_parede_esq_porta_[0-3]",
     (64, 208), "pedaço de parede (esq = luz da janela, dir = sombra)"),
    (r"world/quarto_cama", (192, 160), "cama 2x1"),
    (r"world/quarto_colchao_dormindo", (192, 128), "o mesmo colchão com o Ronnie dormindo (tools/ronnie_dormir.py)"),
    (r"world/quarto_cama_dormindo", (192, 160), "a mesma cama com o Ronnie dormindo (tools/ronnie_dormir.py)"),
    (r"world/mochila", (53, 42), "mochila jogada na cama (dia 0)"),
    (r"embalar/fundo", (640, 360), "minijogo de embalar: a mesa do PC vista de cima (tools/embalar_arte.py)"),
    (r"embalar/pote", (198, 270), "embalar: pote de vidro com os buds"),
    (r"embalar/pote_vazio", (198, 270), "embalar: o mesmo pote sem os buds"),
    (r"embalar/pilha", (170, 180), "embalar: pilha de zip lock vazios"),
    (r"embalar/saco_vazio", (188, 230), "embalar: zip lock aberto e vazio"),
    (r"embalar/saco_cheio", (187, 230), "embalar: zip lock aberto com o bud"),
    (r"embalar/saco_fechado", (191, 230), "embalar: zip lock fechado com o bud"),
    (r"embalar/balanca", (334, 300), "embalar: balança de bolso (visor vazio, o jogo escreve)"),
    (r"embalar/caixa", (298, 280), "embalar: caixa dos saquinhos prontos"),
    (r"embalar/bud", (93, 80), "embalar: o bud que vai pro saquinho"),
    (r"world/moletom_ar", (45, 40), "moletom jogado na cama (dia 0), no ar"),
    (r"world/moletom_cama", (44, 30), "moletom jogado na cama (dia 0), caído"),
    (r"world/quarto_pc_(?:on|off)", (128, 160), "escrivaninha com PC"),
    (r"world/quarto_cadeira", (128, 112), "cadeira"),
    (r"world/quarto_cadeira_sentado_[01]", (128, 144), "Ronnie sentado na cadeira virada pro PC"),
    (r"world/quarto_tapete", (768, 384), "tapete, roupa, pizza e latas no chão (piso inteiro)"),
    (r"world/quarto_ventilador", (64, 96), "ventilador de chão"),
    (r"world/gato_(?:mingau|farofa|fiapo)", (48, 48), "gato da Dona Marta, deitado em pãozinho"),
    (r"videos/(?:gato|piscina|chuva)", (160, 90), "miniatura do TuboVídeos"),
    (r"pc/rosto_(?:antonio|atravessador|vitin|sombra|comprador(?:_[bcde])?)", (18, 18), "DarkChat: a fotinha do contato"),
    (r"retratos/(?:eu|motoboy|vizinha)_cara_\w+_[01]", (160, 224), "só o rosto com outra cara, no lugar certo do retrato animado (0 = boca fechada)"),
    (r"videos/cultivo_fundo", (320, 180), "cenário do vídeo de cultivo: a janela e a mesa, sem o vaso (tools/videos_gemini.py)"),
    (r"videos/(?:gato|piscina)_[0-3]", (320, 180), "quadro de vídeo do TuboVídeos (tools/videos_gemini.py)"),
    (r"world/quarto_geladeira", (128, 160), "geladeira velha"),
    (r"world/quarto_fogareiro", (128, 96), "fogareiro de uma boca no caixote"),
    (r"world/quarto_bancada", (192, 160), "bancada da cozinha: pia embutida e fogareiro (2 tiles)"),
    (r"world/quarto_despensa", (128, 128), "armário baixo: guarda itens"),
    (r"world/quarto_pia", (128, 128), "pia velha: enche o regador"),
    (r"world/quartinho_(?:esq|dir_dia|dir_noite)", (320, 336), "parede inteira do quartinho da borracharia, já inclinada"),
    (r"world/quartinho_piso", (640, 320), "piso de cimento do quartinho"),
    (r"world/quarto_colchao", (192, 128), "colchão no chão, 2x1"),
    (r"world/quarto_pneus", (128, 112), "pilha de pneus"),
    (r"world/quarto_armario", (128, 128), "armário de oficina: guarda itens no quartinho"),
    (r"world/quarto_lixeira_[0-2]", (64, 64), "lata de lixo: vazia, meio, cheia"),
    (rf"hud/(?:{'|'.join(HUD_ICONS)})", (24, 24), "ícone do HUD"),
    (r"hud/conta_(?:banco|aluguel|luz|internet|mercado|salario|boleto_vencido|notificacao|calendario)", (24, 24),
     "ícone das contas do mês (pronto, ainda sem uso no jogo)"),
    (r"inspecao/janela_(?:noite_)?(?:0\d|1[01])", (444, 347), "janela de perto (dia e noite), 12 quadros da cortina"),
    (r"inspecao/janela_quartinho_(?:amanhecer|meio_dia|fim_de_tarde|noite)", (640, 360),
     "a janela do quartinho de perto, com a parede (tools/cenas_gemini.py --janela-quartinho)"),
    (r"inspecao/fundo_quartinho", (640, 360), "fundo da lupa no quartinho"),
    (r"inspecao/janela_hora_(?:madrugada|amanhecer|manha|meio_dia|tarde|por_do_sol|anoitecer|noite)(?:_cortina)?",
     (331, 347), "janela de perto por horário (cena sem a cortina, e a cortina sozinha)"),
    (r"pc/monitor", (500, 332), "moldura do monitor (tela em x=40, y=26, 420x252)"),
    (r"pc/app_(?:papo|feira|loja|genes|videos|banco|desligar)", (24, 24), "ícone da área de trabalho"),
    (rf"inspecao/{_G}_(?:{'|'.join(INSPECT_PHASES)})", (256, 384), "planta de perto, por fase"),
    (rf"inspecao/folha_muda(?:_(?:{'|'.join(LEAF_STATES)}|morta))?", (160, 160), "plântula na lupa, por estado"),
    (rf"inspecao/(?:{_G}_)?folha_(?:{'|'.join(LEAF_STATES)})", (160, 160), "folha na lupa, por estado"),
    (rf"inspecao/(?:{_G}_)?bud_(?:{'|'.join(BUD_STATES)})", (160, 160), "bud e tricomas na lupa"),
    (r"inspecao/lupa", (288, 288), "lupa com cabo (vidro transparente de raio 80, centro em 112,112)"),
    (r"retratos/(?:eu|motoboy|vizinha|comprador|sindico)(?:_(?:neutro|desconfiado|bravo|sem_graca|negociando|rindo|esperta|brava|feliz))?",
     (160, 224), "retrato do diálogo: meio corpo com gesto, olhando para a direita"),
    (r"retratos/(?:eu|motoboy|vizinha|comprador(?:_[b-e])?|atravessador|mingau)_anim", (640, 448),
     "retrato animado: 4x2 quadros de 160x224 (tools/retrato_anim.py gera junto o .json)"),
    (r"retratos/mingau_pego", (160, 224), "o gato sendo levantado pela Dona Marta"),
    (r"inspecao/saco_aberto", (29, 36), "mesa de embalar: zip lock aberto"),
    (r"inspecao/saco_fechado", (29, 35), "mesa de embalar: zip lock fechado com 1 g"),
    (r"inspecao/bud_mesa", (15, 16), "mesa de embalar: bud de 1 g"),
    (r"inspecao/fundo", (640, 360), "fundo da tela de inspeção (ampliado x2)"),
    (r"cenas/intro_[0-3](?:_[0-9])?", (640, 360), "história na janela: intro_<cena> parada ou intro_<cena>_<quadro> animada"),
    (r"cenas/porta_marta_[0-3]", (96, 191), "o vão da porta da Dona Marta no corredor: fresta, fresta com gato, aberta, mão (tools/porta_marta.py)"),
    (r"cenas/patio", (640, 360), "o pátio do atacadão sem ninguém: o boneco entra por cima (game/saida.py)"),
    (r"cenas/(?:galpao|vermelhao|elevador_(?:fechado|aberto))", (640, 360), "o atacadão, o ônibus e o elevador sem ninguém: o boneco entra por cima (game/abertura.py)"),
    (r"cenas/(?:salinha|delegacia_vazia|cama_dia|cama_noite|canto_pc)", (640, 360), "os lugares das cenas sentadas, sem ninguém (game/salas.py)"),
    (r"cenas/antonio_recebe", (96, 96), "o Antonio de corpo inteiro, no tamanho do boneco (game/venda.py)"),
    (r"cenas/antonio_anda_[0-3]", (64, 96), "o Antonio andando, no tamanho do boneco (game/venda.py)"),
    (r"cenas/sentado_(?:colete(?:_baixo)?|regata(?:_baixo)?|papel|testa|semente(?:_ideia)?|queixo)", (64, 96), "o Ronnie sentado (game/salas.py)"),
    (r"cenas/pose_(?:joelho_(?:corta|flor|ergue|orgulho)|dichava_[01]|acende|brisa|ri|unha|susto|dorme|acorda|cotovelo|maos|ponta_[01]|espia|costas)", (112, 96), "o Ronnie nas cenas com o boneco: colheita, venda e olho mágico (game/cinema.py)"),
    (r"cenas/perto_(?:puxa|sopra|meio|brisa|aflito|uau|susto|adeus)", (70, 65), "o boneco do peito para cima, para os planos fechados (game/cinema.py)"),
    (r"cenas/(?:quarto_(?:tarde|ouro|por|lua|chama)|canto_(?:madrugada|ouro))", (640, 360), "o quarto e o canto do PC com a luz de cada hora (tools/luz_cenas.py)"),
    (r"cenas/porta_(?:canto|frente|aberta|chave)(?:_aurora)?", (640, 360), "a porta do quarto por dentro: de lado, de frente, abrindo e a fechadura (game/olho_magico.py)"),
    (r"cenas/(?:quarto_aurora|olho_(?:corredor|aro)|corredor_fresta)", (640, 360), "o quarto na primeira luz, o olho mágico e o corredor com a porta aberta (tools/luz_fim.py)"),
    (r"cenas/(?:sindico_(?:bate|[0-2])|policial_[ab][01])", (72, 96), "o síndico e os dois policiais, no tamanho do boneco (game/olho_magico.py)"),
    (r"cenas/marta_(?:varre|valsa_[01]|gira_[0-3]|pisca)", (80, 96), "a Dona Marta dançando, no tamanho do boneco (game/vassoura.py)"),
    (r"cenas/marta_perto_[0-2]", (70, 92), "a Dona Marta do peito para cima, com a gata (game/vassoura.py)"),
    (r"cenas/mesa_(?:gerente(?:_envelope)?|delegada(?:_carimbo)?)", (96, 72), "o gerente e a delegada atrás da mesa (game/salas.py)"),
    (r"cenas/rua", (640, 360), "a calçada sem ninguém: o boneco do jogo entra por cima (game/rua.py)"),
    (r"cenas/mudanca(?:_[0-3])?", (640, 360), "a calçada, na manhã do despejo (game/despejo.py)"),
    (r"cenas/delegacia_[0-3]", (640, 360), "a delegacia e a Lei Seis Pés (game/despejo.py)"),
    (r"cenas/sonho_kanji", (560, 140), "o título do sonho, branco e pintado na hora (game/sonho.py)"),
    (r"cenas/(?:colheita|saida|cartao|luz|luzape|oleo|venda|vassoura|sonhoporta|sonhocorte|sonhopose|sonhofim|sonhogato|sonhodemonio)_[0-3]", (640, 360), "cenas animadas dos momentos-chave (game/cenas_vivas.py)"),
    (r"cenas/chama_(?:(?:colchao|mao|olhos|punho|levanta|heroi)_[0-3]|semente_0)", (640, 360), "poses da cena da chama (game/chama.py)"),
    (r"cenas/transicao_[0-3]", (640, 360), "ensacando, uma hora depois, o óleo e o ônibus (game/historia.py)"),
    (r"cenas/corredor", (640, 360), "o corredor até a Dona Marta (game/corredor.py)"),
    (r"cenas/onibus_cidade(?:_dia)?", (592, 360), "a rua que rola atrás dos vidros do ônibus"),
    (r"cenas/(?:elevador(?:_[0-2])?|atacadao_[0-5]|contas_[01]|abertura_mesa_vazia|sementes(?:_ideia)?|cama_(?:desarrumada|madrugada)|carta_banco|onibus_(?:[0-2]|olhos)|demissao_(?:gerente|envelope|meio|abatido_[0-2]))", (640, 360),
     "cartões do roteiro: atacadão, ônibus, sementes, demissão, contas (tools/cenas_roteiro.py)"),
    (r"cenas/fim_demo(?:_[0-9])?", (1280, 720), "o olho mágico desenhado: hoje só a madeira e o aro (tools/luz_fim.py)"),
]

# Folha única do personagem (alternativa aos quadros soltos): 4 colunas s, n, l, o.
SHEETS = {"player": [(256, 384), (256, 192)]}

_COMPILED = [(re.compile(p + r"$"), size, why) for p, size, why in SPEC]


def expected(rel: str) -> tuple[tuple[int, int], str] | None:
    """Tamanho esperado de um PNG pelo caminho relativo a assets/png, sem extensão ('world/vaso')."""
    for rx, size, why in _COMPILED:
        if rx.match(rel):
            return size, why
    return None
