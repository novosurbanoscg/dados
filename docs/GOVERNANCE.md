# Governança dos Datasets

## Papéis
- **Curador de Dados:** garante a integridade e documentação dos datasets.
- **Revisor Técnico:** verifica consistência de schemas e formatos.
- **Responsável de Publicação:** aprova versões e merge final.

## Fluxo de Publicação
1. Dataset proposto via Pull Request.
2. Revisão técnica + curadoria de metadados.
3. Atribuição de número de versão (v1.0, v1.1, etc.).
4. Atualização de `docs/version_history.csv` e da versão no `metadata.json`.
5. Aprovação e merge.

## Critérios de Qualidade
- Formato aberto.
- Metadados completos.
- Licença clara.
- Documentação compreensível para humanos e máquinas.
- Origem dos dados identificada, com a licença de cada fonte.
- Sem dados pessoais (veja `CONTRIBUTING.md`).
