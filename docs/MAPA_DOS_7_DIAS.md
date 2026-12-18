# Mapa dos 7 dias

O bot `tools/bot_7dias.py` joga a demo inteira sem janela, só seguindo o guia (`game/guia.py`), com o jogo
de verdade rodando quadro a quadro. Cada hora do jogo vira um quadradinho:

- **verde**: o jogador fez algo;
- **amarelo**: aconteceu algo (correio, pedido, alguém na porta);
- **vermelho**: buraco (de dia, sem nada para fazer e sem nada acontecendo);
- **azul**: madrugada parada.

![mapa](mapa_7dias.png)

Para gerar de novo (cerca de 15 s por cenário):

```
.venv\Scripts\python tools\bot_7dias.py --cenario atual,rico --mapa docs\mapa_7dias.png
.venv\Scripts\python tools\bot_7dias.py --cenario todos          (todos os cenários de balanço)
```

## 1. O jogo de hoje trava no dia 2

Todo jogador cai nisso, não é azar:

1. O tijolinho custa $ 70. Dos $ 100 sobram $ 30, que pagam o vaso ($ 15) e a terra ($ 15). Sobra $ 0.
2. Na luz da janela (0,25) e sem adubo, a primeira colheita dá **cerca de 3 g de vermelha** (rende no máximo ~5 g).
3. A terra vegetal dura 1 colheita. Para plantar de novo, precisa de mais $ 15.
4. Para vender pelo DarkChat precisa de pedido de **no mínimo 5 g**, de **zip lock ($ 8)** e dos **$ 12 do motoboy**.
   Um pedido de 5 g de vermelha paga uns $ 15: depois do motoboy sobram ~$ 3.
5. O atravessador paga ~$ 3 pelos 3 g. Não dá para a terra.

Resultado: do dia 2 ao dia 7 não tem nada para fazer (é o vermelho do mapa).

Mesmo com dinheiro de sobra (cenário "rico"), o jogo colhe 277 g e vende só 45 g: chega **cerca de 1 pedido
por dia** com a reputação do começo (15). Falta procura.

### Cenários simulados (nada disso mudou no jogo, é só o bot)

| Cenário | Colheitas | Vendas | Dinheiro no fim | Metas |
|---|---|---|---|---|
| Jogo de hoje | 1 (3 g) | 0 | $ 3 | 3/7, trava no dia 2 |
| Terra vegetal dura 2 colheitas | 2 (6 g) | 0 | $ 8 | 3/7, trava no dia 3 |
| Começa com $ 160 | 3 (10 g) | 0 a 1 | $ 5 a 14 | 3 a 4/7, trava no dia 5 |
| Salário $ 120 nos dias 3 e 6 | 7 (24 g) | 0 | $ 0 | 4/7 |
| Antonio cobra 10% do cliente (roadmap) | 1 (3 g) | 0 | $ 3 | 3/7, igual ao de hoje |
| Antonio 10% + salário $ 250 no dia 4 | 4 (25 g) | 1 | $ 3 | 6/7 |
| Antonio 10% + terra 2 colheitas + pedido do tamanho da gaveta | 2 (6 g) | 1 | $ 5 | 4/7, trava no dia 4 |
| O mesmo + salário $ 150 no dia 4 | 5 (29 g) | 2 | $ 19 | 5/7 |
| Luz da janela em dobro (0,5) | 1 (6 g) | 0 | $ 7 | 3/7, trava no dia 2 |
| Janela em dobro + terra 2 colheitas | 4 (24 g) | 0 | $ 12 | 3/7 |
| Com $ 2000 (só para ver o ritmo) | 13 (277 g) | 8 (45 g) | $ 559 | 7/7 |

**O que os números dizem:** sozinho, nenhum ajuste resolve. São três travas juntas:

1. **Um ciclo na janela dá prejuízo:** colhe ~3 g (~$ 9) e gasta $ 15 de terra.
2. **Vender pelo DarkChat pede $ 20 de uma vez** (zip lock + motoboy), e o jogador nunca tem esse dinheiro sobrando.
3. **Pouca procura:** ~1 pedido por dia.

A decisão é tua. Os caminhos que mais mexem são o salário do atacadão (que já está na HISTORIA) e o Antonio cobrando
do cliente. Com eles, o terceiro ajuste mais forte seria o primeiro ciclo dar lucro: terra mais barata ou que dure
mais, ou a janela render mais. Cada combinação dá para testar no bot em 15 s antes de mexer no jogo.

## 2. Onde ficam os buracos (mesmo quando o dinheiro não trava)

| Buraco | Quanto dura | Por quê |
|---|---|---|
| Esperando o correio | 4 a 5 h, toda compra | `SHOP_DELIVERY_HOURS = 5` |
| Planta crescendo (semente/muda, pré-floração, floração) | 4 a 6 h, todo ciclo | só esperar; a lupa ajuda, mas não tem o que fazer |
| Madrugada (0h às 7h) | 7 h todo dia | pedido só das 9h às 23h, porta só das 9h às 21h; não dá para dormir |
| Visitas | quase nunca | a Dona Marta só vem com calor 35 (o calor não passa de ~15 no começo); o comprador na porta só com reputação 25 (dia 5 em diante no cenário rico) |

Depois do Antonio, **ninguém bate na porta** numa semana normal.

## 3. Ideias para encher os buracos (para o Ronan escolher)

- **Dormir na cama:** pula a madrugada até as 7h (a planta cresce enquanto isso). A cama já está no quarto e não faz nada.
- **Eventos marcados por dia**, que não dependem de calor ou reputação:
  - a Dona Marta no elevador (roadmap);
  - o salário e as contas (roadmap);
  - o comprador do fim da demo no dia 7 (roadmap);
  - uma ligação do chefe do atacadão.
- **Mais pedidos no começo:** um ou dois pedidos "de amigo" garantidos nos dias 2 e 3, para ensinar a Vitrine e o motoboy.
- **Correio mais rápido** ou um "frete expresso" mais caro.
- **Pragas** (já tem a arte; ficou para depois).
