# Roadmap do GrowGame

Antes de pegar uma tarefa, ponha seu nome nela (`[Ronan]`, `[<amigo>]`) no seu pull request.
Ao terminar, mova para **Feito** com a data. Regras em [AGENTS.md](../AGENTS.md).

## Demo redondinha (meta atual)
Pronta quando tudo isto estiver marcado:
- [ ] Jogar os 7 dias do começo ao fim sem erro, no .exe da demo (o "deu pau a demo" antigo nunca foi achado).
- [ ] Introdução curta antes do Antonio (quem é o Ronnie). *Precisa do OK do Ronan (HISTORIA.md).*
- [ ] Comprador na porta vira o evento do fim da demo (dia 7). *Precisa do OK do Ronan.*
- [ ] Antonio cobra +10% do pedido, pago pelo cliente (hoje $12 fixo do bolso do Ronnie). *Precisa do OK do Ronan.*
- [ ] Arte da inspeção do Gemini (planta de perto, buds, folhas, lupa) no lugar da provisória.
- [ ] Ícones do PC do Gemini (DarkChat, Loja, Desligar).
- [ ] Janela do quarto igual à janela de perto (aberta).
- [ ] Efeitos sonoros (porta, rega, DarkChat, moeda) e uma música original.
- [ ] Testada por alguém que nunca jogou (entende o que fazer sem ajuda?).

## Arte esperando o Gemini (briefing pronto em docs/)
- [ ] INSPECAO_PLANTAS → `perto_prensado/rapida/lenta.png`
- [ ] INSPECAO_LUPA → `lupa_buds/folhas/moldura.png` (inclui pragas: ácaro, fungo, mofo)
- [ ] JANELA_QUARTO → `janela_quarto.png`
- [ ] RONNIE_SENTADO → `ronnie_sentado.png` (cadeira virada pro PC, 2 quadros; hoje é montagem no código)
- [ ] APPS_PC → `icones_pc.png` (inclui banco e contas, para o salário)
- [ ] CENAS → `intro.png`, `elevador.png`, `fim_demo.png`

## Código (depois da demo ou se sobrar tempo)
- [ ] Colheita pela lupa: tricomas leitosos = melhor; cedo rende menos; âmbar vira outro produto.
- [ ] Pragas: umidade alta traz ácaro, fungo, mofo (arte no briefing da lupa).
- [ ] Salário de 1000/mês e contas fixas (HISTORIA.md). *Precisa do OK e dos valores.*
- [ ] Dona Marta: cena do elevador e "paciente medicinal" (arte no briefing CENAS). *Precisa do OK.*
- [ ] Ideias em aberto (Ronan decide): tenda de cultivo, segunda sala (`assets/alternativas/sala_cultivo/`).

## Feito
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
