# Sensação de jogo ("juice"): revisão de 21/12/2026

Feita com a skill `juice-scan` (scanner automático + leitura do código). O GrowGame é um tycoon calmo: tem espaço
simulado (o Ronnie anda no quarto) e acabamento de interface, mas **não tem controle em tempo real nem combate**. Por isso
os achados de "hit-stop", "pulo" e "acerto" do scanner são falsos positivos e foram descartados. Vale o que um jogo
aconchegante pede: cada ação do dia a dia tem que responder na hora, com som e imagem, sem cansar na 50ª vez.

## Momentos olhados (9)
| Momento | Onde | Retorno hoje | Falta |
|---|---|---|---|
| Andar | `game/scenes.py` `_walk_step` | animação de andar ligada à velocidade | nada (passo com som cansaria) |
| Regar, adubar, plantar | `scenes.py` `act` + `TOOL_GESTURES` | gesto de 4 quadros, som "rega", aviso | variação de tom |
| Colher | `scenes.py` (aviso "Colheu") | gesto, som "colher", texto flutuante | variação de tom |
| Embalar | `game/embalar.py` | bud pula, saco voa até a caixa, "zip", sequência "N seguidos" | **variação de tom**: o mesmo "zip" 10 vezes seguidas |
| Dinheiro entrando | `game/ui.py` `draw_top` | o número troca de uma vez | **contagem subindo e brilho** |
| Venda / pedido pago | `scenes.py` `update` | "comemora", som "moeda", aviso | variação de tom |
| Meta cumprida | `scenes.py` `_guia_step` | arpejo "meta", banner dourado, cartão pisca | nada |
| Menu | `game/menu.py` `mover`/`escolher` | som só ao escolher | nada (som ao mover seria ruído) |
| Batida na porta | `game/dialogo.py` | "TOC" tremendo com uma batida de madeira em cada um; só depois a porta abre | **opção de reduzir movimento** |

## Sugestões
**Feitas logo depois desta revisão (vitórias rápidas):**
- **S-01 Variação de tom** (`game/sons.py` `play`): cada som tem 3 versões (tom 0,94 / 1,0 / 1,06) e nunca toca a mesma
  duas vezes seguidas. Princípio: repetir a mesma amostra cansa o ouvido (P-11). Impacto 3, esforço 1.
- **S-02 Dinheiro que conta** (`game/ui.py` `draw_top` + `GameScene.update`): o número sobe até o valor novo em ~0,4 s e
  fica claro por 0,4 s quando entra dinheiro (vermelho-claro quando sai). Princípio: mostrar a mudança, não só o
  resultado (P-07). Impacto 3, esforço 1.
- **S-03 Movimento reduzido** (Opções): desliga o "TOC" tremendo e o balanço da seta do objetivo. Acessibilidade (P-18).

**Para depois:**
- **S-04 Planta mudando de fase** (feito em 21/12: estrelinhas, som "brota", "Floração!"/"Pronta pra colher!"; a 1ª colheita
  comemora com o arpejo de meta e o Ronnie comemorando) (`game/plant.py` → aviso em `scenes.py`): hoje o sprite troca calado; um brilho curto
  e um "bip" baixo quando o jogador está acordado. Esforço 2.
- **Momento marcante:** a primeira colheita (dia 2). Câmera fecha um pouco, os buds caem na gaveta um a um com o "colher"
  subindo de tom. Esforço 3.

## Exagero e acessibilidade
- Nada treme a tela inteira; não há flash de tela cheia. O cartão do objetivo pisca a no máximo 3 vezes por segundo.
- O único tremor é o "TOC" da porta, agora desligável em Opções > Movimento reduzido.
- Nenhum aviso depende só de som: todo som de alerta vem com banner ou texto.

## Não conferido
Volume relativo dos sons na máquina dele (o jogo gera os sons por código), sensação com mouse contra teclado, e a música
(a demo vai sem faixas).
