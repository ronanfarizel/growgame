# GrowGame: o projeto hoje (19/12/2026)

Leia este arquivo inteiro antes de mexer em qualquer coisa. As decisões de design e o motivo de cada uma estão em
[DECISOES.md](DECISOES.md); o que falta fazer e quem está fazendo, em [ROADMAP.md](ROADMAP.md).

## O que é
Jogo de cultivo indoor de maconha em pixel art isométrica, 100% Python (pygame-ce). O jogador é o **Ronnie**, um cara
de salário mínimo que começa a plantar as sementes do prensado no quarto e vai vendendo pelo **DarkChat** (o app
"dark web" do PC de tubo). A história está em [HISTORIA.md](HISTORIA.md).
**Objetivo agora: uma demo redondinha de 7 dias** para os amigos jogarem (checklist no ROADMAP).

## Rodar, testar, gerar a demo
```powershell
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python main.py                      # jogo
.venv\Scripts\python -m pytest -q                 # testes (precisam passar antes de todo commit)
.venv\Scripts\python tools\checar_arte.py         # confere toda a arte (0 erros)
.venv\Scripts\python tools\gerar_exe.py --demo    # demo do Windows -> dist\GrowGame_Demo\ + .zip
```
Teclas de debug: **F2** acelera o tempo (x1, x10, x60), **F5/F9** salva/carrega (o jogo também salva sozinho ao acordar e ao sair), **H** ajuda.
A demo publicada sai pelo GitHub Actions (`.github/workflows/demo.yml`) a cada tag `demo-*` (ex.: `demo-v2`).

## Como se joga (estado atual)
- **Começo:** sexta-feira (dia 0), 19h, $ 70, quarto 6x6 sem vaso e sem terra. Os dias 0 a 3 seguem o roteiro
  ([HISTORIA.md](HISTORIA.md), `game/roteiro.py`): uma missão por vez, sempre mostrada pelo guia.
- **Tempo:** 1 s real = 1 min de jogo, sempre. Segurar **T** avança o tempo a qualquer momento.
  Acordado, o relógio para às 5h; **o dia só vira dormindo** (cama, a partir das 20h).
- **Prensado:** 3 pedaços, trazidos pelo Antonio por $ 70. Dichavar um pedaço (fumar) solta 1–2 sementes.
- **Vaso:** vem vazio. Terra vegetal ($ 25, 1 colheita) ou super solo ($ 70, 3 colheitas). O 1º vaso custa $ 25, os
  outros $ 80; cabem 4.
- **Ciclo:** prensado 12 h, rápida 10 h, lenta 20 h. Só o tempo conta. A terra dura o ciclo inteiro e não existe adubo.
  Sede e escuro só atrasam.
- **Água:** o regador se compra ($ 15), enche na pia e dá 3 regas.
- **Inventário:** 9 slots de até 20 cada; o resto vai para a despensa.
- **Janela:** F abre e fecha. Aberta, o vaso sem lâmpada só vai no claro; fechada ou com lâmpada, em qualquer canto. R muda o vaso de lugar.
- **Movimento:** cada entrega que sai chama atenção, e o síndico vem reclamar. Não existe cheiro no jogo.
- **Rendimento fixo:** prensado 10 g, rápida 10 g, lenta 22 g. Só colhe com a **tesoura de poda** ($ 35).
- **Qualidade em 5 cores** ($ por grama): vermelha 18, verde 30, azul 48, roxa 68, dourada 98. A luz da floração decide:
  janela = verde, HPS ($ 250) = azul, LED ($ 900) = roxa. A lenta paga 1,3x.
- **Varal de cura:** item da Loja ($ 300), trancado até a 1ª colheita azul. Cada lote sobe uma cor só; dourada só sai de
  uma roxa.
- **Embalar** (escrivaninha): 1 bud = 1 g = 1 zip lock (10 por $ 20). O cliente só compra embalado.
- **Vender:**
  - **DarkChat:** anuncie na **Vitrine**; chegam pedidos de 5 g ou mais, só do que está anunciado e embalado. O Antonio
    entrega em 1 h e fica com $ 30. Reputação traz mais pedidos; movimento acima de 60 pode dar blitz.
  - **Atravessador Sinistro:** 1 vez por dia, leva tudo por um terço do preço (verde: $ 10 a grama).
  - **Dona Marta:** o Ronnie vai até a porta e oferece 2 g (1 vez por dia). Paga em dobro pela flor que passou do ponto.
- **Loja (Correio Verde, PC):** abas Agricultura e Grow. O Antonio entrega em 4 h, das 8h às 21h.
- **Cartão e Banco:** vaso, terra e tesoura do começo vão para a fatura. No dia 4 chega a carta do banco; a dívida sobe
  10% por dia até ser paga no app Banco.
- **Metas, uma por dia** (`METAS` em `game/guia.py`): tijolinho, plantar, embalar, 2 vasos, 3 vendas, quitar o cartão,
  faturar $ 400, 3 vasos.
- **Inspeção:** Q perto da planta (lupa: folha e bud/tricomas, diagnóstico); Q perto da janela (janela de perto, céu
  da hora do jogo em 8 horários, cortina balançando).
- **Música:** o jogo toca o que estiver em `musica/` (fora do git e da demo). M liga/desliga, N pula.
- **Demo:** com `GROWGAME_DEMO=1` (o .exe da demo já vem assim) o jogo acaba no dia 8 com uma tela de resumo.

Todos os números estão em `game/config.py` (fonte única do balanço).

## Onde fica cada coisa
| Arquivo | O que faz |
|---|---|
| `main.py` | janela, pilha de cenas, laço principal |
| `game/config.py` | todas as constantes de tela, tempo e balanço |
| `game/plant.py` | simulação da planta (puro Python, testável) |
| `game/world.py` | estado do jogo: vasos, inventário, relógio, mercado; salva/carrega como dict |
| `game/economy.py` | Loja (itens por aba), inventário, preços |
| `game/inventario.py`, `game/despensa.py` | os 9 slots de 20 e a despensa |
| `game/sindico.py` | o síndico, que vem por causa do movimento |
| `game/janela.py` | a janela de perto: paisagem em camadas, abrir e fechar |
| `game/casa.py`, `game/pragas.py`, `game/corredor.py`, `game/colo.py` | jogo livre: melhorias, pragas; o corredor até a Dona Marta e os três gatos no colo (dia 4) |
| `game/orders.py` | pedidos do DarkChat, motoboy, reputação, movimento |
| `game/roteiro.py` | **o roteiro dos dias 0 a 3**: etapas, missões, cartões da história, tutorial, dormir, tempo acelerado |
| `game/guia.py` | o objetivo de agora e as metas de cada dia |
| `game/contatos.py` | as conversas do DarkChat (Vitin, Antonio, Atravessador), com o tempo de digitação |
| `game/antonio.py`, `game/atravessador.py` | as cenas dos dois na porta |
| `game/divida.py` | a fatura do cartão |
| `game/embalar.py` | a mesa de embalar |
| `game/gestos.py`, `game/fx.py` | os gestos do Ronnie (quanto dura cada quadro, quando toca o som) e as partículas (pó, água, fumaça) |
| `game/moeda.py` | como o dinheiro se escreve na tela |
| `game/videos.py` | os vídeos do TuboVídeos: gato, piscina, chuva e "Da semente à colheita" |
| `game/historia.py` | a tela dos cartões da história |
| `game/encounters.py`, `game/dialogo.py` | encontros no quarto e a cena de diálogo com retratos |
| `game/cure.py` | varal de cura |
| `game/scenes.py` | a cena do quarto (desenho, jogador, ações, porta, feixe de sol) |
| `game/pc.py` | o PC de tubo: DarkChat, Loja, Vitrine, Vídeos e Banco |
| `game/inspecao.py`, `diagnose.py`, `inspect_art.py` | inspeção da planta com a lupa |
| `game/janela.py` | janela de perto |
| `game/procedural.py`, `sprites_gen.py` | arte provisória por código e montagem do quarto com a arte PNG |
| `game/ui.py`, `hudart.py`, `pixfont.py` | HUD, hotbar, fonte pixel |
| `game/artspec.py` | **nome e tamanho de toda a arte** (o conferidor e os testes usam) |
| `game/demo.py` | corte e resumo da demo |
| `game/musica.py`, `game/sons.py` | música de fundo da pasta `musica/` e efeitos sonoros gerados por código |
| `tools/bot_7dias.py`, `tools/ver_bot.py` | o bot que joga a demo inteira: sem janela (mede a economia) ou numa janela, para assistir |
| `tools/*.py` | conversores das folhas do Gemini (um por entrega), conferidor, gerador do .exe |
| `docs/BRIEFING_*.md` | pedidos de arte para o Gemini **ainda esperando a arte** (os entregues saem; ficam no histórico do git) |
| `docs/GUIA_DE_ESTILO_ARTE.md` | o padrão da arte (pixel, contorno, paleta, fichas dos personagens) que todo briefing segue |

## Arte: como entra
A arte é feita no **Gemini (gerador de imagem)**, nunca desenhada por código (código só faz arte **provisória**).
1. Escreve-se um `docs/BRIEFING_<assunto>.md` com o prompt (folha com quadros em moldura magenta #FF00FF, rótulo embaixo)
   e a lista de imagens de referência para anexar.
2. A pessoa roda no Gemini, aprova e baixa. Entrega vem num zip; **use só a pasta `folhas_brutas/`** (o Gemini
   às vezes manda PNGs já processados e scripts: ignore, refaça a conversão aqui).
3. Um conversor em `tools/` (ex.: `tools/porta.py`, `tools/icones_loja.py`) recorta os quadros, tira o magenta,
   reduz e salva em `assets/png/<pasta>/<nome>.png` com o tamanho de `game/artspec.py`.
4. `tools/checar_arte.py` com 0 erros, testes passando, screenshot conferido. Arquivos baixados são não confiáveis:
   extraia cada zip numa pasta vazia própria e rode Python com `-I`.
Se um PNG faltar, o jogo cai na arte gerada por código: nada quebra.

Arte que já é do Gemini: Ronnie do quarto (regata preta; andar, parado, fumar, reações, ações em 4 quadros),
retratos animados (Ronnie, Dona Marta, Antonio, comprador, Atravessador), piso e paredes, móveis, mochila, plantas no
vaso, janela grande (dia/noite), porta (4 quadros), janela de perto em 8 horários, planta de perto, buds, folhas e lupa,
ícones da Loja e do PC, saquinhos da mesa de embalar e os cartões da história.
**Ainda provisória:** o vídeo de cultivo (desenhado por código) e o Ronnie sentado (montagem).
Briefing pronto e ainda não entregue: RONNIE_SENTADO.
