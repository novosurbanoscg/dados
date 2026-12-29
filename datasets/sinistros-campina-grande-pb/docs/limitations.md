# Limitações do Dataset

## Sobre este documento

Este documento descreve limitações identificadas durante o processo de extração, limpeza, normalização e validação do dataset.

As limitações aqui registradas podem impactar análises estatísticas, inferências causais e interpretações territoriais.

---

# Origem dos Dados

Os dados foram obtidos a partir de base administrativa da Superintendência de Trânsito e Transportes Públicos (STTP) de Campina Grande/PB.

O dataset original apresentava características típicas de sistemas administrativos legados:

- tipagem inconsistente
- campos parcialmente preenchidos
- múltiplas entidades em uma única linha
- mistura de texto, números e valores vazios
- ausência de padronização semântica

---

# Limitações Identificadas

## 1. Baixa completude de dados demográficos

As colunas relacionadas à idade de vítimas e condutores apresentam preenchimento extremamente reduzido.

### Exemplos

- `idade_vitima_*`
- `idade_condutor_*`

A maioria absoluta dos registros encontra-se vazia.

### Impacto

Isso limita:

- análises etárias
- estudos epidemiológicos
- análise de vulnerabilidade por faixa etária
- modelagem demográfica

---

## 2. Preenchimento parcial de causa provável

A coluna `causa_provavel` apresenta percentual relevante de ausência de preenchimento.

### Impacto

Isso reduz:

- confiabilidade de análises causais
- estudos sobre fatores de risco
- avaliação de políticas preventivas

## 3. Ausência parcial de localização detalhada

Embora os campos territoriais possuam boa completude geral, alguns registros apresentam ausência em:

- localizacao
- referencia_local

### Impacto

Isso pode afetar:

- geocodificação
- mapas de calor
- identificação precisa de hotspots

## 4. Campos administrativos sem documentação oficial

Alguns campos aparentam representar códigos operacionais internos da STTP, mas não possuem documentação pública disponível.

Exemplo: `primeiro_atendimento_local`

### Impacto

Sem documentação oficial, determinadas interpretações permanecem inferenciais.

## 5. Ausência de identificadores espaciais oficiais

O dataset não possui:

- latitude
- longitude
- geocódigos
- identificadores territoriais padronizados

### Impacto

Análises espaciais exigirão:

- geocodificação adicional
- normalização territorial complementar

## 6. Inferências realizadas pelo pipeline ETL

Algumas transformações exigiram inferências semânticas para tornar os dados analisáveis.

Campo: `sinais_embriaguez`

Foi interpretado da seguinte forma:

| Valor original | Valor final | 
| -------- | -------- |
| 1 | true | 
| vazio	| false | 

Essa decisão foi tomada com base no comportamento observado do sistema de origem.

### Impacto

A ausência de marcação foi interpretada como ausência de sinalização de embriaguez. No entanto, o dado orginal pode evidenciar subnotificação por não registrar o caso negativo.

## 7. Estrutura original desnormalizada

O dataset original armazenava múltiplas entidades em uma única linha:

- veículos
- vítimas
- condutores
- atendimentos

O pipeline ETL converteu essa estrutura em modelo relacional.

### Impacto

Embora a normalização preserve a integridade estrutural, interpretações dependem da consistência da origem.

## 8. Inconsistência tipológica na origem

Foram identificados campos contendo simultaneamente:

- texto
- números
- códigos administrativos
- valores vazios

Exemplos encontrados:

- DESCONHECIDA
- IGN

em colunas numéricas.

### Impacto

Esses casos exigiram padronização e tratamento inferencial.

## Considerações Analíticas

Apesar das limitações identificadas, o dataset apresenta alto potencial para:

- segurança viária
- estudos urbanos
- mobilidade urbana
- análise territorial
- identificação de hotspots
- políticas públicas
- visualização espacial

Os campos espaciais e temporais apresentam qualidade significativamente superior aos campos demográficos.

## Transparência e Reprodutibilidade

Todas as transformações aplicadas ao dataset encontram-se documentadas e reproduzíveis através dos scripts ETL presentes no repositório.

Nenhum dado foi artificialmente imputado.

Valores ausentes foram preservados sempre que possível.