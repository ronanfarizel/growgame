# Roadmap do GrowGame

Dono de cada tarefa: **[Gemini]** arte, **[Claude]** código e animação, **[Ronan]** decisões e testes.
Regras em [AGENTS.md](../AGENTS.md). Atualize este arquivo ao terminar ou começar algo.

## Agora
- [ ] **[Gemini]** Arte do quarto: tarefas 7–12 do [briefing](BRIEFING_GEMINI.md) (piso, paredes, cama, PC,
  cadeira, tapete, personagem fumando, monitor, ícones).
- [ ] **[Gemini]** Arte do modo inspeção: tarefas 13–17 (planta de perto, folhas, buds e tricomas, lupa, fundo).
- [ ] **[Claude]** Quando a arte da inspeção chegar: ajustar posição/escala da planta grande e da lupa se precisar.

## Depois
- [ ] **[Claude]** Colheita ligada à lupa: tricomas leitosos = melhor qualidade; cedo rende menos; âmbar vira
  produto diferente (outro tipo de comprador).
- [ ] **[Gemini]** Tarefa 26: ícones `hud/ziplock` e `hud/tesoura`.
- [ ] **[Gemini]** Textos da Feira: apelidos de compradores e mensagens curtas dos pedidos.
- [ ] **[Ronan]** Decidir: tenda de cultivo como upgrade? segunda sala (a arte da sala de cultivo já existe em
  `assets/alternativas/sala_cultivo/`)?

## Feito
- **[Claude]** Feira de verdade (`game/orders.py`): pedidos chegam no PC (9h–23h); resposta com pronta entrega,
  horário (hoje à tarde/noite, amanhã de manhã/tarde) ou recusa; motoboy ($12, 1 h) leva e o comprador paga ao
  receber; reputação (entregar sobe, furar/desmarcar/ignorar desce) e calor (cada despacho esquenta; acima de 60%
  menos pedidos e risco de blitz). Atravessador compra tudo a 60%. Loja entrega pelo correio em 5 h; vende zip lock
  (1 por pedido) e tesoura (sem ela a colheita é na mão: -15% gramas e -1 estrela).
- Protótipo jogável, HUD, migração 64×96, arte do Gemini (tarefas 1–6), quarto com PC de tubo, prensado e
  animação de fumar, conferidor de arte (`tools/checar_arte.py`).
- **[Claude]** Modo inspeção (`game/inspecao.py`, `diagnose.py`, `inspect_art.py`): tecla **Q** perto de uma planta;
  planta grande balançando, lupa entra deslizando e alterna folha/bud (A/D), linha pontilhada até o ponto olhado,
  brilho da resina nos tricomas, diagnóstico real (folha: saudável/fome/sede/queimada/encharcada; tricomas:
  cedo/transparente/leitoso/âmbar) e dica do que fazer. Tempo parado enquanto inspeciona. Arte provisória por código.
