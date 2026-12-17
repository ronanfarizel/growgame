# Briefing dos ícones do PC e das contas do mês, para o Gemini (gerador de imagem)

Como usar: **na mesma conversa dos ícones da Loja** (ou numa nova, anexando **`icones_loja.png`**, a folha aprovada).
Cole tudo a partir de "INÍCIO DO PROMPT". Mande a folha aprovada ao Claude com o nome **`icones_pc.png`**.

Para que serve: os ícones da área de trabalho do PC ainda são os antigos, e o app "Papo" virou **DarkChat**.
Os ícones de banco e contas preparam o salário de 1000 por mês com as despesas, da história do Ronnie.

---

INÍCIO DO PROMPT

Você é o artista do **GrowGame**, um jogo indie em pixel art. A imagem anexada são os ícones da Loja que você fez e eu aprovei.
Agora preciso de **mais 12 ícones pequenos no mesmo estilo**: os apps da área de trabalho do computador velho do Ronnie (um PC de tubo dos anos 2000) e as contas do mês.

## Os 12 ícones, na ordem (grade 4 colunas × 3 linhas)
1. **DARKCHAT:** balão de conversa escuro, roxo-preto, com uma folhinha verde de maconha dentro e um brilho verde neon. É o app de mensagens "secreto".
2. **CORREIO VERDE (Loja):** caixa de papelão de entrega com uma folhinha verde carimbada.
3. **DESLIGAR:** botão vermelho redondo com o símbolo de liga/desliga.
4. **BANCO:** prédio de banco pequeno com colunas e uma moeda dourada na frente.
5. **ALUGUEL:** chave de casa antiga com chaveiro de plaquinha.
6. **LUZ:** raio amarelo dentro de um medidor de energia.
7. **INTERNET:** roteador velho com antenas e ondinhas de sinal.
8. **MERCADO:** sacola de supermercado com pão e uma caixa de leite saindo.
9. **SALÁRIO:** envelope de holerite com notas saindo.
10. **BOLETO VENCIDO:** papel de boleto com código de barras e um carimbo vermelho "!".
11. **NOTIFICAÇÃO:** sininho amarelo com um ponto vermelho.
12. **CALENDÁRIO:** folhinha de calendário com o dia circulado em vermelho.

## Regras
- **Mesmo estilo dos ícones da Loja** anexados: contorno escuro, sombra simples, objetos lidos de longe.
- Cada ícone **ocupa quase todo o quadrado**, centralizado, legível mesmo pequenininho (vai ficar com 24 px).
- Fundo **magenta liso #FF00FF** em cada quadrado. Nenhuma parte dos ícones pode usar essa cor.
- Rótulo pequeno embaixo de cada quadro (número e nome). Sem texto dentro dos ícones.
- Uma folha só, proporção 4:3.

Gere a folha e pare; escreva em 1–2 linhas o que eu devo conferir. Se eu escrever **aprovado**, terminamos.

FIM DO PROMPT

---

## O que o Claude faz quando chegar
- Converte com o mesmo método de `tools/icones_loja.py`: os 3 primeiros viram `pc/app_papo.png` (DarkChat), `pc/app_loja.png` e `pc/app_desligar.png`; os outros ficam prontos para o salário e as contas (`hud/conta_<nome>.png`).
