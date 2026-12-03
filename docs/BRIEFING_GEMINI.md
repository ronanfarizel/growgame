# Briefing para o Gemini: arte do GrowGame

Copie daqui para baixo e cole no Gemini. Peça **uma tarefa por vez** e confira o resultado antes da próxima.

---

Estou fazendo um jogo em Python (pygame) de cultivo indoor, em **pixel art isométrica**, visual
inspirado em jogos de fazenda em pixel (arte original, sem copiar nenhum jogo). Preciso de **sprites PNG
com fundo transparente**, pixel art de verdade (sem anti-aliasing, sem borrão, sem degradê suave,
sem sombra projetada no chão: o jogo desenha a sombra).

**Regras para todos os arquivos:**
- PNG RGBA, fundo 100% transparente, pixels duros (cada pixel é uma cor sólida).
- Tamanho exato pedido em cada item (é o tamanho final, não ampliar depois).
- Isometria 2:1: linhas "deitadas" sobem 1 pixel a cada 2 para o lado. Vista de cima, a ~30°.
- Luz vindo de cima (de uma lâmpada no teto): topo mais claro, base mais escura.
- Rampas de 4–6 tons por material, sombreado com dithering leve, contorno da própria cor (mais escura), não preto.
- Paleta coerente com a arte que já existe (vou mandar uma imagem de referência junto).
- Me entregue um **.zip** com a estrutura de pastas e os nomes exatos abaixo.

## Tarefa 1: quadros de andar do personagem (o mais útil agora)
Já tenho o personagem (moletom verde com capuz, barba, calça jeans, tênis) em 64×96 nas 4 direções,
quadros 0 e 1. Faltam os quadros de **passo**. Desenhe 4 quadros de andar para cada direção:
- `assets/png/player/s_0.png` … `s_3.png` (de frente), `n_0` … `n_3` (de costas),
  `l_0` … `l_3` (perfil olhando para a direita). (O perfil para a esquerda o jogo espelha sozinho.)
- 64×96 cada. Pés na última linha, personagem centralizado.
- Ciclo: 0 = parado/contato, 1 = perna esquerda à frente, 2 = passagem (pernas juntas, corpo 1 px acima),
  3 = perna direita à frente. Braços balançam ao contrário das pernas.
- Mesmo personagem, mesmas cores, mesma altura dos quadros atuais.

## Tarefa 2: vaso (64×44)
- `assets/png/world/vaso.png`. Vaso de barro terracota, visto em isometria, com terra escura por cima.
- A boca do vaso é uma elipse; a **terra fica centralizada na linha 8 de cima para baixo** (a planta nasce ali).

## Tarefa 3: piso (128×64)
- `assets/png/world/piso_0.png` a `piso_3.png`: 4 variações do mesmo tile em losango isométrico 128×64
  (o losango encosta nas 4 bordas da imagem; fora do losango é transparente).
- Piso de cerâmica cinza-bege de sala de cultivo, com rejunte. As variações mudam só pequenos detalhes
  (manchas, desgaste) para não parecer repetido.

## Tarefa 4: paredes (64×208 cada pedaço)
- `assets/png/world/parede_esq.png` e `parede_dir.png`: um pedaço de parede de 1 tile de largura,
  inclinado em isometria (a esquerda desce para a esquerda, a direita desce para a direita).
  A parede tem 176 de altura; a imagem tem 208 porque a base sobe 32 px de um lado ao outro.
- Parede de placas cinza-azuladas, rodapé de metal, acabamento em cima.
- Extras opcionais no mesmo tamanho: `parede_dir_exaustor.png`, `parede_esq_ventilador.png`,
  `parede_dir_mylar.png` (painel refletivo), `parede_esq_higrometro.png`.

## Tarefa 5: móveis
- `assets/png/world/mesa.png` (120×100): mesa de madeira em isometria com balança digital e 2 potes de vidro.
- `assets/png/world/timer_18.png` e `timer_12.png` (40×80): timer de lâmpada num poste;
  luz verde (18/6) e luz laranja (12/12).
- `assets/png/world/lampada_1.png` (128×48): refletor de metal pendurado (lâmpada fraca), versões
  `_on` e `_off`. `assets/png/world/lampada_2_on.png` / `_off.png`: painel de LED retangular.

## Tarefa 6 (opcional): ícones do HUD (24×24)
- `assets/png/hud/` : mão, regador, saco de adubo, pacote de semente verde, pacote de semente roxa,
  moeda, gota, folha, sol, lua, coração, estrela, lâmpada acesa, lâmpada apagada, pote de vidro.

---

## Para o Ronan (não precisa mandar ao Gemini)
- Mande junto uma imagem de referência: `screens/hd_jogo.png` e `screens/hd_quadros.png`.
- **Tarefa 1 já funciona** assim que os PNG entrarem em `assets/png/player/` (o jogo usa os 4 quadros desenhados).
- **Tarefas 2 a 6 precisam do Claude ligar no código** (hoje esse cenário é gerado por código). Quando chegar
  o zip, é só pedir: "instala o zip do Gemini". Os nomes e tamanhos acima já são os que vou usar.
- O que **não** passar ao Gemini: mexer no código, na simulação ou no HUD. Dois agentes mexendo nos mesmos
  arquivos dá conflito; arte em PNG é independente e não atrapalha.
