# Decisões de design (e por quê)

Coisas que o Ronan decidiu e que um agente novo não adivinha. **Não mude nada daqui sem falar com ele.**
Decisão nova entra aqui, com data, no mesmo pull request que a implementa.

## Jogo
- **O jogo abre num menu**: a janela com a cortina balançando, sem nada de "observar", e as opções à direita (novo jogo,
  tela cheia). Esc no quarto volta para ele. (19/12)
- **Ninguém aparece do nada no começo.** Primeiro o Ronnie entra, joga a mochila e vê que não tem nada para fumar; a
  Dona Marta só bate depois. O pensamento "sexta, finalmente relaxar" vem quando o tijolinho chega. (19/12)
- **Fora do trabalho o Ronnie não usa uniforme**: moletom, jeans e tênis, tudo escuro. (19/12)
- **O Antonio pede a localização antes de dizer que está perto.** Conversa de gente, sem pular etapa. (19/12)
- **O jogo é difícil e as coisas demoram a liberar.** Pouco dinheiro, pouca rep no começo, sem limite de pedidos
  abertos (a raridade vem da reputação). Na dúvida, mais lento e mais caro. (03/12, 17/12)
- **Economia escassa, estilo tycoon, em que dá para sentir o progresso.** Começa com **$ 70**, exatamente o tijolinho.
  Todo ciclo lucra, mesmo vendendo ao Atravessador. (18/12)
- **Preço e gramas fixos.** Sem variação de mercado. Cada genética rende sempre o mesmo (prensado 10 g, rápida 10 g,
  lenta 22 g). Crescer vem de mais vasos, luz melhor e varal. (18/12)
- **Qualidade em 5 cores**: vermelha, verde, azul, roxa, dourada. **A cor vem da luz da floração**: janela = verde, HPS =
  azul, LED = roxa. Descuido (sede, escuro) só atrasa a planta. (18/12)
- **Dourada só curando uma roxa no varal.** Cada lote sobe uma cor só, uma vez. O varal é um ITEM DA LOJA, não um objeto
  no quarto (o Ronan foi enfático), e libera depois da 1ª colheita azul. (17/12, 18/12)
- **Sem timer nem ciclo de luz.** A planta cresce só com o tempo. (18/12)
- **Só colhe com a tesoura de poda.** (18/12)
- **Na demo a planta não morre**; a regra de morte volta no dia 8. (18/12)
- **Plantar e colher em menos de 1 dia de jogo** (prensado 12 h, rápida 10 h, lenta 20 h). (17/12, 18/12)
- **Rega só na mudança de fase**, 2 vezes por ciclo. **Vaso vem vazio**: terra vegetal (1 colheita) ou super solo (3). (17/12, 18/12)
- **A terra dura o ciclo inteiro e não existe adubo.** (Ronan, 21/12)
- **Loja em categorias**: Agricultura e Grow. (17/12)
- **O dia só vira quando o Ronnie dorme.** Acordado, o relógio para às 5h, e a madrugada ainda conta como o dia
  anterior. (18/12)
- **O cartão de crédito é um desafio único, não uma mecânica recorrente.** Vaso, terra e tesoura dos dias 0 e 1 vão para
  a fatura; a carta chega no dia 4 e a dívida sobe 10% por dia até quitar. (18/12)
- **Antonio cobra $ 30 fixos por corrida**, descontados do que o cliente paga. **Pedido do DarkChat: no mínimo 5 g**, e
  só do que está anunciado e embalado (1 bud = 1 g = 1 zip lock). (18/12)
- **O Atravessador paga um terço do preço do cliente e só vem uma vez por dia.** (18/12; era metade até 21/12)
- **Na demissão (dia 3) cai uma rescisão de $ 105**, exatamente o 2º vaso com terra; a fatura do cartão se paga com as
  vendas. O cliente paga mais (verde $ 30/g) para o jogo não ficar lento. O 1º cliente é sempre o Vitin. (21/12)
- **A Dona Marta nunca vem pedir**: o Ronnie nunca contou que vende. É ele que vai até a porta oferecer. (19/12)
- **O jogo guia o jogador pelos diálogos dos dias 0 a 3**, e o tempo corre mais rápido quando só dá para esperar, para
  não ficar massante. (19/12)
- **As metas da demo acabam em "Ter 3 vasos" e "Comprar a lâmpada HPS".** Em 19/12 a HPS saiu porque o dinheiro não
  chegava; com a economia de 21/12 ela cabe no bolso no dia 5 ou 6 e fecha a semana com um degrau a mais. (19/12, 21/12)
- **O app de mensagens se chama DarkChat** (antes Papo, antes Feira). (17/12)
- **Encontros presenciais** (gente que bate na porta) são cena de diálogo com retratos, estilo Dave the Diver; o
  DarkChat é texto. A porta abre antes da conversa. (03/12, 17/12)
- O jogador se chama **Ronnie** ("Ronnie The Dealer"). Personagens, roteiro e ideias para depois:
  [HISTORIA.md](HISTORIA.md).

- **É sempre uma lâmpada para uma planta**, cada uma com a sua estrutura. Nada de tenda nem de mecânica de cheiro. (21/12)
- **Na tela a qualidade é só uma estrela colorida**, sem número nem nome: vermelha, verde, azul, roxa, dourada. Luz melhor
  e varal sobem um nível por vez. (21/12)
- **Na lupa, folha no vegetativo e flor na flora.** Com flor, a folha não aparece mais. (21/12)
- **As genéticas do site são as lendárias de verdade:** OG Kush, Sour Diesel, Green Crack, Colombian Gold, Green Poison
  (pedidas pelo Ronan), White Widow e Purple Haze. Rendimento, tempo e preço são só do jogo. (21/12)
- **Tricoma leitoso é transição; âmbar é a hora de colher.** (21/12)
- **Dica de tutorial só na hora da ação**, uma vez, sem explicar antes. A vista da janela não tem painel. (21/12)
- **No DarkChat o botão mostra um resumo**; a mensagem inteira aparece na conversa. (21/12)
- **Espera tem sempre uma opção, nunca uma obrigação:** os momentos (`game/momentos.py`) duram segundos, somem quando o dia
  vira e não dão castigo. Novo momento: um item na lista `MOMENTOS`, com `curto` que caiba no botão. (21/12, revisão dos 7 dias)
- **1 segundo de verdade é 1 minuto do jogo, sempre**; só segurar T avança, a qualquer momento. (Ronan, 21/12) O guia junta as compras numa
  ida só à Loja; o Antonio conversa uma vez por dia; quem já embalou 20 fecha 5 por vez. (21/12)
- **O movimento cai 3 por hora** (era 2): com o ritmo novo saem mais entregas por dia, e o Antonio rodava demais. (21/12)
- **O vaso só vai onde bate sol**, e o jogador escolhe o quadrado; no escuro, só com lâmpada guardada. O jogo recusa o lugar
  que fecharia o caminho. (Ronan, 21/12)
- **Vaso sem terra não se vende:** a Loja só libera o vaso extra se sobrar dinheiro para a terra. (Ronan, 21/12)
- **Um prensado dichavado dá 2 ou 3 sementes**, para encher três vasos sem comprar. (Ronan, 21/12)
- **A água baixa aos poucos** e a semente nasce em terra seca. (Ronan, 21/12)
- **A Dona Marta só entra quando o óleo está pronto:** quem procura é o Ronnie. Ela não compra flor. (Ronan, 21/12)
- **A Vitrine só aparece no dia 3**; antes, a venda é com o Atravessador. (21/12)
- **Q inspeciona, E faz.** Vale para planta, janela, prensado e cama. (Ronan, 21/12)
- **Arrumar o quarto é opcional** e mostra a vida difícil: geladeira velha, fogareiro de uma boca. (Ronan, 21/12)
- **Uma partida só, salva sozinha** ao acordar e ao sair; no meio de uma conversa vale o último save. (21/12)

## Arte
- **O Ronnie tem que ser sempre o mesmo.** O boneco de moletom do Gemini não parecia ele; ficou com a cabeça do sprite do
  jogo. Roupa nova não muda rosto, cabelo nem barba. (19/12)
- **Na conversa, quem visita olha para o Ronnie.** (19/12)
- **Toda a arte é do Gemini (gerador de imagem).** Desenho por código não dá carisma: retratos feitos por código foram
  reprovados duas vezes. Código só faz arte provisória e efeitos (luz, noite, balanço). (16/12)
- **Use só as `folhas_brutas` dos zips do Gemini**, nunca os PNGs ou scripts processados que vêm junto. (16/12)
- Estilo único: o do Ronnie The Dealer vale para todos os personagens e cenários. (16/12)
- A janela de perto é a mesma janela do quarto; há briefing para deixar a do quarto aberta como a de perto. (17/12)
- **Sem covers de músicas com dono no repositório.** Música própria em `musica/` (ignorada pelo git) é por conta de
  cada um. (17/12)

## Processo
- **Push, tag e qualquer apagamento só com o "sim" de quem é dono.** Merge na `main` só por pull request revisado.
- A branch `arte/retratos` foi reprovada: não juntar.
- O repositório é **público**: nada de dado pessoal, senha ou arquivo de terceiros.
- **Sem moldura no HUD:** texto em negrito basta. Só os slots do inventário têm quadro. (Ronan, 21/12)
- **O regador se compra e se enche na pia.** (Ronan, 21/12)
- **Inventário de 9 slots, 20 por slot**, com a flor dentro dele; o que sobra vai para a despensa. (Ronan, 21/12)
- **Nada de cheiro no jogo.** O que chama o síndico é o movimento das entregas, e ele perturba bastante. (Ronan, 21/12)
- **A janela abre e fecha.** Aberta, o vaso na mão mostra os lugares com sol; fechada, não há marcação e o vaso vai em qualquer canto. Com lâmpada o sol não importa. (Ronan, 21/12)
- **A paisagem da janela fica parada**, como foi pintada: a profundidade com o mouse embaçava a vista e fazia os prédios escorregarem. (Ronan, 22/12)
- **O nome do comprador combina com o retrato** que aparece na porta. (Ronan, 21/12)
- **Quantum Bar não dá dourada:** dá a mesma roxa da LED e faz crescer 1,5x mais rápido. Dourada continua só com o varal. (22/12)
- **Praga é aviso, não armadilha:** só existe depois da demo, aparece mais em planta descuidada e dá 12 h para cuidar. (22/12)
- **O dinheiro grande do jogo livre vai para a aba Casa:** cada melhoria se compra uma vez e muda uma coisa do dia. (22/12)
- **A flor plantada para uma encomenda é dela:** não sai em outro pedido, na porta nem no óleo. (22/12)
- **O apê novo fica no mesmo prédio, dois andares acima:** o síndico, a Dona Marta e os clientes continuam na história. (22/12)
- **Sem atalho que faz o trabalho sozinho:** plantar não põe terra nem rega, regar é um vaso por vez e a Loja não tem "levar tudo". Testado e recusado pelo Ronan. (22/12)
- **Pedidos chegam em levas do dia 4 em diante (10h, 13h, 16h, 19h, 22h):** a mesma demanda, com menos idas ao PC. (22/12)
- **Cada apelido de comprador tem o rosto que combina** (`ROSTOS` em game/config.py). (22/12)
- **O PC liga também pela cadeira**, e com várias coisas ao alcance aparece a lista de ações: a roda do mouse escolhe, o E faz. (Ronan, 22/12)
- **Cozinha numa bancada só**, com pia embutida e fogareiro. (Ronan, 22/12)
- **Planta só fica pronta dormindo:** acordado ela chega a quase; a noite de sono termina. Rápida e prensado 1 noite, Lenta 2; noite com sede ou no escuro não conta. Uma colheita por dia, de manhã. (Ronan, 22/12)
- **No dia 2 ele planta, dorme e colhe no dia 3**, na volta da demissão. (22/12)
- **Missão secundária sem "se quiser":** enquanto espera, ela vira o objetivo da vez. Domingo de tarde: louça, café, Dona Marta com o açúcar, foto pro Antonio (game/tarefas.py). (Ronan, 22/12)
- **No inventário, flor solta é só o bud; embalada é o zip lock com o bud.** (Ronan, 22/12)
- **4 vasos cabem juntos no sol**, e o canto da geladeira fica livre. (Ronan, 22/12)
- **Entrega em lote:** pedidos marcados para o mesmo horário vão numa viagem só do Antonio. Conta uma saída para o síndico; a corrida continua por cliente e a blitz leva tudo. (Ronan, 22/12)
- **Óleo da Dona Marta: vender ou dar.** Vendendo, $ 200 e 1 semente de Santa Marta; dando de graça, 2 sementes. (Ronan, 22/12)
- **O síndico se apresenta uma vez só** e tem 12 visitas antes de repetir. (Ronan, 22/12)
- **Vaso em qualquer tile do sol:** dá para passar entre os vasos, então nenhum lugar é proibido por fechar caminho. (22/12)
- **Cliente só pede o que está anunciado.** As encomendas de genética que você não tem estão desligadas (ENCOMENDA_CHANCE = 0). (Ronan, 22/12)
- **Confiança por cliente (0 a 100):** entrega +8, cada grama de brinde +8 (até 2), furar -30. Sem o que ele pediu, dá para oferecer outra flor: ele responde na hora, e a chance depende da confiança. Se topar, paga pelo que vai. (Ronan, 22/12)
- **A flor de um pedido marcado fica reservada** e não sai na pronta entrega de outro. (22/12)
- **O despejo, na manhã do dia 8:** o síndico bota o Ronnie para fora e a cena final da demo é ele pelo olho mágico. O dinheiro vai todo na multa; planta, vaso e lâmpada no chão e o que está na despensa ficam. (Ronan, 22/12) O que vinha da Loja chega no endereço antigo: encomendar tudo na véspera não salva o dinheiro. (22/12)
- **O jogo não avisa do despejo.** Quem guardou vaso vazio (R duas vezes) e semente recomeça na frente. O síndico só dá pistas nos dias 5, 6 e 7. (Ronan, 22/12)
- **Quem saiu sem nada fala com o Antonio** e ganha 5 g de um pedido que o cara pagou e não recebeu. (Ronan, 22/12) O Vitin compra, e no quartinho já tem um vaso rachado: sempre dá para recomeçar. (22/12)
- **O fim é com a polícia:** o síndico no olho mágico com dois policiais atrás. A demo acaba aí. (Ronan, 22/12)
- **Lei Seis Pés (inventada para o jogo):** até 6 pés não é tráfico, é multa de $ 5.000. (Ronan, 22/12) O que ele tem paga uma parte; o resto fica no Banco, sem juros e sem prazo, para não travar o recomeço. (22/12)
- **O quartinho é do filho da Dona Marta,** dono da borracharia: favor temporário, a pedido dela. (Ronan, 22/12) O nome Marcão é provisório. (22/12)
- **Na casa nova, uma escada: varal, HPS, segundo vaso.** O canto é pequeno, então primeiro a flor vale mais e depois vem mais flor. O varal usado do Marcão custa $ 90 e já vem destrancado (na Loja do prédio continua $ 300, depois da 1ª ★3); a flor azul paga a HPS e o vaso. Quem salvou a lâmpada só precisa ligar. (Ronan, 22/12) Pelo robô, a escada sai no dia 12.
- **Cura em noites:** 1 noite para ★2 virar ★3, 2 para ★3, 3 para ★4 (`CURE_HOURS`). O que está no varal não se embala: antes o próprio guia mandava embalar e a cura se perdia. (22/12)
- **A cena da chama, antes de recomeçar:** estilo shounen, com a última semente de Santa Marta, que a Dona Marta deu. (Ronan, 22/12) A semente entra no inventário; personagem e poses são nossos, nada copiado de anime. Quem já tinha mudado vê a cena uma vez. (22/12)
- **Save que já passou do dia 8 não é despejado.** (22/12)
- **Lâmpada é item do inventário:** guardou o vaso, a lâmpada aparece num slot. Com ela na mão, E num vaso instala, e a que estava lá volta para o inventário. (Ronan, 22/12)
- **Mochila em cima da cama:** 15 slots de 20, E na cama abre (de dia ela vem antes da cama; de noite, depois). (Ronan, 22/12) No despejo ela vai junto; a despensa fica. (22/12)
- **Frasco e óleo da Dona Marta aparecem no inventário.** (Ronan, 22/12)
- **A roupa do chão não vai pro lixo:** ele deixa em cima da cama. (Ronan, 22/12)
- **Depois de tirar as coisas do chão, tem que varrer:** cada peça deixa um montinho de sujeira, um E por montinho. (Ronan, 22/12)
- **Dormiu no domingo, cai direto na cena das 4h50:** o quarto e o relógio não aparecem no meio. Vale também para a manhã do síndico. (Ronan, 22/12)
- **Missão nova é um cartão embaixo do objetivo,** com o que fazer e como. Some depois do tempo de ler, e a missão fica no canto de cima à direita com o nome dela, como uma quest. (Ronan, 22/12)
- **Mensagem nova do DarkChat aparece com o PC aberto:** bolinha no ícone, aviso no alto da tela e balão ao lado do relógio; os dois últimos se clicam. (Ronan, 22/12)
- **Os gatos da Dona Marta ficam deitados em pãozinho:** geladeira, travesseiro e lixeira. (Ronan, 22/12)
- **Cenas animadas nos momentos-chave** (`game/cenas_vivas.py`): primeira colheita, saída do atacadão, cartão quitado, primeira HPS (no apê) e HPS da casa nova. Curtas (até 18 s), uma vez por jogo, no meio do jogo, na hora em que a coisa acontece; Esc pula. (Ronan, 22/12) O que aparece na cena tem que ser igual ao do jogo: a HPS foi refeita porque não parecia a do quarto. (Ronan, 22/12)
- **O quartinho da borracharia é outra casa:** 5x5 (o apê é 6x6), móveis em outras posições e o visual das cenas: reboco rosa caindo, tijolo, piso de cimento, colchão no chão, pneus e janela de ferro. (Ronan, 22/12) As posições de cada casa ficam em `game/planta.py`. Lá só cabe vaso no sol, até 4, e sobra sempre uma volta livre em torno deles. A "Cama de verdade" da Loja aposenta o colchão. (22/12)
- **Sem dicas em placa no meio da tela:** eram feias e paravam o jogo. Quem ensina é o objetivo, o cartão de missão e a lupa. (Ronan, 22/12)
- **O gato fala primeiro:** quem está na porta é o Mingau, sentado, encarando. O Ronnie diz "Eai, gato", a Dona Marta pega ele e assume a conversa. (Ronan, 22/12)
- **Mensagem do DarkChat chega sozinha:** com o PC desligado, na área de trabalho ou em outra conversa. O número na lista conta só o que já chegou. (Ronan, 22/12)
- **A compra só entra no inventário depois do toc toc:** o Antonio bate, conversa e entrega na despedida. A segunda entrega do dia ele deixa na porta. (Ronan, 22/12)
- **Super solo e terra vegetal ficam em slots separados,** e enche o vaso a que estiver na mão. (Ronan, 22/12)
- **Os gatos voltam no colo:** achou os três, o Ronnie atravessa o corredor com um no colo, um na cabeça e um nas costas. O Fiapo pula no meio e tem que ser pego de novo. É o boneco do jogo com os gatos por cima (`game/colo.py`), nunca outro personagem. (Ronan, 22/12)
- **O corredor é livre:** qualquer hora, com ou sem óleo (última opção na porta). Com o óleo pronto a Dona Marta atende até de madrugada; sem ele, responde lá de dentro. (Ronan, 22/12)
- **O primeiro óleo é uma cena de química,** com óculos de natação e luva de louça (`cenas_vivas`, "oleo"). (Ronan, 22/12)
- **Olhar a janela não é missão:** já tem conteúdo de sobra. Q na janela continua valendo, só quando ele quiser. (Ronan, 22/12)
- **Caixa de 50 zip locks por $ 90,** na Loja a partir de 3 vasos: com quatro colheitas por dia eram 6 compras seguidas de 10. (22/12)
- **A demo dura uns 40 minutos.** A meta antiga era 30; não cortar regas nem visitas do síndico para encurtar. (Ronan, 22/12)
- **Arte do Gemini só entra como pixel art de verdade:** passa por `tools/pixelar.py` e é conferida ampliada. (Ronan, 23/12)
- **O cabelo do Ronnie é raspado baixinho, nunca topete.** Todo personagem tem ficha padrão em `docs/personagens/`, e o pedido ao Gemini sai dela. (Ronan, 23/12)
- **Um chat fixo do Gemini para o jogo todo,** em vez de um por cena. (Ronan, 23/12)
- **Tela cheia nítida:** em 1920x1080 o quadro não é mais suavizado inteiro; cada bloco de 2x2 vira 3x3 exato (`game/video.py`, `ampliar`). (23/12)
- **Câmera parada nas cenas:** sem tremor, sem zoom lento e sem balanço da imagem inteira. O movimento é da luz, das faíscas, da fumaça e da troca de desenho. (Ronan, 23/12)
- **Pixel fino nas cenas:** pixel de 1 em 640x360, 128 cores. O de 2 ficou serrilhado demais. (Ronan, 23/12)
- **A janela do quarto tem fundo:** a vista fica reta, atrás da parede, com o vão e o peitoril à mostra (`tools/janela_fundo.py`), e as paredes têm grossura (`procedural._espessura`). (Ronan, 23/12)
- **O gato no diálogo é menor que o Ronnie.** (Ronan, 23/12)
- **Ninguém desconfia de ninguém pela aparência:** roupa, óculos ou jeito de alguém não é motivo de medo nem piada. O medo da primeira venda é porque o Ronnie mal conhece o Antonio. (Ronan, 23/12)
- **Som das cenas fortes (cartão e semente):** corte em silêncio, um grave no quadro em negativo e uma explosão no grito. Um som limpo por momento, escolhido de ouvido pelo Ronan; camadas e som sintético foram testados e reprovados. (Ronan, 23/12)
- **O sonho do Ronnie** (`game/sonho.py`): na noite da 2ª reclamação da vaga da dona Cida ele sonha uma luta de anime com o síndico possuído. É homenagem ao Jujutsu Kaisen: a referência tem que ser reconhecida, mas nomes, rostos, marcas e sons são nossos. O herói é o Ronnie, os cortes do síndico acertam nele antes da virada, e ele acorda com o Mingau na cara. (Ronan, 23/12)
- **Teste não faz barulho nem abre janela:** `tests/conftest.py` desliga som e vídeo antes do pygame. (Ronan, 23/12)
- **Uma paleta só para o Ronnie do quarto** (`tools/paleta_ronnie.py`): todas as animações dividem as mesmas cores, e a cintilação entre quadros caiu cerca de 40%. Quadro novo dele: rode a ferramenta de novo. (23/12)
- **A prancha do Gemini continua sendo reduzida com suavização antes da paleta** (`tools/prancha.py`). Ler o original direto foi testado e deixou a borda serrilhada. (23/12)
- **Andar de lado com quadro de passagem:** `l_1` e `l_3` são a pose parada 1 px acima, entre as duas pernas abertas. Antes eram duas poses repetidas e ele patinava. (23/12)
- **Um jogo só:** gera-se apenas `dist/GrowGame` (`tools/gerar_exe.py --sem-zip`). A demo é o mesmo jogo com o corte no dia 8 (`--demo`) e só se gera quando for distribuir. (Ronan, 23/12)
- **Luz do quarto (`game/luz.py`):** cada lâmpada ilumina com a sua cor, em degraus com pontinhos; sombra no chão com o contorno de cada coisa; luar pela janela. Sem biblioteca nova. Dá para voltar à luz simples em Opções > Luz do quarto. (Ronan, 23/12)
- **Interruptor do lado da porta:** acende e apaga a luz do teto, no apê e no quartinho. Só ilumina: não muda a planta. O Ronnie apaga sozinho ao dormir. (Ronan, 23/12)
- **Na rua, depois do despejo, o Ronnie é o boneco do jogo (`game/rua.py`):** na ilustração ele ficava pequeno e perdia o rosto. Vale para outras cenas em que ele apareça pequeno. (Ronan, 23/12)
- **A saída do atacadão também é com o boneco, animada (`game/saida.py`):** o colete é pintado por cima do boneco (`game/colete.py`) e o braço se mexe por código: ele olha o crachá, joga na lata e ergue o rosto para o sol (a mão na testa tapava o olho nesse tamanho). (Ronan, 23/12)
- **As primeiras cenas também são com o boneco, animadas (`game/abertura.py`):** atacadão (leva a caixa e larga na pilha), vermelhão (mão na alça, a rua passando) e elevador (a porta abre e ele sai). Os lugares, a roupa e os passageiros são os das ilustrações antigas: ele pediu "100% fiel". Valem também nos cartões do dia 3. (Ronan, 23/12)
- **Sons da abertura:** gravações de verdade em CC0 (lista em `assets/trilha/efeito/LEIA.md`), um som limpo por momento: passos, caixa, suspiro, motor do ônibus, cabine, sino e porta. (Ronan pediu, 23/12)
- **O elevador é visto de perto:** a arte inteira fazia a cabine parecer uma sala e o Ronnie parecer pequeno. A tela mostra só o pedaço da porta e ele quase alcança o alto dela. A mochila faltava num quadro do passo (`moletom_l_0`): corrigido na arte. (Ronan, 23/12)
- **As cenas sentadas também são com o boneco, animadas (`game/salas.py`):** demissão, delegacia, sementes, contas, "1 hora depois" e o ônibus até a Dona Marta. O gerente e a delegada são bonecos no mesmo estilo. Continuam como desenho: cama desarrumada, carta, mesa vazia, ensacando, o óleo e as cenas épicas. (Ronan: "Passa as seis", 23/12)
- **A primeira colheita e a primeira venda também são com o boneco (`game/colheita.py`, `game/venda.py`, com a luz, a fumaça e as faixas em `game/cinema.py`).** O boneco tem poses próprias (de joelhos, sentado, de perto), sempre com a sola na linha do chão e sombra embaixo. A luz conta o tempo: na colheita, a tarde vira pôr do sol e noite; na venda, a lâmpada do corredor falha, a madrugada é a luz do monitor e o pagamento é dourado. Fumaça, brasa, chama e brilho são blocos na mesma grade do boneco: sem círculo liso, raio de sol girando, tela derretendo nem olho pintado por código. A câmera fica parada e o corte faz o trabalho. Faixas pretas em cima e embaixo, com a legenda na de baixo, para não cobrir o pé. Na colheita ele fuma uma pontinha e o olho vai de rosado a vermelho; isso não tira grama do estoque. (Ronan, 23/12)
- **O fim da demo e a Dona Marta com a vassoura também são com o boneco (`game/olho_magico.py`, `game/vassoura.py`).** O final conta a manhã do dia 8 inteira: a luz da viatura na parede, três batidas, três pares de pés embaixo da porta, o olho mágico, ele encurralado com as plantas que o jogador tem de verdade e a chave girando por fora. A mesma cena abre o despejo no jogo completo. Gente nova em cena é sempre boneco de corpo inteiro, cabeçudo: a primeira folha do síndico e dos policiais veio com cara de ilustração e foi recusada. (Ronan, 24/12)
- **A luz da viatura troca de cor devagar** (menos de uma vez por segundo) e fica parada com o movimento reduzido. (24/12)
- **A primeira colheita é jogada (`game/poda.py`):** cada E corta um dos 10 buds da planta de perto, ele cai numa bandeja e o som sobe um tom. Zip lock é só para embalar e vender (Ronan, 24/12). Só acontece na primeira colheita da vida; depois disso colher volta a ser um E só, para não cansar. (24/12)
- **Os gestos do quarto têm peso (`game/gestos.py`):** o corpo abaixa antes, inclina na hora da força e volta, com os pés parados. A duração de cada gesto não aumentou, porque eles se repetem o dia todo. (24/12)
- **O quarto se mexe quando ninguém faz nada (`game/vida.py`):** vento na cortina e três manias do Ronnie (olhar para os lados, bater o pé, se espreguiçar). É só desenho: não trava a mão, não vira o Ronnie de verdade e some com qualquer tecla ou com o movimento reduzido. (24/12)
