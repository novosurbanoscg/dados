# Como acessar os dados de sinistros

Guia para quem nunca usou o GitHub. Você não precisa criar conta, instalar programa especial nem saber programar.

Aqui estão 5.115 sinistros de trânsito (colisões, quedas de moto, atropelamentos e outros) registrados pela STTP em Campina Grande, de 21 de junho de 2021 a 27 de outubro de 2025.

## 1. Baixe a planilha principal

1. Abra a página do arquivo [sinistros.csv](https://github.com/novosurbanoscg/dados/blob/main/datasets/sinistros-campina-grande-pb/data/processed/sinistros.csv).
2. No canto superior direito do quadro do arquivo, clique no botão com uma seta para baixo (**Download raw file**).
3. O arquivo `sinistros.csv` vai para a sua pasta de downloads.

É normal o GitHub mostrar um aviso de arquivo grande e um texto corrido, cheio de vírgulas. Ele vira tabela no próximo passo.

## 2. Abra no seu programa de planilhas

CSV é uma planilha em formato simples. Abrir com dois cliques pode embaralhar os acentos ou juntar tudo em uma coluna, por isso siga o caminho do seu programa.

**Google Planilhas**
1. Crie uma planilha em branco e vá em **Arquivo > Importar > Upload**.
2. Escolha o arquivo e clique em **Importar dados**.

**LibreOffice**
1. Abra o arquivo. Uma janela de importação aparece.
2. Em conjunto de caracteres, escolha **Unicode (UTF-8)**. Em separador, marque só **Vírgula**. Clique em **OK**.

**Excel**
1. Em uma planilha em branco, vá em **Dados > De Texto/CSV** e escolha o arquivo.
2. Em origem do arquivo, escolha **65001: Unicode (UTF-8)**. Em delimitador, escolha **Vírgula**. Clique em **Carregar**.

Para saber se deu certo, veja se cada informação está na sua coluna e se há 5.115 linhas, sem contar o cabeçalho.

## 3. Entenda as colunas principais

Cada linha é um sinistro. Para começar, estas colunas bastam:

| Coluna | O que mostra |
| --- | --- |
| `data_sinistro`, `hora_sinistro` | Quando aconteceu |
| `ano`, `dia_semana` | Úteis para filtrar |
| `tipo_acidente` | Queda de moto, colisão, atropelamento etc. |
| `corredor_padronizado` | Rua ou avenida principal, com o nome unificado |
| `bairro_padronizado` | Bairro, com o nome unificado |
| `causa_provavel` | Causa anotada no registro, quando informada |

Prefira as colunas que terminam em `_padronizado`. Nas outras, a mesma rua aparece escrita de várias formas. Todas as colunas estão explicadas no [dicionário de dados](data_dictionary.csv).

## 4. Faça sua primeira consulta

**Quantos sinistros foram registrados na Avenida Floriano Peixoto?**

1. Clique em uma célula do cabeçalho e ative o filtro (**Dados > Filtro**, ou **Criar um filtro** no Google Planilhas).
2. Na coluna `corredor_padronizado`, deixe marcado só `MARECHAL FLORIANO PEIXOTO`.
3. O resultado são 350 sinistros em que ela é a via principal.

Os nomes estão em maiúsculas, sem acento e sem "Rua" ou "Avenida". Se não achar uma via, procure só pelo sobrenome.

## 5. Outras planilhas

Baixe da mesma forma, se precisar de mais detalhes:

| Planilha | O que tem | Anos |
| --- | --- | --- |
| [veiculos.csv](https://github.com/novosurbanoscg/dados/blob/main/datasets/sinistros-campina-grande-pb/data/processed/veiculos.csv) | Tipo de cada veículo envolvido | 2021, 2022, 2024 e 2025 |
| [veiculos_2023_sem_vinculo.csv](https://github.com/novosurbanoscg/dados/blob/main/datasets/sinistros-campina-grande-pb/data/processed/veiculos_2023_sem_vinculo.csv) | Veículos de 2023, sem indicação de qual sinistro | 2023 |
| [vitimas.csv](https://github.com/novosurbanoscg/dados/blob/main/datasets/sinistros-campina-grande-pb/data/processed/vitimas.csv) | Idade e sexo das vítimas, quando informados | 2021, 2022, 2024 e 2025 |
| [condutores.csv](https://github.com/novosurbanoscg/dados/blob/main/datasets/sinistros-campina-grande-pb/data/processed/condutores.csv) | Idade e sexo dos condutores, quando informados | Quase só 2024 |
| [atendimentos.csv](https://github.com/novosurbanoscg/dados/blob/main/datasets/sinistros-campina-grande-pb/data/processed/atendimentos.csv) | Atendimento prestado às vítimas | 2021, 2022, 2024 e 2025 |

A coluna `sinistro_id` liga as planilhas. O sinistro de número 2 em `sinistros.csv` é o mesmo que aparece com `sinistro_id` 2 em `vitimas.csv`. A exceção é `veiculos_2023_sem_vinculo.csv`, que não tem essa ligação.

## Antes de tirar conclusões

- **Não compare os anos diretamente.** 2021 começa em 21 de junho e 2025 vai até 27 de outubro. A forma de registrar também mudou.
- **Não use estes dados para contar mortes.** O registro de óbitos é incompleto e muda de um ano para outro.
- **Célula vazia significa "não informado"**, e não "não aconteceu".
- **Estes são os sinistros registrados pela STTP**, e não todos os que ocorreram na cidade.
- **Só 1.425 sinistros têm localização para mapa** (`latitude` e `longitude`), todos de 2023 em diante. Antes de fazer um mapa, veja se os números estão próximos de -7,2 e -35,9. Alguns programas em português perdem o ponto decimal.

Os detalhes estão em [limitações](limitations.md).

## Usar, citar e tirar dúvidas

Você pode usar, compartilhar e adaptar os dados, inclusive em reportagens e trabalhos escolares, com duas condições: citar a fonte e manter a mesma licença ([CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/deed.pt-br)) no que for derivado deles. Sugestão de citação:

> Coletivo Novos Urbanos. Sinistros de trânsito registrados pela STTP em Campina Grande/PB (2021–2025), versão 2.1. Dados originais: STTP. Disponível em: https://github.com/novosurbanoscg/dados

Encontrou um erro ou ficou com dúvida? Escreva para novosurbanoscg@gmail.com.
