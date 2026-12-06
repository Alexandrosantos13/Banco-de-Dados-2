"""Exporta as tabelas de Pax Eterna para as quatro coleções de BD2."""
import argparse
import getpass
import json
import os
from collections import defaultdict
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path


def data_mongo(valor):
    if valor is None:
        return None
    if isinstance(valor, (date, datetime)):
        valor = valor.isoformat()[:10]
    return {'$date': f'{valor[:10]}T00:00:00Z'}


def numero(valor):
    # Mantém o formato numérico (double) dos JSON originais do grupo.
    return float(valor) if isinstance(valor, (Decimal, int, float)) else float(str(valor))


def exportar(conexao, destino):
    # Consultas independentes evitam multiplicação de linhas em JOINs 1:N.
    cursor = conexao.cursor()
    def buscar(tabela, colunas, ordem):
        cursor.execute(f'SELECT {colunas} FROM {tabela} ORDER BY {ordem}')
        campos = [d[0] for d in cursor.description]
        return [dict(zip(campos, linha)) for linha in cursor.fetchall()]

    def agrupar(linhas, chave, transformar):
        grupos = defaultdict(list)
        for linha in linhas:
            grupos[linha[chave]].append(transformar(linha))
        return grupos

    def pagamento(p):
        return {'id_pagamento': p['id_pagamento'], 'valor': numero(p['valor']),
                'data_pagamento': data_mongo(p['data_pagamento']),
                'forma_pagamento': p['forma_pagamento'], 'status': p['status']}

    def item(i):
        return {'id_recurso': i['fk_Recurso_id_recurso'],
                'quantidade': i['quantidade'], 'valor': numero(i['valor'])}

    def dependente(d):
        return {'cpf': d['cpf'], 'nome': d['nome_dependente'],
                'data_nascimento': data_mongo(d['data_nascimento']),
                'parentesco': d['parentesco'],
                'valor_adicional_dependente': numero(d['valor_adicional_dependente']),
                'data_inicio': data_mongo(d['data_inicio']),
                'data_obito': data_mongo(d['data_obito'])}

    try:
        telefones = agrupar(buscar('Telefone', 'cpf, telefone', 'cpf, telefone'), 'cpf', lambda t: t['telefone'])
        clientes = []
        for c in buscar('Cliente', 'cpf, nome, rg, data_nascimento, logradouro, num_endereco, bairro, cep, cidade, uf', 'cpf'):
            clientes.append({'_id': c['cpf'], 'nome': c['nome'], 'rg': c['rg'],
                             'data_nascimento': data_mongo(c['data_nascimento']),
                             'endereco': {**{k: c[k] for k in ('logradouro', 'bairro', 'cep', 'cidade', 'uf')}, 'numero': c['num_endereco']},
                             'telefones': telefones[c['cpf']]})
        recursos = []
        for r in buscar('Recurso', 'id_recurso, nome, valor, tipo, quantidade, classificacao, unidade_medida', 'id_recurso'):
            recursos.append({'_id': r.pop('id_recurso'), **r, 'valor': numero(r['valor'])})
        chave = 'fk_Contrato_id_contrato'
        deps = agrupar(buscar('Dependentes', f'{chave}, cpf, nome_dependente, data_nascimento, parentesco, valor_adicional_dependente, data_inicio, data_obito', f'{chave}, cpf'), chave, dependente)
        cr = agrupar(buscar('Contrato_Recurso', f'{chave}, fk_Recurso_id_recurso, quantidade, valor', f'{chave}, fk_Recurso_id_recurso'), chave, item)
        pc = agrupar(buscar('Pagamento_contrato', f'{chave}, id_pagamento, valor, data_pagamento, forma_pagamento, status', f'{chave}, id_pagamento'), chave, pagamento)
        contratos = []
        for c in buscar('Contrato', 'id_contrato, fk_Cliente_cpf, data_inicio, data_termino, valor_contrato, status, data_obito', 'id_contrato'):
            i = c['id_contrato']
            contratos.append({'_id': i, 'cliente_cpf': c['fk_Cliente_cpf'],
                              'data_inicio': data_mongo(c['data_inicio']), 'data_termino': data_mongo(c['data_termino']),
                              'valor_contrato': numero(c['valor_contrato']), 'status': c['status'], 'data_obito': data_mongo(c['data_obito']),
                              'dependentes': deps[i], 'recursos': cr[i], 'pagamentos': pc[i]})
        chave = 'fk_Compra_id_compra'
        itens = agrupar(buscar('Itens', f'{chave}, fk_Recurso_id_recurso, quantidade, valor', f'{chave}, fk_Recurso_id_recurso'), chave, item)
        pa = agrupar(buscar('Pagamento_avulso', f'{chave}, id_pagamento, valor, data_pagamento, forma_pagamento, status', f'{chave}, id_pagamento'), chave, pagamento)
        compras = []
        for c in buscar('Compra', 'id_compra, fk_Cliente_cpf, data_compra, valor_total', 'id_compra'):
            i = c['id_compra']
            compras.append({'_id': i, 'cliente_cpf': c['fk_Cliente_cpf'], 'data_compra': data_mongo(c['data_compra']),
                            'valor_total': numero(c['valor_total']), 'itens': itens[i], 'pagamentos': pa[i]})
    finally:
        cursor.close()
    destino = Path(destino)
    destino.mkdir(parents=True, exist_ok=True)
    for nome, docs in [('clientes', clientes), ('recursos', recursos), ('contratos', contratos), ('compras', compras)]:
        arquivo = destino / f'{nome}.json'
        arquivo.write_text(json.dumps(docs, ensure_ascii=False, indent=2, allow_nan=False) + '\n', encoding='utf-8')
        print(f'{arquivo}: {len(docs)} documentos')


def main():
    import mysql.connector
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--host', default='localhost')
    parser.add_argument('--port', type=int, default=3306)
    parser.add_argument('--user', default='root')
    parser.add_argument('--database', default='paxeterna')
    parser.add_argument('--saida', default='json')
    args = parser.parse_args()
    senha = os.environ.get('MYSQL_PASSWORD')
    if senha is None:
        senha = getpass.getpass('Senha MySQL: ')
    conn = mysql.connector.connect(host=args.host, port=args.port, user=args.user,
                                   password=senha, database=args.database, charset='utf8mb4')
    try:
        # Snapshot consistente para exportar as tabelas InnoDB.
        conn.start_transaction(consistent_snapshot=True, isolation_level='REPEATABLE READ', readonly=True)
        exportar(conn, args.saida)
    finally:
        conn.rollback()
        conn.close()


if __name__ == '__main__':
    main()
