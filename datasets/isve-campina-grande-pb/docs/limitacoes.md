# Limitações

## O que a nota não mede
- **Só entra o que foi registrado.** Sinistro que não chegou à STTP não aparece.
- **Calçada, travessia, iluminação e velocidade praticada** não entram na conta.
- **A rua inteira conta.** Uma escola perto de uma avenida longa recebe todos os sinistros dela, mesmo os distantes.

## Escolas sem nota
- **Nove unidades sem rua no mapa** (ordem 46, 126, 128, 130, 135, 136, 138, 143 e 144). A conta daria 100 por falta de dado, então a nota fica vazia.
- **Três unidades sem coordenada** no dataset de escolas (ordem 134, 141 e 149).

## Ligação dos sinistros às ruas
- **196 sinistros não foram ligados a nenhuma rua.** Os maiores grupos são Inácio Pedro Diniz e Pedro Inácio Diniz (23, no Catolé) e as rodovias BR-230 (17), BR-104 (7) e PB-138 (5).
- **As ligações `a_conferir` ainda precisam de revisão.** Elas estão em `data/auxiliares/decisoes_ruas.csv`.
- **Nomes repetidos.** O mapa e os registros usam só o nome da rua. Se houver ruas de mesmo nome em bairros diferentes, os sinistros não podem ser separados.
- **As rodovias aparecem no mapa com outros nomes.** A BR-230, por exemplo, está dividida em vias como a Avenida Senador Argemiro de Figueiredo. Os registros que só dizem "BR-230" não informam o trecho.
- **Avenida Dom Pedro II e Rua Aprígio Veloso.** O OpenStreetMap dá os dois nomes a um trecho de cerca de 400 m, que ficou com a Dom Pedro II. Se ele for da Aprígio Veloso, a nota da unidade 51 deve ser menor.
- **O mapa só tem ruas com nome.** Ruas sem nome no OpenStreetMap não entram na extensão nem na hierarquia.

## Dados de origem
- Valem as limitações do [dataset de sinistros](../../sinistros-campina-grande-pb/docs/limitations.md). A cobertura muda de um ano para outro, e 26 linhas idênticas a outras foram mantidas.
- Valem as pendências do [dataset de escolas](../../escolas-municipais-campina-grande-pb/README.md). A unidade 57 aparece com zero alunos, o que reduz sua prioridade.
- As ruas vêm de uma extração do OpenStreetMap preparada em março de 2026. Mudanças posteriores no mapa só aparecem nas [correções](metodologia.md#correções-do-mapa).

## Comparar edições
A nota é relativa: cada parcela é dividida pelo maior valor da rede naquela edição. Além disso, um período mais longo acumula mais sinistros. Uma nota pode mudar entre edições sem que a rua tenha mudado.

Para comparar edições, use períodos de mesma duração e olhe também o número de sinistros, não só a nota. Se a comparação ao longo do tempo for um objetivo, vale fixar os valores de referência em todas as edições.
