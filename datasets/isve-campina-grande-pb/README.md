# Índice de Segurança Viária Escolar (ISVE) de Campina Grande, Paraíba

O ISVE dá uma nota de 0 a 100 para a segurança no trânsito em volta das escolas municipais de Campina Grande. **Quanto maior a nota, mais seguro é o entorno.**

Este dataset é a versão oficial do índice, calculada com os dados deste repositório. Ele também traz a comparação com as notas publicadas no [site do ISVE](https://novosurbanoscg.github.io/isve-campina-grande/) em março de 2026.

## Versão
v1.0 — Edição 2021-2025, publicada em 30 de dezembro de 2026

## Por onde começar
Abra [`isve_escolas.csv`](data/edicoes/2021-2025/isve_escolas.csv). Cada linha é uma escola, com a nota (`isve`), a faixa, a prioridade e os sinistros nas ruas do entorno.

| Resultado da edição 2021-2025 | |
| --- | --- |
| Unidades da rede | 150 |
| Com nota | 138 |
| Sem nota, por falta de rua no mapa | 9 |
| Sem nota, por falta de coordenada | 3 |
| Sinistros no período | 5.115 |
| Sinistros ligados a uma rua do mapa | 4.916 |

Escola sem nota não é escola segura: falta dado para calcular.

## Estrutura

| Pasta ou arquivo | O que tem |
| --- | --- |
| `data/edicoes/2021-2025/` | A edição: notas, ruas de cada escola, sinistros por rua e ligação dos nomes de rua |
| `data/auxiliares/` | Ruas do mapa e decisões sobre nomes de rua |
| `data/comparacao/` | Comparação com o site, por escola e por rua |
| `data/raw/` | Cópias sem alteração dos dois arquivos que vieram do site |
| `data/validated/` | Resultado das conferências |
| `docs/` | [Metodologia](docs/metodologia.md), [limitações](docs/limitacoes.md), [dicionário](docs/data_dictionary.csv) e [histórico de versões](docs/version_history.csv) |
| `edicoes.json` | Período e versões de cada edição |

## Diferenças para o site
A fórmula é a mesma. Refeita só com os dados do site, ela reproduz as 147 notas publicadas. O que mudou foram os dados:

- **Mais sinistros.** As contagens do site indicam que duas planilhas da STTP ficaram fora: julho a dezembro de 2024 e fevereiro a outubro de 2025, com 905 sinistros.
- **Ligação das ruas.** Alguns nomes estavam ligados à rua errada, e avenidas com duas grafias no mapa perdiam sinistros.

Das 138 escolas com nota, 75 mudaram até 1 ponto, 121 até 5 pontos e 12 mudaram de faixa. Os detalhes estão em [`comparacao_escolas.csv`](data/comparacao/2021-2025/comparacao_escolas.csv).

## Reproduzir
Os scripts leem os datasets de escolas e de sinistros nas pastas vizinhas, então baixe o repositório inteiro.

```bash
cd datasets/isve-campina-grande-pb
pip install -r requirements.txt
python scripts/01_auxiliares.py
python scripts/02_calcular.py 2021-2025
python scripts/03_comparar.py 2021-2025
python scripts/04_validar.py 2021-2025
```

## Publicar uma nova edição
O ISVE é um índice vivo. Quando chegarem mais dados:

1. Atualize os datasets de escolas e de sinistros.
2. Acrescente a edição em `edicoes.json`, com início e fim do período. Não altere as anteriores.
3. Rode as etapas 2 a 4 com o nome da nova edição.
4. Revise em `ligacao_ruas.csv` os nomes sem rua no mapa e registre as decisões em `data/auxiliares/decisoes_ruas.csv`.
5. Atualize `metadata.json`, o dicionário e o histórico de versões.

Cada edição fica em sua pasta. O script não sobrescreve uma edição se os dados de entrada mudarem. Antes de comparar edições, leia [Comparar edições](docs/limitacoes.md#comparar-edições).

## Fontes e créditos
- **Coordenação técnica do índice:** Filipe Santiago Luna
- **Sinistros:** Superintendência de Trânsito e Transportes Públicos (STTP)
- **Escolas:** Secretaria Municipal de Educação de Campina Grande
- **Ruas:** © colaboradores do [OpenStreetMap](https://www.openstreetmap.org/copyright)

## Licença
CC BY-SA 4.0. Os dados de ruas seguem a ODbL. Veja [LICENSE](LICENSE).
