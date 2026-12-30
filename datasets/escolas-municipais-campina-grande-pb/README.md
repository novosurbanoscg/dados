# Escolas da Rede Municipal de Campina Grande, Paraíba

Geolocalização das escolas da rede municipal de Campina Grande (PB), tratados e consolidados pelo Coletivo Novos Urbanos.

## Versão
v1.1 — Atualizado em 29 de dezembro de 2026 (primeira publicação em 20 de outubro de 2025)

## Estrutura
| Coluna | Tipo | Descrição |
|--------|------|------------|
| ordem | integer | Número sequencial |
| tipologia | string | Sigla do tipo de unidade: CM, EMEF, EMEIF, CE ou CC |
| unidade | string | Nome da escola |
| endereco | string | Endereço da escola |
| bairro | string | Bairro ou distrito da escola |
| cep | string | CEP da escola, com 8 dígitos e sem hífen |
| localizacao | string | Latitude e longitude em graus decimais, separadas por vírgula |
| número de alunos | integer | Quantidade total de alunos na unidade |
| latitude | float | Latitude em graus decimais |
| longitude | float | Longitude em graus decimais |

O arquivo tem 150 unidades. O dicionário completo está em [docs/data_dictionary.csv](docs/data_dictionary.csv).

## Fonte
- Lista de unidades: Secretaria Municipal de Educação de Campina Grande
- Coordenadas: georreferenciamento feito pelo Coletivo Novos Urbanos no QGIS, com cruzamento de dados do OpenStreetMap (© colaboradores do OpenStreetMap, [licença ODbL](https://www.openstreetmap.org/copyright)) e do Google Maps

## Pendências conhecidas
- **Sem coordenadas:** unidades de ordem 134, 141 e 149.
- **Sem bairro:** unidade de ordem 88.
- **Bairro com erro de digitação:** unidade de ordem 2 ("MONTE C1ASTELO", de Monte Castelo).
- **CEP a confirmar:** unidades de ordem 46, 84 e 119, fora da faixa das demais escolas.
- **Zero alunos:** unidade de ordem 57. Não se sabe se o número é real ou falta de informação.
- **Espaços sobrando:** alguns valores de `tipologia`, `unidade` e `endereco` precisam de limpeza antes de agrupar.
- **Ano de referência:** falta confirmar a que ano se refere o número de alunos.
- **Licença das coordenadas:** falta confirmar a origem de cada ponto e a compatibilidade com a licença do dataset.

## Licença
CC-BY-SA-4.0
