# Briefing: abertura do jogo, versão 2 (Gemini)

Pedido do Ronan (19/12/2026): a abertura está "meio feiosa", em loop e com poucos quadros, e o Ronnie não pode estar de
uniforme no ônibus nem voltando para casa. Estilo, paleta e rosto: os mesmos das cenas já feitas (pixel art, contorno
escuro). Padrão em [GUIA_DE_ESTILO_ARTE.md](GUIA_DE_ESTILO_ARTE.md).

## Regras de todas as imagens
- Proporção 16:9, com moldura magenta #FF00FF fina em volta, **sem texto, sem logotipo e sem marca**.
- A faixa de baixo (20% da altura) fica calma: a fala do jogo cobre essa parte.
- **Roupa do Ronnie fora do trabalho, sempre igual:** moletom preto com capuz (capuz para trás), calça jeans escura,
  tênis preto, mochila preta nas costas. **Sem colete, sem crachá, sem luvas.** Mesmo rosto, cabelo e barba.
- Quadros da mesma cena: **enquadramento, cenário e corpo idênticos**. Só muda o que está escrito.

## Itens
| # | Nome | O que é |
|---|---|---|
| 1 | `abertura_onibus_a` | A cena do ônibus cheio de noite, com a composição atual (Ronnie em pé, mão na barra), de moletom. **Todos os vidros das janelas preenchidos de magenta #FF00FF liso**, sem reflexo: o jogo põe a cidade passando atrás. Olhos abertos, cansado. |
| 2 | `abertura_onibus_b` | Igual à 1, piscando (olhos fechados, cabeça no mesmo lugar). |
| 3 | `abertura_onibus_c` | Igual à 1, bufando (bochecha e boca, com um sopro pequeno). |
| 4 | `abertura_onibus_d` | Igual à 1, de olhos fechados e cabeça levemente baixa, lembrando da cidade antiga. |
| 5 | `abertura_cidade_noite` | Só a rua vista de dentro do ônibus: fachadas, lojas fechadas, postes e árvores à noite, de frente (sem perspectiva), chão embaixo. **A borda esquerda continua na direita**, para rolar sem emenda. Letreiros só com formas, sem letras. |
| 6 | `abertura_elevador_a` | A cena do elevador com a composição atual, de moletom e mochila. Olhos abertos, cansado. |
| 7 | `abertura_elevador_b` | Igual à 6, piscando. |
| 8 | `abertura_elevador_c` | Igual à 6, olhando para cima, para o visor do andar. |
| 9 | `abertura_mesa_vazia` | Vista de cima da mesa do computador, sem ninguém: teclado bege antigo, cinzeiro só com cinza, um saquinho plástico vazio e amassado, isqueiro, seda. Luz fraca da noite. Dá para entender que acabou tudo. |
| 10 | `ronnie_moletom_andar1` | Folha 4x2 de **sprites do jogo** (corpo inteiro, cabeça grande, fundo magenta liso), igual à folha do Ronnie de regata, mas de moletom escuro e mochila. Linha de cima: 4 quadros andando de frente. Linha de baixo: 4 quadros andando de costas (a mochila aparece). |
| 11 | `ronnie_moletom_andar2` | Folha 4x2: linha de cima, 4 quadros andando de lado para a direita. Linha de baixo: parado de frente, parado de frente respirando, parado de costas, parado de lado. |
| 12 | `abertura_atacadao_c` e `_d` | Dois quadros a mais da cena do atacadão (a atual, com uniforme): olhos fechados; e enxugando a testa com o antebraço. |

Entrega: zip com a pasta `folhas_brutas/`, PNG original, com os nomes acima.
