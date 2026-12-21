# Roadmap do GrowGame

Antes de pegar uma tarefa, ponha seu nome nela (`[Ronan]`, `[<amigo>]`) no seu pull request.
Ao terminar, mova para **Feito** com a data. Regras em [AGENTS.md](../AGENTS.md).

## Parou aqui (21/12, noite): partida do Ronan ao vivo
Tudo abaixo de "Feito" está no código, mas a suíte completa não rodou depois da última mudança: começar por ela.

Feito nesta leva: batida na porta com som; janela no centro, nítida e livre para olhar; TuboVídeos com distração e ideia; objetivo no canto de cima à direita; tesoura e saco zip lock grande na barra; lupa com plântula; régua do ponto e lupa obrigatória na 1ª colheita; água que baixa aos poucos e semente em terra seca; planta com sede também na inspeção; Q para inspecionar tudo; segurar T acelera a espera; menu de opções na escrivaninha; noite e manhã antes da demissão; Dona Marta só com o óleo pronto; prensado dá 2 ou 3 sementes.

Falta:
- [ ] Rodar a suíte e os bots. O bot distraído ficou preso em "Inspecione sua casa (3 de 3)", na cama com Q: descobrir por quê
- [ ] Save automático ao dormir e ao sair, e "Salvar jogo" no menu de pausa (hoje só F5/F9)
- [ ] Um save pronto no dia 4 para o Ronan
- [ ] Luz da janela: ao colocar o vaso, o chão mostra os quadrados que pegam sol; fora deles, só com lâmpada
- [ ] Arrumar o quarto numa espera: recolher latas, pizza e roupas e jogar na lixeira. No `quarto_tapete.png` elas já são peças separadas
- [ ] Geladeira humilde, fogareiro de uma boca e lata de lixo no quarto (arte pedida ao Gemini, não chegou)
- [ ] Arte que falta do Gemini: tesoura e saco grande 24x24 (usam os ícones da Loja), miniaturas dos vídeos
- [ ] DECISOES, HISTORIA e SENSACAO com as mudanças desta leva
- [ ] Gerar a demo nova

## Demo redondinha (meta atual)
Pronta quando tudo isto estiver marcado:
- [ ] Jogar os 7 dias do começo ao fim sem erro, no .exe da demo, com uma pessoa jogando. (O bot já termina pelo código.)
- [x] Introdução curta: atacadão, ônibus, elevador (19/12).
- [x] Comprador na porta como evento do dia 7 (18/12). A arte `cenas/fim_demo` ainda não é usada.
- [x] Corrida do Antonio: $ 30 fixos, descontados do pagamento do cliente (18/12).
- [x] Efeitos sonoros (18/12).
- [ ] Vídeo de cultivo de verdade, gravado pelo Ronan (`assets/video/cultivo`). Hoje é um provisório desenhado por código.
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
- [ ] Corredor jogável até a porta da Dona Marta. *Pedido do Ronan para depois.*
- [x] HPS como objetivo (meta do dia 6, feita em 21/12).
- [ ] Terceira lâmpada, a **Quantum Bar** (HPS → LED → Quantum Bar). *Ideia do Ronan (21/12), para depois.*
- [ ] Pragas: umidade alta traz ácaro, fungo, mofo. Só praga com descuido derruba a cor e tira grama; a planta da janela sofre mais. A arte das folhas já existe.
- [ ] Compradores de 1 g batendo na porta.
- [ ] Dona Marta: aliança que abre conversas novas aos poucos.

## Feito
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
- 21/12: fim da demo abre com o comprador pelo olho mágico (arte nova do Gemini em `cenas/fim_demo.png`) antes do resumo.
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
