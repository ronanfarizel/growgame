# GrowGame: o projeto hoje (17/12/2026)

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
.venv\Scripts\python -m pip install pygbag          # só para a versão de navegador (uma vez)
.venv\Scripts\python tools\gerar_web.py --demo    # demo de navegador -> build\web_src\build\web\ (--servir abre em localhost:8000)
```
Teclas de debug: **F2** acelera o tempo (x1, x10, x60), **F5/F9** salva/carrega, **H** ajuda.
Versão de navegador (pygbag): o save fica no localStorage do site e não há música (a pasta musica/ não vai junto).
No código, `sys.platform == "emscripten"` indica que está no navegador; o loop usa `Game.run_async()` lá.
A demo publicada sai pelo GitHub Actions (`.github/workflows/demo.yml`) a cada tag `demo-*` (ex.: `demo-v2`).

## Como se joga (estado atual)
- **Começo:** $100, quarto 6x6, 1 vaso **vazio** embaixo da janela, 1 saco de terra vegetal, nada de prensado.
- **Antonio (DarkChat):** a 1ª conversa já está aberta. O Ronnie pede um tijolinho; o Antonio tem um "de um cliente que
  deu pra trás" por **$70**, entrega em 1 h e **bate na porta** (a porta abre, cena de diálogo, os dois se conhecem).
  Sobram $30: dá só para o **adubo comum ($25)**.
- **Prensado:** 3 pedaços. Dichavar um pedaço (fumar) solta 1–2 sementes do prensado.
- **Vaso:** vem vazio. Põe **terra** (vegetal: 1 colheita, $15; super solo: 3 colheitas, $45), planta a semente,
  **adubo** dura o ciclo inteiro (comum $25, premium $60 dura 3 ciclos).
- **Ciclo de ~1 dia de jogo** (1 s real = 1 min de jogo): semente 2 h → muda 3 h → vega → pré-flora 3 h → flora → pronta
  (12 h para colher antes de passar). Vega/flora por genética: Prensado 6/10 h, Rápida 5/8 h, Lenta 10/16 h.
- **Água:** só **2 regas** por ciclo, ao entrar na vega e ao entrar na flora (a planta fica com sede nessas horas).
- **Luz:** só a janela (12/12, 6h–18h, fraca) → HPS barata $90 (vem com timer) → LED $350.
- **Qualidade em 4 cores:** a luz que mais iluminou a floração dá o teto: janela = **vermelha**, HPS = **verde**,
  LED = **azul**. **Dourada só curando no varal.** Descuido (saúde média < 0,7, colher na mão sem tesoura, passar do
  ponto) derruba 1 cor. Preço por cor: x0,6 / x1 / x1,5 / x2,2.
- **Varal de cura:** item da Loja ($250), **trancado até a 1ª colheita azul**. Cada lote sobe **uma** cor só
  (2/3/5 dias para vermelha/verde/azul subir).
- **Vender:** pedidos chegam pelo DarkChat (9h–23h); responder com pronta entrega ou horário; o motoboy (Antonio)
  leva por $12 em 1 h. Reputação (começa 15) traz mais e maiores pedidos; **calor** sobe a cada despacho e acima de 60
  pode dar blitz. Mandar abaixo da cor pedida: o comprador aceita com 55/20/5% de chance (+ reputação + pressa).
- **Loja (Correio Verde, PC):** abas **Agricultura** (sementes, adubos, zip lock, tesoura, varal) e **Grow** (vaso,
  terras, lâmpadas). Tudo chega em 5 h.
- **Encontros no quarto** (cena de diálogo com retratos): Dona Marta (com calor ≥ 35), comprador na porta (reputação
  ≥ 25). A porta abre antes da conversa e fecha depois.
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
| `game/orders.py` | pedidos do DarkChat, motoboy, reputação, calor |
| `game/antonio.py` | começo do jogo com o Antonio (conversa e cena na porta) |
| `game/encounters.py`, `game/dialogo.py` | encontros no quarto e a cena de diálogo com retratos |
| `game/cure.py` | varal de cura |
| `game/scenes.py` | a cena do quarto (desenho, jogador, ações, porta, feixe de sol) |
| `game/pc.py` | o PC de tubo: DarkChat e Loja |
| `game/inspecao.py`, `diagnose.py`, `inspect_art.py` | inspeção da planta com a lupa |
| `game/janela.py` | janela de perto |
| `game/procedural.py`, `sprites_gen.py` | arte provisória por código e montagem do quarto com a arte PNG |
| `game/ui.py`, `hudart.py`, `pixfont.py` | HUD, hotbar, fonte pixel |
| `game/artspec.py` | **nome e tamanho de toda a arte** (o conferidor e os testes usam) |
| `game/demo.py` | corte e resumo da demo |
| `game/musica.py` | música de fundo da pasta `musica/` |
| `tools/*.py` | conversores das folhas do Gemini (um por entrega), conferidor, gerador do .exe |
| `docs/BRIEFING_*.md` | pedidos de arte para o Gemini (um por entrega) |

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
retratos animados (Ronnie, Dona Marta, Antonio, comprador), piso e paredes, móveis, plantas no vaso, janela grande
(dia/noite), porta (4 quadros), janela de perto em 8 horários, 12 ícones da Loja, ícone do varal.
**Ainda provisória** (antiga, por código): planta de perto, buds, folhas e lupa da inspeção; ícones dos apps do PC.
Briefings prontos e ainda não entregues: INSPECAO_PLANTAS, INSPECAO_LUPA, JANELA_QUARTO, APPS_PC, CENAS.
