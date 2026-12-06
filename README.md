# Pax Eterna — povoamento e exportação BD2

## Arquivos
- `script-insert-bd2.sql`: carga completa das dez tabelas, reconstruída a partir da base ampliada de `files.zip`.
- `exportar_json.py`: consulta o MySQL e exporta as quatro coleções no formato Extended JSON usado pelo grupo.
- `json/`: quatro arquivos já gerados a partir da carga SQL em ambiente de teste.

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
