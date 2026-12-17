# Decisões de design (e por quê)

Coisas que o Ronan decidiu e que um agente novo não adivinha. **Não mude nada daqui sem falar com ele.**
Decisão nova entra aqui, com data, no mesmo pull request que a implementa.

## Jogo
- **O jogo é difícil e as coisas demoram a liberar.** Pouco dinheiro, pouca rep no começo, sem limite de pedidos
  abertos (a raridade vem da reputação). Na dúvida, mais lento e mais caro. (03/12, 17/12)
- **Começa com $100 e sem prensado**; o prensado vem do Antonio pelo DarkChat (tijolinho $70) e sobra só para o adubo
  comum. As falas da abertura são do Ronan: "Fala Antonio, tá com um tijolinho aí? Tô querendo dar uma relaxada esse
  fim de semana" / "Cara, eu tenho um aqui comigo de um cliente que deu pra trás, vou repassar pra você". (17/12)
- **Plantar e colher em ~1 dia de jogo**, para não ficar muito tempo parado só passando o tempo. (17/12)
- **Rega só na mudança de fase** (ao entrar na vega e na flora); **um adubo dura o ciclo** (~100% dos nutrientes),
  o premium dura 3 ciclos. (17/12)
- **Vaso vem vazio**: terra vegetal (padrão, 1 colheita, já vem 1) e super solo premium (3 colheitas). (17/12)
- **Loja em categorias**: Agricultura (adubo, tesoura, sementes...) e Grow (LED, vasos, terra). (17/12)
- **Qualidade em 4 cores de estrela**: vermelha (janela, a pior), verde (padrão, HPS), azul (LED, excelente),
  dourada (perfeita, só curando). (17/12)
- **Varal de cura é um ITEM DA LOJA, não um objeto no quarto** (o Ronan foi enfático). Libera só depois da 1ª
  colheita azul. **Cada lote sobe uma cor só, uma vez**: vermelha nunca chega a dourada. (17/12)
- **O app de mensagens se chama DarkChat** (antes Papo, antes Feira). (17/12)
- **Encontros presenciais** (gente que bate na porta) são cena de diálogo com retratos, estilo Dave the Diver; o
  DarkChat é texto. A porta abre antes da conversa. (03/12, 17/12)
- O jogador se chama **Ronnie** ("Ronnie The Dealer"). Personagens e histórias: [HISTORIA.md](HISTORIA.md). Os 6
  itens do fim da HISTORIA (salário/contas, Antonio +10% pago pelo cliente, cena do elevador da Marta, comprador na
  porta como evento do fim da demo, introdução) **ainda precisam do OK do Ronan** antes de entrar.

## Arte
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
