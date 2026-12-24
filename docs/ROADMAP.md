# Roadmap do GrowGame

Antes de pegar uma tarefa, ponha seu nome nela (`[Ronan]`, `[<amigo>]`) no seu pull request.
Ao terminar, mova para **Feito** com a data. Regras em [AGENTS.md](../AGENTS.md).

## Agora (21/12, noite): o que falta da partida ao vivo do Ronan
- [ ] O Ronan jogar a demo nova e dizer o que ainda incomoda

## Feito em 22/12 (3ª partida ao vivo do Ronan)

- [x] Planta só fica pronta depois de dormir; colheita sempre de manhã.
- [x] Domingo de tarde (dia 2) com missões: louça, café, Dona Marta, foto para o Antonio (`game/tarefas.py`).
- [x] Missão secundária sem "se quiser", e na frente enquanto se espera.
- [x] Gesto próprio para encher o regador; bancada nova na cozinha; PC pela cadeira; roda do mouse escolhe a ação.
- [x] Inventário: bud solto e zip lock com bud. 4 vasos juntos no sol.
- [x] Duração da demo fechada em uns 40 minutos (Ronan, 22/12): 42 min no robô seguindo o guia. O que resta é cena, conversa e cuidado com as plantas, não espera.

## Demo redondinha (meta atual)
Pronta quando tudo isto estiver marcado:
- [ ] Jogar os 7 dias do começo ao fim sem erro, no .exe da demo, com uma pessoa jogando. (O bot já termina pelo código.)
- [x] Introdução curta: atacadão, ônibus, elevador (19/12).
- [x] Cenas com o boneco do jogo: abertura, rua, demissão, delegacia, sementes, contas, duas passagens, primeira colheita e primeira venda (23/12).
- [x] Comprador na porta como evento do dia 7 (18/12). Depois virou o síndico com os policiais no olho mágico.
- [x] Corrida do Antonio: $ 30 fixos, descontados do pagamento do cliente (18/12).
- [x] Efeitos sonoros (18/12).
- [ ] Vídeo de cultivo de verdade, gravado pelo Ronan (`assets/video/cultivo`). Hoje é a planta do jogo num cenário pintado (23/12).
- [x] Uma música original: 2 faixas lo-fi compostas por código (`tools/compor_trilha.py`, `assets/trilha`), 21/12.
- [ ] Testada por alguém que nunca jogou (entende o que fazer sem ajuda?).

## Arte esperando o Gemini (briefing pronto em docs/)
- O briefing CENAS_PIXEL ficou sem uso: a abertura agora usa as cenas novas do roteiro.
- Já entregue e sem uso no jogo: o Ronnie na janela e o PC visto de costas.
- Padrão de tudo: `docs/GUIA_DE_ESTILO_ARTE.md` (pacote `growgame_gemini_padrao.zip` com as referências)

## Depois da demo
- [x] ~~"Compre um grow" com tenda~~: o Ronan trocou a ideia (21/12). Sem tenda: uma estrutura com lâmpada para cada planta.
- [ ] Alguém seu para entregar, no lugar do Antonio. *Ideia do Ronan (21/12), para o jogo livre.*
- [ ] Mudar para uma casa maior quando a clientela crescer. *Ideia do Ronan (21/12), para o jogo livre.*
- [ ] Dinheiro sobrando no jogo livre: no bot o patrimônio passa de $ 30 mil no dia 20 e, com 4 vasos e LED, não há mais o
  que comprar. Precisa de gastos grandes (casa, entregador, Quantum Bar) e de mais encomendas (só 2 em 20 dias).
- [x] Corredor jogável até a porta da Dona Marta. *Pedido do Ronan para depois.* Feito em 22/12.
- [x] HPS como objetivo (meta do dia 6, feita em 21/12).
- [x] Terceira lâmpada, a **Quantum Bar**: mesma roxa da LED, planta 1,5x mais rápida. Só depois da demo. Feito em 22/12.
- [x] Pragas (`game/pragas.py`): ácaro, fungo e mofo, só depois da demo; 12 h sem cuidado tiram uma estrela e parte das gramas; neem resolve. Feito em 22/12.
- [x] Compradores de 1 g batendo na porta. Feito em 22/12.
- [ ] Dona Marta: aliança que abre conversas novas aos poucos.

- [x] O apê novo: com a chave, a mudança se faz pela porta; quarto limpo, sol em todo canto e 6 vasos. Feito em 22/12.

## Feito
- 23/12 (madrugada): **gestos e cenas polidos.** Fumar, varrer, lavar louça, passar café, regar, colher e embalar com som e partícula
  na hora do contato (`game/gestos.py`, `game/fx.py`); ele dá um passo até o vaso antes de cuidar dele; dorme deitado na cama ou no
  colchão; vídeos do PC, cartão da fatura e madrugada com arte nova; pote que esvazia de verdade; janela e lupa próprias no
  quartinho; avisos velhos não aparecem fora de hora e dinheiro passa na frente. Consertados: F9 com o vaso na mão, F5 com visita na porta.
  Depois: Ronnie parado de perfil e piscando, ícones da barra com volume, fotinhas no DarkChat, cenas da primeira venda e da Dona
  Marta com a vassoura, e as caras que as falas pediam (Ronnie, Antonio e Dona Marta) por cima do retrato animado (`tools/caras.py`).
  As passagens de tempo ganharam desenho (`cenas/transicao_0..3`), só na hora e na casa que ele mostra.
  No corredor, a porta da Dona Marta abre com ela no vão (`tools/porta_marta.py`); a calçada da mudança tem o Ronnie em cada fala.
- 22/12: **polida geral**, com um robô fotografando cada tela do dia 0 à casa nova: o "í" ganhou acento na fonte; aviso comprido quebra em
  linhas e nada passa por cima do objetivo; ações iguais viram uma linha ("Regar (3)"); a seta fica atrás dos textos; Esc ou E fecha a
  ajuda; objetivo próprio para "o Antonio saiu com a entrega" e "o Atravessador tá vindo". Quem fica zerado no prédio (do dia 3 em
  diante) pede uma moral ao Antonio, como na casa nova (`despejo._caixa`). Testes em `tests/test_polida.py`.
- 22/12: **o quartinho da borracharia é outra casa**: 5x5, móveis em outro lugar e o visual das cenas (`game/planta.py`, `tools/quartinho.py`).
- 22/12: **cenas animadas durante o jogo** (`game/cenas_vivas.py`): colheita, saída do atacadão, cartão quitado e HPS (apê e casa nova).
- **Jogo livre (22/12):** Quantum Bar, pragas e neem, gente do bairro na porta por 1 a 3 g, aba Casa na Loja (`game/casa.py`),
  corredor a pé até a Dona Marta (`game/corredor.py`) e flor de encomenda guardada para quem encomendou.
- **Segunda partida ao vivo do Ronan (21/12):** relógio 1 s = 1 min e T a qualquer hora; terra que dura o ciclo, sem adubo;
  regador comprado e pia; 9 slots e despensa; HUD sem moldura; movimento no lugar do cheiro e síndico insistente; janela que
  abre e fecha, com profundidade; R muda o vaso; passagem entre vasos na diagonal.
- **Partida ao vivo do Ronan (21/12):** batida na porta com som; janela no centro, nítida e livre para olhar; TuboVídeos com
  distração e ideia; objetivo no alto à direita; tesoura e saco grande na barra; plântula na lupa; ponto da planta obrigatório
  na 1ª colheita; água que baixa aos poucos e semente em terra seca; Q inspeciona tudo; segurar T acelera a espera; opções na
  escrivaninha; noite e manhã antes da demissão; Dona Marta só com o óleo pronto; prensado dá 2 ou 3 sementes.
- **Save automático** ao acordar e ao sair, "Salvar jogo" no menu, `tools/gerar_save.py --dia N` (21/12).
- **O jogador escolhe onde pôr o vaso**, no claro da janela; a Loja só vende vaso se sobrar para a terra (21/12).
- **Os gatos da Dona Marta** (ideia do Ronan): no dia 4 três deles entram pela janela e se escondem no quarto; achar os três
  baixa o movimento (`game/gatos.py`, 21/12).
- **Arrumar o quarto** na espera do dia 1, com lixeira, geladeira e fogareiro (`game/quarto.py`, 21/12).
- 21/12: revisão dos 7 dias (`game/momentos.py`, luz do quarto pela hora); óleo da Dona Marta; genéticas famosas com planta
  própria; cenas de história com mais quadros (`game/cenas_anim.py`, `tools/ver_cenas.py`).
- 19/12: abertura nova: menu na janela com a cortina balançando (novo jogo, continuar, tela cheia, sair; Esc volta para
  ele, F11 troca a tela); o Ronnie entra no quarto, joga a mochila, vê que não tem nada e chama o Vitin; a Dona Marta bate
  enquanto ele espera o Antonio; o Antonio pede a localização antes; câmera já começa no quarto; cenas com ritmo
  (parado, pisca, bufa) em vez de loop (`game/cenas_anim.py`). Arte do Gemini: Ronnie de moletom no ônibus, no elevador
  e entrando no quarto, a cidade passando na janela do ônibus, a mesa vazia (`tools/cenas_abertura.py`).
- 19/12: Antonio, Atravessador e Galego olham para o Ronnie na conversa.
- 19/12: menu Opções (música) > Vídeo (tela cheia e resolução), guardado em `saves/opcoes.json` (`game/video.py`).
- 19/12: Atravessador redesenhado no traço dos outros (`retrato_anim.py --corte 1 --margem 4 --escala 0.85`).
- 21/12: lote 1 do Ronnie (`tools/ronnie_lote1.py`): sentado no PC de verdade (sai a montagem), de moletom andando de costas e
  tirando o moletom na chegada. Missão de inspecionar não trava sem prensado (saco vazio na escrivaninha); a Loja segura
  o dinheiro do tijolinho e o das compras do dia 2.
- 21/12: lote 2 (`tools/ronnie_lote2.py`): 2º quadro de comemora e ansioso; o moletom vai para a cama na chegada. Textos
  que sobem se empilham acima da dica [E]; painel da planta abaixo do aviso do DarkChat.
- 21/12: minijogo de embalar na mesa (`game/embalar.py`): saquinho na balança, 1 bud inteiro dentro (1 bud = 1 g = 1 zip lock), zíper, caixa; tempo e
  recorde. E faz um saquinho inteiro. Arte do Gemini em `assets/png/embalar/` (`tools/embalar_arte.py`); `tools/testar_embalar.py`
  abre só o minijogo. Saquinho voa até a caixa, sequência de acertos.
- 24/12: o fim da demo virou cena com o boneco (`game/olho_magico.py`), e a Dona Marta dança com a vassoura (`game/vassoura.py`). Lugares em
  `tools/luz_fim.py`.
- 24/12: a primeira colheita jogada, bud por bud (`game/poda.py`); peso nos gestos de regar, plantar, colher e adubar; vento na cortina e
  manias do Ronnie parado (`game/vida.py`).
- 21/12: fim da demo abre com o comprador pelo olho mágico (arte nova do Gemini em `cenas/fim_demo.png`) antes do resumo.
- 22/12: cartão "Missão nova" no canto (`ui.draw_missao`, textos em `roteiro.EXPLICA`), no lugar da faixa do meio da tela.
- 22/12: varrer o quarto (`game/quarto.py`, `procedural.montinho` e `vassoura`) e aviso de mensagem nova dentro do PC (`PCScene.avisar`).
- 22/12: **a cena da chama** (`game/chama.py`): poses do Gemini cortadas por `tools/prancha.py`, fogo, aura, raios e câmera por código, música
  própria (`tools/compor_chama.py`). `tools/ver_chama.py` abre só a cena ou grava uma folha de quadros. Antes dela, a delegacia e a Lei Seis Pés.
- 22/12: **o despejo** (`game/despejo.py`): a demo acaba com o síndico no olho mágico; no jogo completo o Ronnie recomeça num
  quartinho em cima de uma borracharia. Vaso sem planta pode ser guardado (R duas vezes). Arte nova: `fim_demo` e `mudanca`.
- 22/12: **a escada da casa nova**: varal usado, HPS e segundo vaso, com meta e cartão de missão em cada degrau (`despejo.PASSOS`).
- 19/12: meta da HPS vira "Ter 3 vasos" (dia 7); faturar $ 400 passa para o dia 6. O guia sugere o 3º vaso antes da HPS.
- 19/12: arte do Gemini no jogo: cenas do atacadão, ônibus, sementes, demissão, contas e carta do banco; retrato do
  Atravessador; cama desarrumada; mochila; ícones Vídeos e Banco; saquinhos da mesa de embalar.
- 19/12: ritmo: chat no tempo de quem digita (E adianta), avisos na ordem, dias 1 e 2 começam com o Antonio batendo,
  tempo acelerado quando só dá para esperar (12x no roteiro, 6x depois).
- 19/12: a Dona Marta só compra se o Ronnie for até a porta dela; tutorial do cultivo em 5 cartões no dia 1.
  `tools/ver_bot.py` mostra o bot jogando numa janela.
- 18/12: economia nova (5 cores, preço e gramas fixos, cor pela luz, sem timer, só colhe com tesoura), roteiro dos dias
  0 a 3, cartão que vira dívida, embalar, Atravessador, dormir na cama (o dia só vira dormindo).
- 18/12: começo novo (sem vaso e terra; Antonio lembra do Ronnie do atacadão; zip lock do tijolinho), história na janela depois do 1º baseado, tempo 3x (1 dia = 8 min), app Vitrine (pedidos só do que está anunciado, depois da 1ª colheita).
- 18/12: roda do mouse escolhe o alvo (vasos, PC, fumar) com a borda amarela; barra com 8 slots fixos, item só quando tem.
- 18/12: arte do Ronnie sentado do Gemini recusada (de perfil, fora da câmera do jogo): voltou a montagem de costas. `tools/ronnie_sentado.py` fica para uma folha nova.
- 18/12: arte do Gemini no jogo: planta de perto (15), buds (12), folhas (8, com ácaro/fungo/mofo ainda sem
  mecânica), lupa maior com cabo e fundo; janela do quarto igual à de perto; ícones do PC (DarkChat, Loja, Desligar);
  ícones das contas e as cenas (intro, elevador, fim da demo) prontos em assets, ainda sem uso. Conversores em tools/.
- 18/12: Ronnie senta na cadeira virada pro PC (montada da arte da cadeira + sprite de costas) antes de abrir o PC e
  levanta depois; dica [Q] janela perto da janela. Versão de navegador (pygbag) na branch `web`, ainda sem merge.
- 17/12: música de fundo da pasta `musica/` (M/N). Porta que abre quando batem; janela de perto em 8 horários;
  12 ícones da Loja. Começo com o Antonio no DarkChat ($100, tijolinho $70), ciclo de ~1 dia, rega na mudança de
  fase, adubo e terra por ciclo, vaso vazio, Loja em abas. Varal de cura como item da Loja. Qualidade em 4 cores.
  Janela grande com feixe de sol no 1º vaso. Ações do Ronnie em 4 quadros. Piso e paredes do Gemini. Demo pelo
  GitHub Actions (tag `demo-*`).
- 16/12: retratos animados do Gemini (Ronnie, Marta, Antonio, comprador); Ronnie do quarto do Gemini; móveis e
  plantas do Gemini; história da demo (HISTORIA.md); demo de 7 dias e gerador do .exe.
- 03/12: protótipo, quarto com PC de tubo, DarkChat (pedidos, motoboy, reputação, calor), Loja pelo correio,
  encontros no quarto com cena de diálogo, modo inspeção (Q) com lupa e diagnóstico, conferidor de arte.
- 21/12: economia mais rápida. Rescisão de $ 105 na demissão (2º vaso + terra); preço do cliente +50% (verde $ 30/g);
  atravessador paga 1/3 (verde continua $ 10/g); meta de faturar subiu para $ 1.500. Pensamentos e falas viram legenda
  centralizada com fundo translúcido (`historia.legenda`).
- 21/12: `docs/DIRECAO.md` (pilares propostos, ritmo, regras de dica, checklist da demo, acessibilidade), resumo de
  skills públicas de game design. Sigla junto da cor da qualidade no estoque (Vm, Vd, Az, Rx, Ou) por causa de daltonismo.
  `tools/grade_pixel.py`: tabuleiro para o Gemini desenhar na grade do jogo e leitura casinha por casinha.
- 21/12: feito o que saiu de DIRECAO.md: previsão "pronta ~20h" na espera e "fica pronta de madrugada: durma pra colher
  cedo" (seta na cama); dica para quem fica parado no mesmo objetivo (45 s o cartão pisca, 90 s vem a dica escrita, no
  máximo 3 vezes); meta nova no fim "Comprar a lâmpada HPS" (bot: dia 5 ou 6); o buraco do dia 3 às 7h era o pulo da
  cena da demissão, não espera (bot corrigido).
- 21/12: teste do tabuleiro deu certo: a HPS nova (acesa e apagada) saiu do Gemini na grade do jogo e entrou no quarto.
  Próximos candidatos pelo mesmo caminho: a cama e a LED, que hoje foram reduzidas com borrão.
- 21/12 (tarde): skills de game design e pixel art instaladas em `~/.claude/skills`. Auditoria completa em
  `docs/DIRECAO.md` §6. Feito: `tools/limpar_arte.py` (tira a borda magenta e reduz a paleta, quadros da mesma animação
  dividem a paleta), HPS e LED refeitas no tabuleiro de 128x64 (pixel do Ronnie), luz no piso com a cor da lâmpada,
  Opções > Texto grande e Efeitos sonoros. A folha antiga do Ronnie de moletom (`player.png`) saiu.
- 21/12 (noite): revisão de sensação em `docs/SENSACAO.md` (skill juice-scan). Feitos: sons em 3 tons sem repetir,
  dinheiro do HUD subindo contando (claro quando entra, vermelho-claro quando sai), Opções > Movimento reduzido, Texto
  grande também no objetivo e no DarkChat. Para depois: brilho quando a planta muda de fase; a 1ª colheita como momento
  marcante.
- 23/12: **pixel art de verdade** em todas as cenas (`tools/pixelar.py`; a redução suave borrava tudo) e `checar_arte` recusa imagem borrada.
  **Fichas dos personagens** (`tools/personagens.py`, `docs/personagens/`): pedido pronto e conferência rosto a rosto. Cabelo do Ronnie
  corrigido em 27 quadros de 7 cenas.
- 23/12: **o sonho do Ronnie** (`game/sonho.py`, 27 batidas, 83 s, 6 pranchas do Gemini): toca na noite da 2ª visita do síndico pela vaga.
  A conversa nova está em `game/sindico.py`, e a música de cena virou a classe `chama.Trilha`, usada pelas duas cenas.

## Luz moderna (23/12)
- Feito: mapa de luz, sombras, luar, interruptor.
- Falta: fumaça e poeira que acendem na luz; corredor; relevo nos objetos (só se o resto agradar).
