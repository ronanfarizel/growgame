# Briefing do que aparece na lupa (buds, folhas, pragas), para o Gemini (gerador de imagem)

Como usar: de preferência **na mesma conversa da planta de perto** (BRIEFING_INSPECAO_PLANTAS.md), depois que as 3 folhas forem aprovadas. Numa conversa nova, anexe **`perto_prensado.png`** e **`ambiente_prancha.png`**.
Cole tudo a partir de "INÍCIO DO PROMPT". São **3 folhas**; aprove uma de cada vez.
Mande ao Claude com os nomes **`lupa_buds.png`**, **`lupa_folhas.png`** e **`lupa_moldura.png`**.

Para que serve: na inspeção, a lupa mostra o bud (para saber se está na hora de colher) e a folha (para ver o que a planta tem).
O que já existe é desenho antigo feito por código. As **pragas** são novas: preparam o jogo para ácaro e fungo, que vão aparecer quando o quarto ficar úmido demais.

---

INÍCIO DO PROMPT

Você é o artista do **GrowGame**, um jogo indie em pixel art. Agora preciso do que o jogador vê **pela lupa**, bem de perto, no mesmo estilo das plantas que você já fez.

## Folha 1: BUDS (12 quadros, grade 4 colunas × 3 linhas)
Um bud (a flor da planta) bem de perto, de frente, ocupando o quadro. O que muda entre as colunas são os **tricomas** (as gotinhas de resina com cabecinha, como cogumelos minúsculos):
- Coluna 1 **CEDO:** bud pequeno, quase sem tricomas, pelinhos brancos e retos.
- Coluna 2 **TRANSPARENTE:** bud médio, tricomas como vidro, transparentes e brilhando.
- Coluna 3 **LEITOSO:** bud grande, tricomas **brancos leitosos**, opacos. (É o ponto certo de colher: deixe bonito.)
- Coluna 4 **ÂMBAR:** bud grande, tricomas **cor de mel/âmbar**, pelinhos laranja escuro, um pouco passado.

Linhas, uma por genética (a mesma cara das plantas de perto):
- Linha 1 **PRENSADO:** bud solto e pequeno.
- Linha 2 **RÁPIDA:** bud redondo, grosso e fechado.
- Linha 3 **LENTA:** bud comprido, rabo de raposa.

## Folha 2: FOLHAS (8 quadros, grade 4 × 2)
Uma folha de maconha inteira (7 pontas), de frente, ocupando o quadro:
1. **SAUDÁVEL:** verde vivo, firme.
2. **FOME:** amarelando de baixo para cima, veias ainda verdes.
3. **SEDE:** murcha, pontas caídas para baixo, verde opaco.
4. **QUEIMADA:** pontas marrons e secas, enroladas (excesso de adubo).
5. **ENCHARCADA:** verde escuro, inchada e curvada para baixo como garra (água demais).
6. **ÁCARO:** pontinhos amarelos/brancos espalhados e uma teia fina entre as pontas, com alguns bichinhos minúsculos.
7. **FUNGO:** manchas de pó branco (oídio) por cima da folha.
8. **MOFO NO BUD:** um bud com miolo cinza-marrom e pelinho cinza (bolor), para quando a umidade passa do ponto na floração.

## Folha 3: LUPA E FUNDO (2 quadros lado a lado)
1. **LUPA:** uma lupa de mão vista de frente, aro de metal grosso e cabo de madeira saindo para baixo à direita. **O vidro do meio é magenta liso** (vai ser recortado; o jogo desenha o bud ali dentro). Aro redondo e perfeito.
2. **FUNDO:** a parede do quarto (tábuas verticais verde-acinzentadas) desfocada e escura, com uma luz suave vindo de cima, para ficar atrás da planta grande. Sem objetos. Proporção 16:9.

## Regras para as 3 folhas
- Mesmo estilo de pixel art das plantas: contorno escuro, sombra simples, paleta do jogo.
- Cada quadro **quadrado** (menos o fundo), com o desenho centralizado e fundo **magenta liso #FF00FF** em volta. Nenhuma parte do desenho pode usar essa cor (exceto o vidro da lupa, de propósito).
- Rótulo pequeno embaixo de cada quadro com número e nome. Sem texto dentro dos quadros.

Comece pela **folha 1 (BUDS)**. Gere e pare; escreva em 1–2 linhas o que eu devo conferir.
Se eu escrever **aprovado**, faça a folha 2 e depois a 3.

FIM DO PROMPT

---

## O que o Claude faz quando chegar
- Buds → `inspecao/{default,rapida,lenta}_bud_<estado>.png` (160×160); folhas → `inspecao/folha_<estado>.png` (160×160), com os 3 novos estados (acaro, fungo, mofo) entrando na lista do jogo; lupa → `inspecao/lupa.png` (192×192, vidro transparente); fundo → `inspecao/fundo.png` (640×360).
- As pragas só aparecem no jogo quando a mecânica de umidade/pragas for feita.
