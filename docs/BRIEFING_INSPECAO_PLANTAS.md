# Briefing da planta de perto (modo inspeção), para o Gemini (gerador de imagem)

Como usar: numa conversa nova, anexe **`plantas_prensado.png`**, **`plantas_rapida.png`** e **`plantas_lenta.png`** (as plantas do quarto que você já aprovou) e **`ambiente_prancha.png`** (estilo).
Cole tudo a partir de "INÍCIO DO PROMPT". São **3 folhas**, uma por genética; aprove uma de cada vez.
Mande ao Claude com os nomes **`perto_prensado.png`**, **`perto_rapida.png`** e **`perto_lenta.png`**.

Para que serve: quando você aperta Q numa planta, ela aparece grande no meio da tela, com a lupa.
Hoje essa planta grande é um desenho antigo feito por código, fora do estilo do resto do jogo.

---

INÍCIO DO PROMPT

Você é o artista do **GrowGame**, um jogo indie em pixel art. As 3 primeiras imagens são as plantas no vaso que você já fez para o quarto (uma folha por genética). A última é a prancha de estilo.
Agora preciso das **mesmas plantas vistas de perto**, grandes, para a tela de inspeção.

## As 3 genéticas (mantenha a cara de cada uma, igual às folhas anexadas)
- **Prensado:** planta comum, meio desengonçada, folhas médias, buds pequenos e soltos.
- **Rápida:** baixinha e compacta, folhas largas e escuras, buds grossos e juntos.
- **Lenta:** alta e esguia, folhas finas e compridas, buds longos em forma de rabo de raposa.

## Cada folha: 5 quadros da mesma planta, na ordem
1. **MUDA:** caule fino, 2–3 pares de folhinhas, no vaso de barro do quarto.
2. **VEGETATIVO:** planta cheia de folhas verdes, sem flor.
3. **FLORAÇÃO:** buds começando a aparecer nas pontas, pelinhos brancos.
4. **PRONTA:** buds grandes e cheios de resina brilhando, pelinhos já laranja, folhas de baixo começando a amarelar.
5. **MORTA:** a mesma planta seca, marrom, caída para o lado, folhas murchas no chão do vaso.

## Regras
- Planta **de frente**, inteira, com o **vaso de barro embaixo**, centralizada, ocupando a altura toda do quadro. Mesmo vaso e mesmo tamanho de vaso nos 5 quadros.
- Quadros **em pé** (mais altos que largos, proporção 2:3).
- Mesmo estilo de pixel art das folhas anexadas: contorno escuro, sombra simples, paleta do jogo.
- Fundo **magenta liso #FF00FF** atrás da planta e em volta de cada quadro. Nenhuma parte da planta pode usar essa cor.
- Uma folha só por genética, com **5 quadros lado a lado** e um rótulo pequeno embaixo de cada um (número e nome da fase). Sem texto dentro dos quadros.

Comece pelo **PRENSADO**. Gere a folha e pare; escreva em 1–2 linhas o que eu devo conferir.
Se eu escrever **aprovado**, faça a da **RÁPIDA** e depois a da **LENTA**, do mesmo jeito.

FIM DO PROMPT

---

## O que o Claude faz quando chegar
- Recorta cada quadro, tira o magenta e salva `inspecao/<genetica>_<fase>.png` em 256×384 (prensado = `default`).
- Nada muda no código: a tela de inspeção já usa esses nomes.
