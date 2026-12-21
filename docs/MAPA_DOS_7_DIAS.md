# Mapa dos 7 dias

O bot `tools/bot_7dias.py` joga a demo inteira sem janela, só seguindo o guia (`game/guia.py`), com o jogo de verdade
rodando quadro a quadro. Cada hora do jogo vira um quadradinho:

- **verde**: o jogador fez algo;
- **amarelo**: aconteceu algo (correio, pedido, alguém na porta);
- **vermelho**: nada para fazer e nada acontecendo;
- **azul**: madrugada.

![mapa](mapa_7dias.png)

Nem todo vermelho é espera de verdade: no dia 0 o jogo só começa às 19h, depois das 20h o bot vai dormir e na manhã do
dia 3 o Ronnie está no trabalho. Nas outras horas vermelhas o tempo corre sozinho, 12x (6x se alguém chamou).

Para gerar de novo (a partir da pasta do projeto):

```
.venv\Scripts\python tools\bot_7dias.py --mapa docs\mapa_7dias.png     (uma partida, com o mapa)
.venv\Scripts\python tools\bot_7dias.py --sementes 8                   (oito partidas, só os números)
.venv\Scripts\python tools\ver_bot.py                                  (assistir o bot jogando)
```

## Como está (21/12/2026, 5 partidas seguindo o guia)

| O que o bot mede | Antes da revisão | Agora |
|---|---|---|
| Duração estimada | 47 a 51 min | 35 a 39 min |
| Dias 5, 6 e 7 (cada um) | 8 a 11 min | 3 a 7 min |
| Maior espera seguida no quarto | 13 s | 17 s, no dia 2, com o Vitin chamando no chat (sem opção: 8 s) |
| Opcionais feitos | não existiam | 12 a 17 por partida |
| Critério de aceite | 4 de 5 | 5 de 5 |
| Metas | 9 de 9 | 9 de 9 |

A duração soma o relógio do jogo com o tempo parado (ler, PC, embalar), estimado para uma pessoa. É estimativa: falta
cronometrar alguém jogando.

## Momentos opcionais

| Dia | Hora | O que acontece |
|---|---|---|
| 1 | tarde | o Vitin quer saber se ele sobreviveu à sexta |
| 1 | noite | o gato da Dona Marta na porta |
| 2 | noite | o Vitin sofrendo pela segunda-feira |
| 3 | noite | o Vitin conta do moleque que entrou no lugar dele, e lembra da resposta do sábado |
| 4 | dia | ligar pro banco e chorar um desconto |
| 5 | dia | o que o Antonio fala pro porteiro da frente (mexe no calor) |
| 6 | dia | guardar uma caixa do Atravessador |
| 6 | fim da tarde | bolo da Dona Marta, para quem foi gentil com ela |
| 7 | manhã | o que tinha na caixa |
| 7 | tarde | alguém andou perguntando onde ele mora (o comprador das 18h) |
| todos | manhã, tarde e noite | um pensamento diferente na janela (Q) |

## O que mudou desde 18/12

Na versão anterior todo jogador travava no dia 2: a colheita na janela dava prejuízo, vender pedia dinheiro adiantado e
quase não chegava pedido. A economia nova resolveu os três: gramas fixas por genética, corrida do Antonio descontada do
pagamento do cliente e pedidos que acompanham o que está embalado. As decisões estão em [DECISOES.md](DECISOES.md).
