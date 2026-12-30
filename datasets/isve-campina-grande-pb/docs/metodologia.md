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

A fórmula e os pesos são os do cálculo original do ISVE, de março de 2026. Os pesos foram deduzidos dos resultados daquele cálculo, que eles reproduzem.

## Classes de rua

| Classe | Tipo no OpenStreetMap |
| --- | --- |
| 0 | cycleway |
| 1 | residential, unclassified e outras ruas locais |
| 2 | tertiary |
| 3 | secondary |
| 4 | primary |
| 5 | trunk |

A classe já vinha definida na extração do mapa usada no cálculo original.

## Correções do mapa

A extração original juntava em uma só via a rua e a travessa de mesmo nome. Uma escola perto da travessa recebia os sinistros da rua inteira, mesmo com a rua a mais de 150 metros.

Em `data/auxiliares/vias_corrigidas.geojson`:

- **148 ruas foram separadas de suas travessas.** Cada trecho ficou com a via mais próxima de mesmo nome no OpenStreetMap de dezembro de 2026. O traçado e a extensão total não mudaram. A rua manteve a classe original, e a travessa recebeu a sua.
- **A Rua Aprígio Veloso foi completada.** O trecho em frente à UFCG aparece no OpenStreetMap como Rua Rodrigues Alves, com "Rua Aprígio Veloso" como nome alternativo. Ele passou de uma para a outra.

O campo `vias_osm` traz os códigos dos trechos consultados, obtidos pela edição 2026-12-16.0 da Overture Maps. O arquivo original continua em `data/raw/vias.geojson`.

## Etapas

1. **`01_ruas.py`** prepara as ruas do mapa e junta as grafias diferentes da mesma rua.
2. **`02_calcular.py`** liga os sinistros às ruas e calcula a edição.
3. **`03_validar.py`** confere as tabelas e refaz as notas a partir das colunas publicadas.

O script `comparar_site.py` é opcional e não faz parte do cálculo. O coletivo o usa para conferir a edição com o site do ISVE, e o resultado não é publicado aqui.

## Como os sinistros são ligados às ruas

Usamos `corredor_padronizado`, a via principal do registro. A segunda via dos cruzamentos não entra.

- **`nome_igual`**: o nome é o mesmo depois de tirar acento, tipo de via e título.
- **`decisao`**: o nome difere, e a ligação foi decidida caso a caso, com o motivo registrado. As marcadas `a_conferir` são usadas no cálculo, mas ainda precisam de revisão de quem conhece as ruas.
- **`sem_rua_no_mapa`**: não há rua correspondente, e o sinistro não entra em nenhuma escola.

O mapa também traz ruas com duas grafias, como "Assis Chateaubriand" e "Assis Chateubriand". Elas são juntadas em `rua_id`, e a escola próxima a qualquer uma recebe os sinistros uma única vez.

As decisões foram propostas com apoio de inteligência artificial (Claude), pela comparação dos nomes, dos bairros e das coordenadas disponíveis.
