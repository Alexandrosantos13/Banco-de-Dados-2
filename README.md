# Pax Eterna — povoamento e exportação BD2

## Arquivos
- `script-insert-bd2.sql`: carga completa das dez tabelas, reconstruída a partir da base ampliada de `files.zip`.
- `exportar_json.py`: consulta o MySQL e exporta as quatro coleções no formato Extended JSON usado pelo grupo.
- `json/`: quatro arquivos já gerados a partir da carga SQL em ambiente de teste.

## Execução
Use o DDL atualizado do Filipe. Os nomes de tabelas/colunas adotados são os de `script-create.sql` de BD1. Se o DDL atualizado mudar esses nomes ou restrições, adapte a carga e o exportador. Execute a carga em tabelas vazias; não execute cumulativamente com `script-insert.sql` de BD1. Não há comandos DROP, DELETE ou TRUNCATE.

```bash
mysql -u root -p < script-insert-bd2.sql
```

Para exportar a partir de uma instância real de MySQL:

```bash
python -m venv .venv
source .venv/bin/activate
pip install mysql-connector-python
python exportar_json.py --user root --database paxeterna --saida json
```

A senha é solicitada de forma interativa (ou lida de MYSQL_PASSWORD). O script mantém CPFs, RGs, CEPs e telefones como texto, IDs numéricos e datas em Extended JSON. Valores monetários são exportados como números double para compatibilidade com os arquivos originais. Para aplicações financeiras de produção, preferir Decimal128 e alinhar a modelagem MongoDB antes de alterar o tipo.

## Alterações e validação
A base do grupo já estava mais completa do que a original de BD1. Foram preservados os IDs e dados de BD2, com dois ajustes de arredondamento de R$ 0,04 nas últimas parcelas pagas dos contratos 1 e 2 (pagamentos 12 e 24, respectivamente). Mantidas as parcelas canceladas e pendentes, sem presumir que contratos parcialmente pagos estejam errados.

A carga foi testada em SQLite em memória com DDL de BD1 adaptado, chaves primárias/estrangeiras e NOT NULL habilitados. Conferidos os totais das compras contra os itens e a ausência de mais de um contrato ativo por cliente. A exportação foi executada sobre essa base e os quatro JSON comparados com os arquivos recebidos, desconsiderando a ordem dos arrays: somente os dois valores ajustados diferem. Não foi executada em servidor MySQL ou MongoDB real, nem no DDL revisado de BD2 (não fornecido).

Para Nickolas: combinar a atualização da base MongoDB de teste com a equipe. Como os `_id` foram preservados, inserir novamente sem atualização ou sem limpar a coleção de teste gerará conflito de identificadores. Não apague dados reais. Se a base importada corresponde exatamente a files.zip, basta ajustar os dois pagamentos identificados acima ou reimportar em uma base de teste vazia.
