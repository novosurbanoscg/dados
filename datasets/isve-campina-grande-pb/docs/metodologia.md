# Metodologia

## O que entra na nota

Para cada escola, olhamos as ruas que passam a até **150 metros**.

| Item | Como é medido | Peso |
| --- | --- | --- |
| Sinistros | Soma dos sinistros dessas ruas, contando cada rua inteira | 0,60 |
| Hierarquia | Maior classe de rua, de 0 a 5, dividida por 6 | 0,25 |
| Extensão | Metros de rua dentro do círculo de 150 m | 0,15 |

Contamos a rua inteira porque a maioria dos registros não tem o ponto exato do sinistro.

## A conta

Sinistros, metros e alunos entram em escala logarítmica, divididos pelo maior valor entre as escolas com nota:

```text
parcela(x)  = ln(1 + x) / ln(1 + maior x da rede)
risco       = 0,60 × sinistros + 0,25 × hierarquia + 0,15 × extensão
isve        = 100 × (1 − risco)
prioridade  = 100 × risco × (0,5 + 0,5 × alunos)
```

Os maiores valores de cada edição estão em `edicao.json`.

Os pesos e a fórmula foram **deduzidos dos dados do site**, que traz as parcelas de cada nota. Eles reproduzem as 147 notas e prioridades publicadas.

## Classes de rua

| Classe | Tipo no OpenStreetMap |
| --- | --- |
| 0 | cycleway |
| 1 | residential, unclassified e outras ruas locais |
| 2 | tertiary |
| 3 | secondary |
| 4 | primary |
| 5 | trunk |

A classe veio pronta no arquivo do site.

## Etapas

1. **`01_auxiliares.py`** confere os arquivos do site, refaz as notas publicadas como controle e exporta as ruas. Se uma nota não bater, o processamento para.
2. **`02_calcular.py`** liga os sinistros às ruas e calcula a edição.
3. **`03_comparar.py`** compara a edição com o site.
4. **`04_validar.py`** confere as tabelas e refaz as notas a partir das colunas publicadas.

## Como os sinistros são ligados às ruas

Usamos `corredor_padronizado`, a via principal do registro. A segunda via dos cruzamentos não entra, como no site.

- **`nome_igual`**: o nome é o mesmo depois de tirar acento, tipo de via e título.
- **`decisao`**: o nome difere, e a ligação foi decidida caso a caso, com o motivo registrado. As marcadas `a_conferir` são usadas no cálculo, mas ainda precisam de revisão de quem conhece as ruas.
- **`sem_rua_no_mapa`**: não há rua correspondente, e o sinistro não entra em nenhuma escola.

O mapa também traz ruas com duas grafias, como "Assis Chateaubriand" e "Assis Chateubriand". Elas são juntadas em `rua_id`, e a escola próxima a qualquer uma recebe os sinistros uma única vez.

As decisões foram propostas com apoio de inteligência artificial (Claude), pela comparação dos nomes, dos bairros e das coordenadas disponíveis.

## Comparação com o site

A diferença de sinistros de cada escola é separada em duas partes:

- **`das_planilhas_fora_do_site`**: sinistros das planilhas de julho a dezembro de 2024 e de fevereiro a outubro de 2025.
- **`de_ligacao_ou_limpeza`**: o restante.

Que o site não incluiu essas duas planilhas é uma **dedução**: sem elas, ruas como Floriano Peixoto (282), Elpídio de Almeida (80) e Vigário Calixto (82) ficam com o mesmo total do site. Falta a confirmação de quem fez o cálculo original.
