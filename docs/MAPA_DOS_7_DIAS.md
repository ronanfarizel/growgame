# Mapa dos 7 dias

O bot `tools/bot_7dias.py` joga a demo inteira sem janela, só seguindo o guia (`game/guia.py`), com o jogo de verdade
rodando quadro a quadro. Cada hora do jogo vira um quadradinho:

- **verde**: o jogador fez algo;
- **amarelo**: aconteceu algo (correio, pedido, alguém na porta);
- **vermelho**: nada para fazer e nada acontecendo;
- **azul**: madrugada.

![mapa](mapa_7dias.png)

Nem todo vermelho é espera de verdade: no dia 0 o jogo só começa às 19h, depois das 20h o bot vai dormir e na manhã do
dia 3 o Ronnie está no trabalho. Nas outras horas vermelhas o tempo corre sozinho, 12x no roteiro e 6x depois.

Para gerar de novo (a partir da pasta do projeto):

```
.venv\Scripts\python tools\bot_7dias.py --mapa docs\mapa_7dias.png     (uma partida, com o mapa)
.venv\Scripts\python tools\bot_7dias.py --sementes 8                   (oito partidas, só os números)
.venv\Scripts\python tools\ver_bot.py                                  (assistir o bot jogando)
```

## Como está (19/12/2026, 8 partidas)

| O que o bot mede | Resultado |
|---|---|
| Chega ao fim sem travar | 8 de 8 |
| Pedidos atendidos | 7 partidas com todos; 1 partida com 4 de 5 |
| Reputação caiu ou dinheiro ficou negativo | nunca |
| Quitou o cartão | dia 4, nas 8 |
| 2º vaso | entre o dia 4 e o dia 6 |
| Faturado | $ 540 a $ 940 |
| 3º vaso | 6 de 8: quatro no dia 7 e duas só na entrega da última noite |
| Dinheiro no fim | $ 5 a $ 100 |

O dinheiro termina curto de propósito: quase tudo vira vaso, terra e semente.

## Maiores esperas

| Quando | Horas do jogo | Por quê |
|---|---|---|
| Dia 1, 16h | 4 h | primeira planta crescendo (passa em segundos, a 12x) |
| Dia 2, 19h | 4 h | segunda planta crescendo |
| Dia 3, 7h | 6 h | o trabalho e a demissão (é um pulo de tempo) |
| Dia 5, 15h | 5 h | planta florindo, em 2 das 8 partidas |

## O que mudou desde 18/12

Na versão anterior todo jogador travava no dia 2: a colheita na janela dava prejuízo, vender pedia dinheiro adiantado e
quase não chegava pedido. A economia nova resolveu os três: gramas fixas por genética, corrida do Antonio descontada do
pagamento do cliente e pedidos que acompanham o que está embalado. As decisões estão em [DECISOES.md](DECISOES.md).
