# Roadmap do GrowGame

Antes de pegar uma tarefa, ponha seu nome nela (`[Ronan]`, `[<amigo>]`) no seu pull request.
Ao terminar, mova para **Feito** com a data. Regras em [AGENTS.md](../AGENTS.md).

## Demo redondinha (meta atual)
Pronta quando tudo isto estiver marcado:
- [ ] Jogar os 7 dias do começo ao fim sem erro, no .exe da demo (o "deu pau a demo" antigo nunca foi achado).
- [ ] Introdução curta antes do Antonio (quem é o Ronnie). Arte pronta em `cenas/intro_0..3`. *Precisa do OK do Ronan (HISTORIA.md).*
- [ ] Comprador na porta vira o evento do fim da demo (dia 7). Arte pronta em `cenas/fim_demo`. *Precisa do OK do Ronan.*
- [ ] Antonio cobra +10% do pedido, pago pelo cliente (hoje $12 fixo do bolso do Ronnie). *Precisa do OK do Ronan.*
- [ ] Efeitos sonoros (porta, rega, DarkChat, moeda) e uma música original.
- [ ] Testada por alguém que nunca jogou (entende o que fazer sem ajuda?).

## Arte esperando o Gemini (briefing pronto em docs/)
- [ ] CENAS_PIXEL v3 → 16 imagens (intro_1a..4c, elevador, fim_demo_a/b): pixel art, só o Ronnie animado, cena 3 vista de dentro do quarto
- [ ] RONNIE_SENTADO v3 → `ronnie_sentado.png` (sprite de costas, pixel dos sprites; hoje é a montagem)
- Padrão de tudo: `docs/GUIA_DE_ESTILO_ARTE.md` (pacote `growgame_gemini_padrao.zip` com as referências)

## Código (depois da demo ou se sobrar tempo)
- [ ] Colheita pela lupa: tricomas leitosos = melhor; cedo rende menos; âmbar vira outro produto.
- [ ] Pragas: umidade alta traz ácaro, fungo, mofo (arte no briefing da lupa).
- [ ] Salário de 1000/mês e contas fixas (HISTORIA.md). *Precisa do OK e dos valores.*
- [ ] Dona Marta: cena do elevador e "paciente medicinal" (arte no briefing CENAS). *Precisa do OK.*
- [ ] Ideias em aberto (Ronan decide): tenda de cultivo, segunda sala (`assets/alternativas/sala_cultivo/`).

## Feito
- 18/12: começo novo (sem vaso e terra; Antonio lembra do Ronnie do atacadão; zip lock do tijolinho), história na janela depois do 1º baseado, tempo 3x (1 dia = 8 min), app Vitrine (pedidos só do que está anunciado, depois da 1ª colheita).
- 18/12: roda do mouse escolhe o alvo (vasos, PC, fumar) com a borda amarela; barra com 8 slots fixos, item só quando tem.
- 18/12: arte do Ronnie sentado do Gemini recusada (de perfil, fora da câmera do jogo): voltou a montagem de costas. `tools/ronnie_sentado.py` fica para uma folha nova.
- 18/12: arte do Gemini no jogo: planta de perto (15), buds (12), folhas (8, com ácaro/fungo/mofo ainda sem
  mecânica), lupa maior com cabo e fundo; janela do quarto igual à de perto; ícones do PC (DarkChat, Loja, Desligar);
  ícones das contas e as cenas (intro, elevador, fim da demo) prontos em assets, ainda sem uso. Conversores em tools/.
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
