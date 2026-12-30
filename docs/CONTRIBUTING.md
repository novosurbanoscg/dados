# Contribuindo com o Catálogo

1. **Crie uma nova pasta** dentro de `/datasets` com o nome do seu dataset.
2. Preencha:
   - `README.md` com descrição e contexto.
   - `metadata.json` com informações estruturadas, incluindo todos os arquivos de dados publicados e, nas tabelas, seus campos.
   - `docs/data_dictionary.csv`, com os mesmos nomes de coluna dos dados, e `docs/version_history.csv`.
3. Suba os arquivos de dados em `/data` (formato aberto, preferencialmente `.csv`).
4. Abra um Pull Request descrevendo:
   - Origem dos dados e licença de cada fonte, inclusive mapas usados para obter coordenadas.
   - Tratamentos realizados.
   - Licença e restrições (se houver).
5. Todas as submissões passam por revisão de metadados e conformidade de licenciamento.

## Dados pessoais
O repositório é público, e o que entra nele continua visível no histórico do Git. Antes de enviar:

- Procure dados pessoais também nos arquivos brutos, nos intermediários e nos campos de texto livre.
- Não publique nomes, documentos, contatos, placas de veículos, matrículas de servidores nem relatos sobre a saúde de alguém.
- Publique uma cópia com esses trechos trocados por `[REMOVIDO]` e guarde o original fora do repositório.
- Se algo passar, avise pelo e-mail novosurbanoscg@gmail.com, sem repetir o dado em uma issue ou pull request.
