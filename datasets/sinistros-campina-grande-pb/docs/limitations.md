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

## 5. Localização espacial parcial

Há coordenadas aproveitáveis só em parte de 2023, de agosto a dezembro de 2024 e em parte de 2025. O dataset não possui:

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

# Diferenças entre os anos (versão 2.0)

| Fonte | O que falta ou exige cuidado |
| --- | --- |
| 2021 e 2022 | Sem coordenadas. Cruzamento, embriaguez e óbito só têm marcação positiva; vazio foi lido como "não". |
| 2023 | Sem dados de vítimas e condutores. A aba de veículos usa um código que não existe na aba de sinistros, por isso os veículos ficam em `veiculos_2023_sem_vinculo.csv`. |
| 2024, janeiro a julho | A coluna de longitude repete a latitude: nenhum ponto é utilizável. Parte dos atendimentos vem como código 1, 2 ou 3, sem legenda. |
| 2024, agosto a dezembro | Só 28 registros em agosto. A queda pode ser de registro, não de sinistros. |
| 2025 | Vai até 27/10. Não há dados de condutores que não sejam vítimas. 191 registros usam o ponto -7.23072, -35.8817, tratado como valor padrão do sistema e retirado. |

- **Óbitos não são comparáveis entre os anos.** Só 2021 a 2023 têm coluna própria. Em 2024 e 2025 há apenas o óbito no local, quando registrado no atendimento da vítima.
- **Ruas:** `corredor_padronizado` une grafias, títulos e abreviações. As junções estão em `correspondencia_ruas.csv`. As marcadas `conferida` (nomes incompletos e erros de digitação) foram revisadas uma a uma pelo Coletivo Novos Urbanos em 29/12/2026. Se novos dados trouxerem outros erros de digitação, eles saem como `aproximada` até serem revisados.
- **Idades:** zero foi tratado como não informado, inclusive para vítimas, o que pode ocultar bebês com menos de 1 ano. Condutores com menos de 5 anos também ficaram sem idade.
- **Linhas repetidas** na origem foram mantidas e marcadas em `linha_repetida`.
- **Dados pessoais:** placas, matrículas de agentes e informações sensíveis de saúde são ocultadas já na extração.
- **Textos fora do lugar:** em 2 registros de 2023, `referencia_local` traz a linha inteira da origem. Em alguns registros, `tipo_acidente` traz uma frase no lugar da categoria.
