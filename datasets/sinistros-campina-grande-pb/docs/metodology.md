# Metodologia

## Objetivo

Este projeto tem como objetivo transformar uma base administrativa bruta de sinistros de trânsito em um dataset estruturado, limpo, normalizado e reproduzível para uso público.

O pipeline foi desenvolvido com foco em:

- transparência
- reprodutibilidade
- integridade estrutural
- documentação técnica
- compatibilidade com ferramentas analíticas e GIS

## Estratégia Extração, Transformação e Carga (ETL)

O pipeline foi dividido em quatro etapas principais:

1. Extração
2. Limpeza
3. Normalização
4. Validação

### Etapa 1 — Extração

```
scripts/01_extract.py
```

### Objetivos

*  preservar o arquivo original
*  converter XLSX em CSV UTF-8
*  gerar metadados
*  garantir rastreabilidade

### Procedimentos

*  leitura do XLSX original
*  exportação CSV UTF-8
*  cálculo de hash SHA256
*  geração de metadata JSON


## Etapa 2 — Limpeza

```
scripts/02_clean.py
```

### Objetivos

*  padronizar colunas
*  tratar valores inconsistentes
*  converter datas
*  normalizar tipos
*  limpar valores textuais

### Procedimentos aplicados

*  Padronização de colunas
*  conversão para snake\_case
*  remoção de acentos
*  remoção de caracteres especiais

### Conversão de datas

O dataset original possuía datas em formato híbrido:

*  serial Excel
*  strings datetime

Foi implementado parser híbrido para ambos os formatos.

### Tratamento textual

Foram tratados:

*  espaços duplicados
*  caracteres escapados
*  valores administrativos
*  placeholders textuais

### Tratamento de valores ausentes

Valores como
- 0
- NA
- N/A
- IGN
- DESCONHECIDA

foram convertidos para NULL quando apropriado.

### Normalização booleana

Campos booleanos foram normalizados explicitamente.

Exemplo:

| Valor original | Valor final | 
| -------- | -------- |
| 1 | true | 
| vazio	| false | 

### Normalização numérica

Campos administrativos numéricos foram convertidos com:

```python
pd.to_numeric(errors="coerce")
```

## Etapa 3 — Normalização

```
scripts/03_normalize.py
```

### Objetivos

Converter a estrutura original desnormalizada em modelo relacional.

### Problema original

O dataset original armazenava:

*  múltiplos veículos
*  múltiplas vítimas
*  múltiplos condutores

em uma única linha.

### Modelo relacional gerado

### Tabela principal

`sinistros.csv`

### Tabelas derivadas

```
veiculos.csv
vitimas.csv
condutores.csv
atendimentos.csv
```

### Integridade

Todas as tabelas mantêm:

*  chave primária
*  chave estrangeira (sinistro\_id)
*  rastreabilidade ao registro original

## Etapa 4 — Validação

```
scripts/04_validate.py
```

### Objetivos

*  validar integridade estrutural
*  detectar inconsistências
*  gerar relatório de qualidade

### Integridade referencial

*  detecção de registros órfãos

### Integridade estrutural

*  PK duplicada
*  linhas duplicadas

### Integridade temporal

*  datas inválidas
*  datas futuras

### Validação booleana

*  coerência de valores booleanos

### Validação de ranges

*  idades negativas
*  idades acima de 120

### Completude

*  cálculo de valores ausentes por coluna

## Reprodutibilidade

O pipeline foi desenvolvido para permitir reexecução integral a partir dos dados brutos.

Fluxo completo:

```
python scripts/01_extract.py
python scripts/02_clean.py
python scripts/03_normalize.py
python scripts/04_validate.py
```

Todos os artefatos intermediários e finais são regeneráveis.

Princípios Adotados
1. Preservação do dado bruto: O arquivo original nunca é alterado.

2. Transparência: Todas as transformações são explícitas e documentadas.

3. Não imputação: Nenhum valor ausente foi artificialmente inferido, exceto normalizações booleanas explicitamente documentadas.

4. Rastreabilidade: Cada etapa gera saídas intermediárias e metadados.

## Ferramentas Utilizadas
*  Python
*  Pandas
*  OpenPyXL

Limitações
==========

As limitações conhecidas encontram-se documentadas em [docs/limitations.md](docs/limitations.md).