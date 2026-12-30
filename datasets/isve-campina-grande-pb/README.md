# Índice de Segurança Viária Escolar (ISVE) de Campina Grande, Paraíba

O ISVE dá uma nota de 0 a 100 para a segurança no trânsito em volta das escolas municipais de Campina Grande. **Quanto maior a nota, mais seguro é o entorno.**

Este dataset é a versão oficial do índice, calculada com os dados deste repositório.

## Versão
v1.1 — Edição 2021-2025, corrigida em 30 de dezembro de 2026. Veja o [histórico de versões](docs/version_history.csv).

## Por onde começar
Abra [`isve_escolas.csv`](data/edicoes/2021-2025/isve_escolas.csv). Cada linha é uma escola, com a nota (`isve`), a faixa, a prioridade e os sinistros nas ruas do entorno.

| Resultado da edição 2021-2025 | |
| --- | --- |
| Unidades da rede | 150 |
| Com nota | 138 |
| Sem nota, por falta de rua no mapa | 9 |
| Sem nota, por falta de coordenada | 3 |
| Sinistros no período | 5.115 |
| Sinistros ligados a uma rua do mapa | 4.919 |

Escola sem nota não é escola segura: falta dado para calcular.

## Estrutura

| Pasta ou arquivo | O que tem |
| --- | --- |
| `data/edicoes/2021-2025/` | A edição: notas, ruas de cada escola, sinistros por rua e ligação dos nomes de rua |
| `data/raw/` | Ruas do OpenStreetMap, com o traçado |
| `data/auxiliares/` | Tabela das ruas, correções do mapa e decisões sobre nomes de rua |
| `data/validated/` | Resultado das conferências |
| `docs/` | [Metodologia](docs/metodologia.md), [limitações](docs/limitacoes.md), [dicionário](docs/data_dictionary.csv) e [histórico de versões](docs/version_history.csv) |
| `edicoes.json` | Período e versões de cada edição |

## Reproduzir
Os scripts leem os datasets de escolas e de sinistros nas pastas vizinhas, então baixe o repositório inteiro.

```bash
cd datasets/isve-campina-grande-pb
pip install -r requirements.txt
python scripts/01_ruas.py
python scripts/02_calcular.py 2021-2025
python scripts/03_validar.py 2021-2025
```

## Publicar uma nova edição
O ISVE é um índice vivo. Quando chegarem mais dados:

1. Atualize os datasets de escolas e de sinistros.
2. Acrescente a edição em `edicoes.json`, com início e fim do período. Não altere as anteriores.
3. Rode a etapa 2 com o nome da nova edição.
4. Revise em `ligacao_ruas.csv` os nomes sem rua no mapa, registre as decisões em `data/auxiliares/decisoes_ruas.csv` e rode as etapas 1 e 2 de novo, com `--refazer` na 2.
5. Atualize `metadata.json`, o dicionário e o histórico de versões, e rode a etapa 3.

Cada edição fica em sua pasta. O script não sobrescreve uma edição se os dados de entrada mudarem. Antes de comparar edições, leia [Comparar edições](docs/limitacoes.md#comparar-edições).

## Fontes e créditos
- **Coordenação técnica do índice:** Filipe Santiago Luna
- **Sinistros:** Superintendência de Trânsito e Transportes Públicos (STTP)
- **Escolas:** Secretaria Municipal de Educação de Campina Grande
- **Ruas:** © colaboradores do [OpenStreetMap](https://www.openstreetmap.org/copyright)

## Licença
CC BY-SA 4.0. Os dados de ruas seguem a ODbL. Veja [LICENSE](LICENSE).
