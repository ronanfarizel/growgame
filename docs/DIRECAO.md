# Direção do jogo: pilares, ritmo, dicas e a checklist da demo

O que vale guardar de quatro skills públicas de game design, já adaptado ao GrowGame (21/12/2026). Mais tarde, no
mesmo dia, o Ronan pediu para instalar todas (ficam em `~/.claude/skills`); este arquivo continua sendo o resumo
aplicado ao jogo.
- *experience-engine* (resumo do livro *Designing Games*, de Tynan Sylvester, o criador do RimWorld);
- *gamedev-craft* (`audit` e `onboarding`);
- *gamedev-accessibility*.

As decisões do Ronan continuam em [DECISOES.md](DECISOES.md) e ganham de tudo aqui. **Os pilares abaixo são uma
proposta**: só viram decisão quando ele aprovar.

## 1. Pilares (proposta)
Toda ideia nova responde a pelo menos um. Se não responde a nenhum, vai para o fim do ROADMAP.
1. **Corre que cresce devagar.** Começa sem nada ($ 70, um vaso de barro) e dá para sentir cada degrau: mais vaso,
   luz melhor, cor melhor. Nunca um salto de graça.
2. **Mão na massa.** Os rituais são físicos e curtos: dichavar, regar, olhar o tricoma na lupa, embalar com o mouse.
3. **Gente do bairro.** Cada pessoa tem cara, jeito e pedido próprio: Vitin, Antonio, Dona Marta, o Atravessador.
4. **Risco com humor.** Calor, reputação e quem bate na porta dão frio na barriga, mas o tom é de comédia, nunca sombrio.

**Loop de base** (o que o jogo precisa sustentar sem a história): plantar → cuidar → colher → embalar → anunciar →
pedido → Antonio entrega → dinheiro → mais vaso ou luz melhor.

## 2. Ritmo: onde o jogador fica sem decidir nada
Regra do livro: qualquer espera sem decisão, de 1 segundo a 1 hora, quebra o fluxo. A intensidade tem que variar.
Nem tudo calmo nem tudo correria.
- **Medida:** o bot (`tools/bot_7dias.py`) já lista os "buracos", horas seguidas em que só dá para esperar. Em 21/12:
  dia 1 às 16h (4 h), dia 2 às 19h (4 h) e dia 3 às 7h (6 h, **com objetivo vazio**, conferir).
  **Correção (21/12, noite):** essas horas correm com o relógio acelerado (x12 no roteiro, x6 depois), então 4 h
  de jogo são ~7 s de verdade. O bot agora mede em segundos reais e só chama de buraco o que passa de 30 s: hoje, nenhum.
- **"Sentir o futuro":** a emoção vem do que *pode* acontecer. Avisar que a colheita está chegando ("suas plantas ficam
  prontas de madrugada: durma pra colher cedo") transforma espera em plano. Ideia do Ronan, feita em 21/12 (`guia._aviso_colheita` e a previsão "pronta ~HHh").
- **Prateleira vazia:** quando todas as metas acabam antes do dia 7 (com a economia de 21/12 o bot termina tudo no dia
  5 ou 6), sobram dias sem objetivo. Precisa de uma meta a mais no fim (por exemplo a HPS, que agora cabe no bolso).
- **Escolha que morre:** com o Atravessador pagando 1/3, ele só vale para dinheiro *agora* (pagar a fatura antes de
  subir 10%, comprar terra para não parar um vaso). Se o bot nunca chamar o Atravessador depois do dia 2, a escolha
  morreu: aí é preciso uma razão nova para ela.
- **Equilíbrio não é tudo igual.** Vale ter picos (um pedido grande que paga muito, uma colheita dourada) e vales.

## 3. Dicas e tutorial (regras para `game/guia.py` e `game/roteiro.py`)
Do *gamedev-craft-onboarding*, adaptado:
1. **Uma lição por vez**, aparecendo depois de ~1 s de calma, e fechando sozinha quando o jogador faz a ação.
2. **Nunca ensinar o que o jogador já fez.** Se ele já regou, a dica de regar não aparece.
3. **Nada de dica no meio de diálogo, cena ou minijogo.** Ela espera na fila e é conferida de novo antes de aparecer.
4. **Perceber quem travou:** sem progresso no objetivo por ~2 min reais (descontando conversa, cena e o tempo em que o
   relógio corre acelerado), mostrar uma pista pequena. Se continuar travado, a pista fica mais explícita (a seta
   amarela, o nome da tecla).
5. **Limitar repetição:** uma dica ignorada por ~20 s sai de cena e volta mais tarde, no máximo umas 3 vezes.
6. **Mostrar a tecla que está valendo**, desenhada (o `keycap`), nunca só escrita.
7. **Falha tem que ser de mecânica antes de virar texto:** se o jogador fez a coisa certa e não funcionou (clique no
   lugar errado, colisão), corrige-se a mecânica, não se escreve mais dica.

Hoje o jogo faz 1, 4 (45 s pisca, 90 s dica escrita), 5 (no máximo 3 dicas), 6 e em parte 2.

## 4. Checklist da demo (rodar antes de cada `demo-vN`)
**Automático:** `pytest`, `tools/checar_arte.py` (0 erros), `tools/bot_7dias.py --sementes 5` (ACEITE ok em todas) e o
bot bagunceiro (sem travar).

**Na mão, como um jogador:**
- [ ] Abrir pela primeira vez, sem save, numa pasta nova (o `.zip` da demo, não a pasta de desenvolvimento).
- [ ] O primeiro minuto: dá para saber o que fazer sem ler nada fora do jogo?
- [ ] Errar de propósito: gastar o dinheiro todo em outra coisa, esquecer de regar, recusar pedido. O jogo segue?
- [ ] Salvar (F5), fechar, abrir e carregar (F9) no meio de um dia e no meio do roteiro.
- [ ] Esc no meio de cena, de diálogo e do minijogo.
- [ ] Janela e tela cheia; uma resolução pequena (1366×768).
- [ ] Jogar até o fim do dia 7 e ver o fim da demo.
- [ ] Anotar o que foi testado e o que ficou de fora.

## 5. Acessibilidade
- **Cor nunca sozinha.** Simulação em 21/12 (deuteranopia, ~5% dos homens): azul e roxa ficam praticamente iguais
  (diferença 5 numa escala em que menos de ~10 não se distingue), vermelha e verde quase iguais (14). Por isso todo lugar
  que mostra a cor da qualidade escreve o nome ("flor verde") ou a sigla (`TIER_SIGLA`: Vm, Vd, Az, Rx, Ou).
- **Texto:** a legenda das falas tem fundo escuro só do tamanho do texto. Na janela de 1280x720 a letra tem 14 px de
  altura (abaixo dos ~18 px recomendados para legenda), por isso existe **Opções > Texto grande** (21/12): legendas e
  diálogos em escala 2, com a caixa do diálogo maior entre os retratos; também o cartão do objetivo e as mensagens do
  DarkChat. Relógio, dinheiro e Loja continuam em escala 1.
- **Som:** **Opções > Efeitos sonoros** liga e desliga os efeitos sem mexer na música. Nenhum aviso importante depende
  só de som (todo `sons.play` de alerta vem com banner ou texto).
- **Piscar:** o cartão do objetivo pisca no máximo 3 vezes por segundo (limite para fotossensibilidade).
- **Movimento:** o jogo quase não treme a tela. **Opções > Movimento reduzido** (21/12) tira o "TOC" tremendo da porta,
  o balanço da seta do objetivo e o pulo do dinheiro. Efeito novo que treme ou balança tem que ler `ui.MOVIMENTO`.
- **Teclas:** hoje são fixas (E, Q, Esc, números). Trocar teclas fica para depois da demo.

## 6. Auditoria de 21/12 (skill gamedev-craft-audit)
Evidência: testes (180), bot de 7 dias com 5 sementes, capturas sem janela da abertura, de um diálogo e do quarto de
dia e de noite com cada lâmpada. **Não testado:** desempenho numa máquina fraca, controle (gamepad), retomar depois de
suspender o PC, e jogador de verdade (nenhum playtest com outra pessoa ainda).

| Área | Estado | O que foi visto |
|---|---|---|
| Loop e progressão | funciona | o bot fecha as 9 metas em todas as sementes; cartão quitado no dia 4–5 |
| Aprender e se achar | funciona | objetivo sempre na tela, dica depois de 90 s parado, previsão "pronta ~HHh" |
| Ritmo | funciona | as "esperas de 4 h" dos dias 1 e 2 correm em x12: duram ~7 s de verdade, com previsão na tela |
| Arte | melhorou | lâmpadas refeitas no pixel do Ronnie; borda magenta tirada de 38 artes; paleta curta |
| Legibilidade | melhorou | cor da luz no piso diz a lâmpada (HPS âmbar, LED rosada); siglas de cor no estoque |
| Acessibilidade | melhorou | texto grande, efeitos liga/desliga, piscar ≤ 3/s; falta trocar teclas e texto do HUD |
| Som | funciona | trilha original própria (2 faixas em laço) quando a pasta musica/ está vazia; efeitos em 3 tons |
| Confiabilidade | funciona | save separado das opções; Esc pula cenas; nada de travar no bot |

**Prioridades seguintes** (nesta ordem):
1. **Playtest com 1 pessoa de fora**, gravando a tela nos primeiros 30 min: é a maior incerteza (o bot não sente tédio).
   Passa quando a pessoa chega ao dia 3 sem pedir ajuda.
2. ~~Texto do HUD e do PC no Texto grande~~ (feito em 21/12: objetivo e chat; falta a Loja).
3. **Música da demo** (2 ou 3 faixas livres de direitos, com crédito numa tela de créditos).
4. **Trocar teclas** (depois da demo).
Decisão de diretor: os móveis (cama, cadeira, PC, ventilador, vaso, mochila) **não** serão refeitos no tabuleiro. Depois
da limpeza eles já ficam nítidos no tamanho do jogo; o borrão grave era só das lâmpadas.

## 7. Pauta do diretor (21/12, noite)
O Ronan pediu (chamada de voz) que eu tocasse o jogo como diretor, usando o que ele já disse nos chats, sem pedir
aprovação a cada passo. Esta é a pauta, com a origem de cada item. Push, tag e apagar continuam pedindo "sim".

**Medida de hoje** (bot, 1 semente): ações por dia 9 · 8 · 15 · 19 · 26 · 29 · 37 · 34. O jogo engrossa sozinho
do dia 3 em diante; os dias 1 e 4 são os mais calmos (8 e 7 horas paradas, que correm em x12).

| # | Item | De onde veio | Estado |
|---|---|---|---|
| 1 | Sentir a planta crescer: brilho e som baixo quando ela muda de fase; a 1ª colheita como momento marcante | "a gente consiga ver o progresso, sinta a sensação de progressão" (18/12) + docs/SENSACAO.md | feito: estrelinhas, som "brota" e o nome da fase; a 1ª colheita comemora |
| 2 | Uma trilha original na demo (gerada por código, sem direitos de ninguém) | ROADMAP "Uma música original"; a demo vai muda | feito: `tools/compor_trilha.py` gera "quarto" e "madrugada" (lo-fi, ~50 s em laço) |
| 3 | Lâmpadas HPS → LED → **Quantum Bar** | ele, na chamada de 21/12: "não vou mencionar por hora", guardar | depois da demo |
| 4 | Corredor jogável até a Dona Marta | ele, 19/12: "quero adicionar o corredor depois" | na demo desde 22/12: dia 4, com os gatos no colo; livre depois |
| 5 | Pragas | ele, 18/12: "menos nas pragas por enquanto" | depois da demo |
| 6 | "Compre um grow" com tenda | trocado por ele em 21/12: sem tenda, uma estrutura por planta | feito |
| 7 | Playtest com alguém que nunca jogou | ROADMAP | precisa de uma pessoa |
| 8 | Vídeo de cultivo de verdade | ROADMAP (ele grava) | precisa do Ronan |

### Jogo livre e fila (21/12, à noite)
Prioridade dele: **fechar a demo**, uns 40 minutos, redonda e sem ficar chata. O que está abaixo pode esperar.

| Item | Estado |
|---|---|
| Patrimônio e metas livres depois da história | feito (`game/patrimonio.py`, app Banco) |
| Site das genéticas, que aparece depois de 15 vendas, e encomendas de uma genética específica | feito |
| Uma lâmpada e uma estrutura para cada planta ("o jogo tem que obrigar a gente a gastar dinheiro") | feito |
| Alguém próprio para entregar, no lugar do Antonio | fila |
| Mudar para uma casa maior | fila |
| Sentir as horas do dia passando | feito: luz do quarto pela hora, sons do bairro, conversas com hora marcada (`game/momentos.py`) |
| O óleo da Dona Marta e os momentos opcionais (dias 1 a 7) | feito |
| Demo de ~40 minutos (era ~30; Ronan, 22/12) | feito: 42 min no bot |

O bot (`tools/bot_7dias.py --jeito todos`) joga de cinco jeitos: guia, distraído, do contra, apressado e curioso. Mude
`--inicio` para partidas novas; o mesmo número repete a partida, para reproduzir um defeito.
