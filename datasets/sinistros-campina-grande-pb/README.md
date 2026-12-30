# Sinistros de trânsito registrados pela STTP em Campina Grande/PB (2021–2025)

Este repositório reúne dados de sinistros de trânsito registrados pela Superintendência de Trânsito e Transportes Públicos (STTP) de Campina Grande/PB no período entre 21 de junho de 2021 e 27 de outubro de 2025.

**Primeira vez aqui?** Veja o [guia de acesso](docs/guia_de_acesso.md): como baixar, abrir e entender os dados sem saber programar.

Os dados foram estruturados, limpos, normalizados e documentados através de um pipeline ETL reproduzível desenvolvido em Python pelo Coletivo Novos Urbanos.

---

# Sobre a base

A STTP mantém o NEAT (Núcleo de Estudos de Acidentes de Trânsito), composto por:

- STTP
- SAMU
- CPTran
- Corpo de Bombeiros
- Hospital de Trauma de Campina Grande
- NUMOL
- PRF

O núcleo atua alinhado às diretrizes do PNATRANS (Plano Nacional de Redução de Mortes e Lesões no Trânsito).

Entre as iniciativas da STTP destaca-se o REST (Registro de Sinistros de Trânsito), sistema utilizado para coleta e consolidação de informações sobre ocorrências de trânsito no município.

Os dados originais encontram-se disponibilizados publicamente através de ferramenta interna de Business Intelligence (BI) da instituição.

---

# Objetivos do projeto

Este projeto busca:

- estruturar os dados para uso público
- melhorar a qualidade analítica da base
- permitir reprodutibilidade
- facilitar análises territoriais e estatísticas
- apoiar pesquisas sobre mobilidade e segurança viária
- disponibilizar dados em formato aberto

---

# Estrutura do repositório

```text
datasets/
└───sinistros-campina-grande-pb/
    ├───data/
    │   ├───raw/
    │   ├───raw_sem_dados_pessoais/
    │   ├───intermediate/
    │   ├───processed/
    │   └───validated/
    ├───scripts/
    └───docs/
````

---

# Pipeline ETL

O tratamento dos dados foi dividido em quatro etapas:

| Etapa | Script            | Objetivo                             |
| ----- | ----------------- | ------------------------------------ |
| 1     | `01_extract.py`   | Extração e preservação do dado bruto |
| 2     | `02_clean.py`     | Limpeza e padronização               |
| 3     | `03_normalize.py` | Normalização relacional              |
| 4     | `04_validate.py`  | Validação e métricas de qualidade    |

---

# Estrutura dos dados processados

A base foi convertida para modelo relacional.

## Tabela principal

* `sinistros.csv`

## Tabelas derivadas

* `veiculos.csv`
* `vitimas.csv`
* `condutores.csv`
* `atendimentos.csv`
* `veiculos_2023_sem_vinculo.csv` (veículos de 2023, sem ligação com o sinistro)

## Registros por ano

| 2021 | 2022 | 2023 | 2024 | 2025 |
| --- | --- | --- | --- | --- |
| 634 | 1346 | 1311 | 1273 | 551 |

Os anos têm coberturas diferentes. Leia [docs/limitations.md](docs/limitations.md) antes de comparar.

---

# Qualidade e limitações

O projeto inclui:

* validação automática
* checagem de integridade referencial
* detecção de duplicidades
* normalização de tipos
* documentação metodológica

Limitações conhecidas da base encontram-se documentadas em [docs/limitations.md](docs/limitations.md).

A metodologia completa do pipeline encontra-se em [docs/metodology.md](docs/metodology.md).

# Reprodutibilidade

Todo o pipeline pode ser reexecutado a partir dos dados brutos:

```bash
pip install openpyxl
python scripts/01_extract.py
python scripts/02_clean.py
python scripts/03_normalize.py
python scripts/04_validate.py
```

# Fonte

- Superintendência de Trânsito e Transportes Públicos de Campina Grande (STTP)

# Licença

CC-BY-SA-4.0