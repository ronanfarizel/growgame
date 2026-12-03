# Roadmap do GrowGame

Dono de cada tarefa: **[Gemini]** arte, **[Claude]** código e animação, **[Ronan]** decisões e testes.
Regras em [AGENTS.md](../AGENTS.md). Atualize este arquivo ao terminar ou começar algo.

## Agora
- [ ] **[Gemini]** Arte do quarto: tarefas 7–12 do [briefing](BRIEFING_GEMINI.md) (piso, paredes, cama, PC,
  cadeira, tapete, personagem fumando, monitor, ícones).
- [ ] **[Gemini]** Arte do modo inspeção: tarefas 13–17 (planta de perto, folhas, buds e tricomas, lupa, fundo).
- [ ] **[Claude]** Modo inspeção (etapa 2), com arte provisória por código até a do Gemini chegar:
  - cena nova: perto de um vaso com planta, tecla **Q** (ou clique com a mão) abre a inspeção;
  - planta grande balançando; lupa alterna **folha** e **bud** (A/D), com animação de entrar e passear;
  - a folha mostra o estado real (saudável, fome, sede, queimada por adubo, encharcada);
  - o bud mostra os tricomas pela fase (cedo → transparente → leitoso no ponto → âmbar passou);
  - dica escrita do que fazer ("regue", "pare o adubo", "colha agora").

## Depois
- [ ] **[Claude]** Feira: pedidos de compradores com prazo, "calor" (risco de vender muito) e reputação.
- [ ] **[Claude]** Loja com entrega no dia seguinte.
- [ ] **[Gemini]** Textos da Feira: apelidos de compradores e mensagens curtas dos pedidos.
- [ ] **[Ronan]** Decidir: tenda de cultivo como upgrade? segunda sala (a arte da sala de cultivo já existe em
  `assets/alternativas/sala_cultivo/`)?

## Feito
- Protótipo jogável, HUD, migração 64×96, arte do Gemini (tarefas 1–6), quarto com PC de tubo, prensado e
  animação de fumar, conferidor de arte (`tools/checar_arte.py`).
