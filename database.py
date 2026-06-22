import sqlite3
import os
import calendar
from datetime import date

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "paex.db")

TIPOS_BOLSA_PADRAO = [
    ("EXT-D", "Extensionista graduado (pós-graduação lato e stricto sensu)", 1000.00),
    ("ETG",   "Estudante de graduação", 700.00),
    ("EJ2",   "Técnico subsequente / especialização (EM concluído)", 700.00),
    ("EJ1",   "Técnico concomitante / integrado ou estudante do EM/fundamental", 300.00),
    ("EFC",   "Estudante de curso FIC", 0.00),
]


class DbRow(dict):
    def __init__(self, keys, values):
        super().__init__(zip(keys, values))
        self._values = tuple(values)

    def __getitem__(self, key):
        if isinstance(key, int):
            return self._values[key]
        return super().__getitem__(key)


def _dict_row_factory(cursor, row):
    keys = [col[0] for col in cursor.description]
    return DbRow(keys, row)


class Database:
    def __init__(self):
        self.path = DB_PATH

    def _conn(self):
        conn = sqlite3.connect(self.path)
        conn.row_factory = _dict_row_factory
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    def inicializar(self):
        with self._conn() as c:
            c.executescript("""
                CREATE TABLE IF NOT EXISTS configuracoes (
                    chave TEXT PRIMARY KEY,
                    valor TEXT
                );

                CREATE TABLE IF NOT EXISTS tipos_bolsa (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    codigo TEXT NOT NULL UNIQUE,
                    descricao TEXT NOT NULL,
                    valor REAL NOT NULL DEFAULT 0,
                    ativo INTEGER DEFAULT 1
                );

                CREATE TABLE IF NOT EXISTS projetos (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    numero_processo_sipac TEXT DEFAULT '',
                    nome_coordenador TEXT NOT NULL,
                    titulo_acao TEXT NOT NULL,
                    campus TEXT NOT NULL,
                    numero_plano_trabalho TEXT DEFAULT '',
                    numero_plano_trabalho_2 TEXT DEFAULT '',
                    ativo INTEGER DEFAULT 1
                );

                CREATE TABLE IF NOT EXISTS bolsistas (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    nome TEXT NOT NULL,
                    cpf TEXT DEFAULT '',
                    banco TEXT DEFAULT '',
                    agencia TEXT DEFAULT '',
                    conta TEXT DEFAULT '',
                    operacao TEXT DEFAULT '',
                    identificacao_pt TEXT DEFAULT '',
                    projeto_id INTEGER REFERENCES projetos(id) ON DELETE SET NULL,
                    tipo_bolsa_id INTEGER REFERENCES tipos_bolsa(id) ON DELETE SET NULL,
                    data_inicio TEXT NOT NULL,
                    data_desligamento TEXT DEFAULT '',
                    ativo INTEGER DEFAULT 1
                );

                CREATE TABLE IF NOT EXISTS folhas_pagamento (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    mes INTEGER NOT NULL,
                    ano INTEGER NOT NULL,
                    status TEXT DEFAULT 'rascunho',
                    criado_em TEXT DEFAULT (datetime('now','localtime')),
                    UNIQUE(mes, ano)
                );

                CREATE TABLE IF NOT EXISTS itens_folha (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    folha_id INTEGER REFERENCES folhas_pagamento(id) ON DELETE CASCADE,
                    bolsista_id INTEGER REFERENCES bolsistas(id),
                    dias_trabalhados INTEGER DEFAULT 0,
                    dias_mes INTEGER DEFAULT 30,
                    valor_calculado REAL DEFAULT 0,
                    valor_pago REAL DEFAULT 0,
                    observacao TEXT DEFAULT ''
                );

                CREATE TABLE IF NOT EXISTS orcamentos (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    nome TEXT NOT NULL,
                    valor REAL NOT NULL DEFAULT 0,
                    mes_inicio INTEGER NOT NULL,
                    ano_inicio INTEGER NOT NULL,
                    mes_fim INTEGER NOT NULL,
                    ano_fim INTEGER NOT NULL
                );
            """)
        self._migrar_planos_trabalho_projetos()
        self._seed_tipos_bolsa()
        self._migrar_orcamentos_anuais()

    def _seed_tipos_bolsa(self):
        with self._conn() as c:
            existentes = c.execute("SELECT COUNT(*) FROM tipos_bolsa").fetchone()[0]
            if existentes == 0:
                for codigo, descricao, valor in TIPOS_BOLSA_PADRAO:
                    c.execute(
                        "INSERT OR IGNORE INTO tipos_bolsa (codigo, descricao, valor) VALUES (?,?,?)",
                        (codigo, descricao, valor)
                    )

    # ─── CONFIGURAÇÕES ────────────────────────────────────────────────────────

    def get_config(self, chave, padrao=None):
        with self._conn() as c:
            r = c.execute("SELECT valor FROM configuracoes WHERE chave=?", (chave,)).fetchone()
            return r["valor"] if r else padrao

    def set_config(self, chave, valor):
        with self._conn() as c:
            c.execute("INSERT OR REPLACE INTO configuracoes (chave, valor) VALUES (?,?)",
                      (chave, str(valor)))

    def get_orcamento(self, ano):
        return float(self.get_config(f"orcamento_{ano}", 0))

    def set_orcamento(self, ano, valor):
        self.set_config(f"orcamento_{ano}", valor)

    def listar_orcamentos(self):
        with self._conn() as c:
            return c.execute("""
                SELECT * FROM orcamentos
                ORDER BY ano_inicio DESC, mes_inicio DESC, id DESC
            """).fetchall()

    def salvar_orcamento(self, nome, valor, mes_inicio, ano_inicio, mes_fim, ano_fim, oid=None):
        with self._conn() as c:
            if oid:
                c.execute("""UPDATE orcamentos
                    SET nome=?, valor=?, mes_inicio=?, ano_inicio=?, mes_fim=?, ano_fim=?
                    WHERE id=?""",
                    (nome, valor, mes_inicio, ano_inicio, mes_fim, ano_fim, oid)
                )
                return oid
            cur = c.execute("""INSERT INTO orcamentos
                (nome, valor, mes_inicio, ano_inicio, mes_fim, ano_fim)
                VALUES (?,?,?,?,?,?)""",
                (nome, valor, mes_inicio, ano_inicio, mes_fim, ano_fim)
            )
            return cur.lastrowid

    def buscar_orcamento(self, oid):
        with self._conn() as c:
            return c.execute("SELECT * FROM orcamentos WHERE id=?", (oid,)).fetchone()

    def get_orcamento_ativo(self):
        hoje = date.today()
        ref = hoje.year * 100 + hoje.month
        with self._conn() as c:
            atual = c.execute("""
                SELECT * FROM orcamentos
                WHERE (ano_inicio * 100 + mes_inicio) <= ?
                  AND (ano_fim * 100 + mes_fim) >= ?
                ORDER BY ano_inicio DESC, mes_inicio DESC, id DESC
                LIMIT 1
            """, (ref, ref)).fetchone()
            if atual:
                return atual
            return c.execute("""
                SELECT * FROM orcamentos
                ORDER BY ano_inicio DESC, mes_inicio DESC, id DESC
                LIMIT 1
            """).fetchone()

    def total_pago_periodo(self, mes_inicio, ano_inicio, mes_fim, ano_fim):
        inicio = ano_inicio * 100 + mes_inicio
        fim = ano_fim * 100 + mes_fim
        with self._conn() as c:
            r = c.execute("""
                SELECT COALESCE(SUM(i.valor_pago), 0)
                FROM itens_folha i
                JOIN folhas_pagamento f ON i.folha_id = f.id
                WHERE f.status='finalizada'
                  AND (f.ano * 100 + f.mes) BETWEEN ? AND ?
            """, (inicio, fim)).fetchone()
            return r[0] if r else 0.0

    def total_pago_por_mes_periodo(self, mes_inicio, ano_inicio, mes_fim, ano_fim):
        inicio = ano_inicio * 100 + mes_inicio
        fim = ano_fim * 100 + mes_fim
        with self._conn() as c:
            rows = c.execute("""
                SELECT f.mes, f.ano, COALESCE(SUM(i.valor_pago), 0) as total
                FROM folhas_pagamento f
                LEFT JOIN itens_folha i ON f.id = i.folha_id
                WHERE f.status='finalizada'
                  AND (f.ano * 100 + f.mes) BETWEEN ? AND ?
                GROUP BY f.ano, f.mes
                ORDER BY f.ano, f.mes
            """, (inicio, fim)).fetchall()
            return rows

    def gasto_por_tipo_periodo(self, mes_inicio, ano_inicio, mes_fim, ano_fim):
        inicio = ano_inicio * 100 + mes_inicio
        fim = ano_fim * 100 + mes_fim
        with self._conn() as c:
            return c.execute("""
                SELECT COALESCE(t.codigo, 'Sem tipo') as tipo_codigo,
                       COUNT(i.id) as qtd_pagamentos,
                       COALESCE(SUM(i.valor_pago), 0) as total
                FROM itens_folha i
                JOIN folhas_pagamento f ON i.folha_id = f.id
                JOIN bolsistas b ON i.bolsista_id = b.id
                LEFT JOIN tipos_bolsa t ON b.tipo_bolsa_id = t.id
                WHERE f.status='finalizada'
                  AND (f.ano * 100 + f.mes) BETWEEN ? AND ?
                GROUP BY COALESCE(t.codigo, 'Sem tipo')
                ORDER BY total DESC
            """, (inicio, fim)).fetchall()

    def listar_folhas_periodo(self, mes_inicio, ano_inicio, mes_fim, ano_fim):
        inicio = ano_inicio * 100 + mes_inicio
        fim = ano_fim * 100 + mes_fim
        with self._conn() as c:
            return c.execute("""
                SELECT * FROM folhas_pagamento
                WHERE (ano * 100 + mes) BETWEEN ? AND ?
                ORDER BY ano DESC, mes DESC
            """, (inicio, fim)).fetchall()

    def gasto_por_projeto_periodo(self, mes_inicio, ano_inicio, mes_fim, ano_fim):
        inicio = ano_inicio * 100 + mes_inicio
        fim = ano_fim * 100 + mes_fim
        with self._conn() as c:
            return c.execute("""
                SELECT p.id, p.campus, p.titulo_acao, p.nome_coordenador,
                       COUNT(DISTINCT CASE WHEN b.ativo=1 THEN b.id END) as bolsistas_ativos,
                       COALESCE(SUM(CASE WHEN f.status='finalizada'
                                      AND (f.ano * 100 + f.mes) BETWEEN ? AND ?
                                    THEN i.valor_pago ELSE 0 END), 0) as total_pago_ano
                FROM projetos p
                LEFT JOIN bolsistas b ON b.projeto_id = p.id
                LEFT JOIN itens_folha i ON i.bolsista_id = b.id
                LEFT JOIN folhas_pagamento f ON i.folha_id = f.id
                WHERE p.ativo=1
                GROUP BY p.id
                ORDER BY p.campus, p.titulo_acao
            """, (inicio, fim)).fetchall()

    def _migrar_orcamentos_anuais(self):
        with self._conn() as c:
            qtd = c.execute("SELECT COUNT(*) FROM orcamentos").fetchone()[0]
            if qtd:
                return
            rows = c.execute(
                "SELECT chave, valor FROM configuracoes WHERE chave LIKE 'orcamento_%'"
            ).fetchall()
            for r in rows:
                ano_txt = r["chave"].replace("orcamento_", "")
                if not ano_txt.isdigit():
                    continue
                ano = int(ano_txt)
                valor = float(r["valor"])
                c.execute("""INSERT INTO orcamentos
                    (nome, valor, mes_inicio, ano_inicio, mes_fim, ano_fim)
                    VALUES (?,?,?,?,?,?)""",
                    (f"Orcamento {ano}", valor, 1, ano, 12, ano)
                )

    def _migrar_planos_trabalho_projetos(self):
        with self._conn() as c:
            colunas = {
                row["name"]
                for row in c.execute("PRAGMA table_info(projetos)").fetchall()
            }
            if "numero_plano_trabalho_2" not in colunas:
                c.execute(
                    "ALTER TABLE projetos ADD COLUMN numero_plano_trabalho_2 TEXT DEFAULT ''"
                )

    # ─── TIPOS DE BOLSA ───────────────────────────────────────────────────────

    def listar_tipos_bolsa(self, apenas_ativos=False):
        with self._conn() as c:
            q = "SELECT * FROM tipos_bolsa"
            if apenas_ativos:
                q += " WHERE ativo=1"
            return c.execute(q + " ORDER BY codigo").fetchall()

    def buscar_tipo_bolsa(self, tid):
        with self._conn() as c:
            return c.execute("SELECT * FROM tipos_bolsa WHERE id=?", (tid,)).fetchone()

    def buscar_tipo_bolsa_por_codigo(self, codigo):
        with self._conn() as c:
            return c.execute("SELECT * FROM tipos_bolsa WHERE codigo=?", (codigo,)).fetchone()

    def salvar_tipo_bolsa(self, dados, tid=None):
        # dados = (codigo, descricao, valor, ativo)
        with self._conn() as c:
            if tid:
                c.execute(
                    "UPDATE tipos_bolsa SET codigo=?, descricao=?, valor=?, ativo=? WHERE id=?",
                    (*dados, tid)
                )
            else:
                c.execute(
                    "INSERT INTO tipos_bolsa (codigo, descricao, valor, ativo) VALUES (?,?,?,?)",
                    dados
                )

    def toggle_tipo_bolsa(self, tid):
        with self._conn() as c:
            c.execute("UPDATE tipos_bolsa SET ativo = 1 - ativo WHERE id=?", (tid,))

    # ─── PROJETOS ─────────────────────────────────────────────────────────────

    def listar_projetos(self, apenas_ativos=False):
        with self._conn() as c:
            q = """SELECT *,
                          numero_processo_sipac AS sipac,
                          nome_coordenador AS coordenador,
                          numero_plano_trabalho AS plano_trabalho,
                          numero_plano_trabalho_2 AS plano_trabalho_2,
                          trim(
                              CASE
                                  WHEN COALESCE(trim(numero_plano_trabalho), '') <> ''
                                   AND COALESCE(trim(numero_plano_trabalho_2), '') <> ''
                                  THEN trim(numero_plano_trabalho) || ' / ' || trim(numero_plano_trabalho_2)
                                  ELSE COALESCE(NULLIF(trim(numero_plano_trabalho), ''), trim(numero_plano_trabalho_2), '')
                              END
                          ) AS planos_trabalho
                   FROM projetos"""
            if apenas_ativos:
                q += " WHERE ativo=1"
            return c.execute(q + " ORDER BY campus, titulo_acao").fetchall()

    def buscar_projeto(self, pid):
        with self._conn() as c:
            return c.execute("""SELECT *,
                                      numero_processo_sipac AS sipac,
                                      nome_coordenador AS coordenador,
                                      numero_plano_trabalho AS plano_trabalho,
                                      numero_plano_trabalho_2 AS plano_trabalho_2,
                                      trim(
                                          CASE
                                              WHEN COALESCE(trim(numero_plano_trabalho), '') <> ''
                                               AND COALESCE(trim(numero_plano_trabalho_2), '') <> ''
                                              THEN trim(numero_plano_trabalho) || ' / ' || trim(numero_plano_trabalho_2)
                                              ELSE COALESCE(NULLIF(trim(numero_plano_trabalho), ''), trim(numero_plano_trabalho_2), '')
                                          END
                                      ) AS planos_trabalho
                               FROM projetos WHERE id=?""", (pid,)).fetchone()

    def buscar_projeto_por_plano_trabalho(self, plano_trabalho):
        plano_trabalho = (plano_trabalho or "").strip()
        if not plano_trabalho:
            return None
        with self._conn() as c:
            return c.execute("""SELECT *,
                                      numero_processo_sipac AS sipac,
                                      nome_coordenador AS coordenador,
                                      numero_plano_trabalho AS plano_trabalho,
                                      numero_plano_trabalho_2 AS plano_trabalho_2,
                                      trim(
                                          CASE
                                              WHEN COALESCE(trim(numero_plano_trabalho), '') <> ''
                                               AND COALESCE(trim(numero_plano_trabalho_2), '') <> ''
                                              THEN trim(numero_plano_trabalho) || ' / ' || trim(numero_plano_trabalho_2)
                                              ELSE COALESCE(NULLIF(trim(numero_plano_trabalho), ''), trim(numero_plano_trabalho_2), '')
                                          END
                                      ) AS planos_trabalho
                               FROM projetos
                               WHERE upper(trim(numero_plano_trabalho)) = upper(trim(?))
                                  OR upper(trim(numero_plano_trabalho_2)) = upper(trim(?))
                               LIMIT 1""", (plano_trabalho, plano_trabalho)).fetchone()

    def salvar_projeto(self, dados, pid=None):
        # dados = (sipac, coordenador, titulo, campus, plano_trab, plano_trab_2, ativo)
        with self._conn() as c:
            if pid:
                c.execute("""UPDATE projetos SET numero_processo_sipac=?, nome_coordenador=?,
                    titulo_acao=?, campus=?, numero_plano_trabalho=?, numero_plano_trabalho_2=?,
                    ativo=? WHERE id=?""",
                          (*dados, pid))
            else:
                c.execute("""INSERT INTO projetos
                    (numero_processo_sipac, nome_coordenador, titulo_acao, campus,
                     numero_plano_trabalho, numero_plano_trabalho_2, ativo)
                    VALUES (?,?,?,?,?,?,?)""", dados)

    def excluir_projeto(self, pid):
        with self._conn() as c:
            c.execute("DELETE FROM projetos WHERE id=?", (pid,))

    def listar_campus(self):
        with self._conn() as c:
            rows = c.execute(
                "SELECT DISTINCT campus FROM projetos WHERE ativo=1 ORDER BY campus"
            ).fetchall()
            return [r["campus"] for r in rows]

    # ─── BOLSISTAS ────────────────────────────────────────────────────────────

    def listar_bolsistas(self, projeto_id=None, apenas_ativos=False):
        with self._conn() as c:
            q = """SELECT b.*, p.titulo_acao as nome_projeto, p.campus,
                          p.titulo_acao, b.tipo_bolsa_id as tipo_id,
                          t.codigo as tipo_codigo, t.descricao as tipo_descricao,
                          t.valor as tipo_valor, t.valor as valor
                   FROM bolsistas b
                   LEFT JOIN projetos p ON b.projeto_id = p.id
                   LEFT JOIN tipos_bolsa t ON b.tipo_bolsa_id = t.id
                   WHERE 1=1"""
            params = []
            if projeto_id:
                q += " AND b.projeto_id=?"
                params.append(projeto_id)
            if apenas_ativos:
                q += " AND b.ativo=1"
            return c.execute(q + " ORDER BY p.campus, b.nome", params).fetchall()

    def buscar_bolsista(self, bid):
        with self._conn() as c:
            return c.execute("""SELECT b.*, p.titulo_acao as nome_projeto, p.campus,
                          p.titulo_acao, b.tipo_bolsa_id as tipo_id,
                          t.codigo as tipo_codigo, t.descricao as tipo_descricao,
                          t.valor as tipo_valor, t.valor as valor
                   FROM bolsistas b
                   LEFT JOIN projetos p ON b.projeto_id = p.id
                   LEFT JOIN tipos_bolsa t ON b.tipo_bolsa_id = t.id
                   WHERE b.id=?""", (bid,)).fetchone()

    def buscar_bolsista_por_cpf(self, cpf):
        cpf = (cpf or "").strip()
        if not cpf:
            return None
        with self._conn() as c:
            return c.execute("""SELECT b.*, p.titulo_acao as nome_projeto, p.campus,
                          p.titulo_acao, b.tipo_bolsa_id as tipo_id,
                          t.codigo as tipo_codigo, t.descricao as tipo_descricao,
                          t.valor as tipo_valor, t.valor as valor
                   FROM bolsistas b
                   LEFT JOIN projetos p ON b.projeto_id = p.id
                   LEFT JOIN tipos_bolsa t ON b.tipo_bolsa_id = t.id
                   WHERE b.cpf=?""", (cpf,)).fetchone()

    def buscar_bolsista_por_nome(self, nome):
        nome = (nome or "").strip()
        if not nome:
            return None
        with self._conn() as c:
            return c.execute("""SELECT b.*, p.titulo_acao as nome_projeto, p.campus,
                          p.titulo_acao, b.tipo_bolsa_id as tipo_id,
                          t.codigo as tipo_codigo, t.descricao as tipo_descricao,
                          t.valor as tipo_valor, t.valor as valor
                   FROM bolsistas b
                   LEFT JOIN projetos p ON b.projeto_id = p.id
                   LEFT JOIN tipos_bolsa t ON b.tipo_bolsa_id = t.id
                   WHERE lower(trim(b.nome))=lower(trim(?))""", (nome,)).fetchone()

    def criar_bolsista_minimo(self, nome, cpf="", banco="", agencia="", conta="",
                              operacao="", identificacao_pt="", projeto_id=None, tipo_bolsa_id=None,
                              data_inicio=""):
        dados = (
            nome, cpf, banco, agencia, conta, operacao, identificacao_pt,
            projeto_id, tipo_bolsa_id, data_inicio, None, 1
        )
        with self._conn() as c:
            cur = c.execute("""INSERT INTO bolsistas
                (nome,cpf,banco,agencia,conta,operacao,identificacao_pt,
                 projeto_id,tipo_bolsa_id,data_inicio,data_desligamento,ativo)
                VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""", dados)
            return cur.lastrowid

    def definir_status_bolsista(self, bid, ativo, data_desligamento=None):
        with self._conn() as c:
            if ativo:
                c.execute(
                    "UPDATE bolsistas SET ativo=1, data_desligamento='' WHERE id=?",
                    (bid,)
                )
            else:
                c.execute(
                    "UPDATE bolsistas SET ativo=0, data_desligamento=? WHERE id=?",
                    (data_desligamento or "", bid)
                )

    def vincular_bolsista_projeto(self, bid, projeto_id, identificacao_pt=None):
        if not projeto_id:
            return
        with self._conn() as c:
            if identificacao_pt is None:
                c.execute(
                    "UPDATE bolsistas SET projeto_id=? WHERE id=?",
                    (projeto_id, bid)
                )
            else:
                c.execute(
                    "UPDATE bolsistas SET projeto_id=?, identificacao_pt=? WHERE id=?",
                    (projeto_id, identificacao_pt, bid)
                )

    def salvar_bolsista(self, dados, bid=None):
        # dados = (nome,cpf,banco,agencia,conta,operacao,identificacao_pt,
        #          projeto_id,tipo_bolsa_id,data_inicio,data_desligamento,ativo)
        with self._conn() as c:
            if bid:
                c.execute("""UPDATE bolsistas SET nome=?,cpf=?,banco=?,agencia=?,conta=?,
                    operacao=?,identificacao_pt=?,projeto_id=?,tipo_bolsa_id=?,
                    data_inicio=?,data_desligamento=?,ativo=? WHERE id=?""",
                          (*dados, bid))
            else:
                c.execute("""INSERT INTO bolsistas
                    (nome,cpf,banco,agencia,conta,operacao,identificacao_pt,
                     projeto_id,tipo_bolsa_id,data_inicio,data_desligamento,ativo)
                    VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""", dados)

    def excluir_bolsista(self, bid):
        with self._conn() as c:
            c.execute("DELETE FROM bolsistas WHERE id=?", (bid,))

    def bolsistas_ativos_no_mes(self, mes, ano):
        dias_no_mes = calendar.monthrange(ano, mes)[1]
        primeiro = date(ano, mes, 1).isoformat()
        ultimo = date(ano, mes, dias_no_mes).isoformat()
        with self._conn() as c:
            return c.execute("""
                SELECT b.*, p.titulo_acao as nome_projeto, p.campus,
                       t.codigo as tipo_codigo, t.valor as tipo_valor
                FROM bolsistas b
                LEFT JOIN projetos p ON b.projeto_id = p.id
                LEFT JOIN tipos_bolsa t ON b.tipo_bolsa_id = t.id
                WHERE b.data_inicio <= ?
                  AND (b.data_desligamento = '' OR b.data_desligamento IS NULL
                       OR b.data_desligamento >= ?)
                ORDER BY p.campus, b.nome
            """, (ultimo, primeiro)).fetchall()

    # ─── FOLHAS DE PAGAMENTO ─────────────────────────────────────────────────

    def listar_folhas(self, ano=None):
        with self._conn() as c:
            q = """SELECT f.*, COUNT(i.id) as qtd_bolsistas,
                          COALESCE(SUM(i.valor_pago), 0) as total_pago
                   FROM folhas_pagamento f
                   LEFT JOIN itens_folha i ON f.id = i.folha_id
                   WHERE 1=1"""
            params = []
            if ano:
                q += " AND f.ano=?"
                params.append(ano)
            q += " GROUP BY f.id ORDER BY f.ano DESC, f.mes DESC"
            return c.execute(q, params).fetchall()

    def buscar_folha_por_mes_ano(self, mes, ano):
        with self._conn() as c:
            return c.execute(
                "SELECT * FROM folhas_pagamento WHERE mes=? AND ano=?", (mes, ano)
            ).fetchone()

    def buscar_ou_criar_folha(self, mes, ano):
        with self._conn() as c:
            c.execute("INSERT OR IGNORE INTO folhas_pagamento (mes, ano) VALUES (?,?)", (mes, ano))
            return c.execute(
                "SELECT * FROM folhas_pagamento WHERE mes=? AND ano=?", (mes, ano)
            ).fetchone()

    def ultima_folha_antes(self, mes, ano):
        with self._conn() as c:
            return c.execute("""
                SELECT * FROM folhas_pagamento
                WHERE (ano < ? OR (ano = ? AND mes < ?))
                ORDER BY ano DESC, mes DESC
                LIMIT 1
            """, (ano, ano, mes)).fetchone()

    def bolsistas_ids_pagos_em_folha(self, folha_id):
        with self._conn() as c:
            rows = c.execute(
                "SELECT DISTINCT bolsista_id FROM itens_folha WHERE folha_id=?",
                (folha_id,)
            ).fetchall()
            return {r["bolsista_id"] for r in rows if r["bolsista_id"] is not None}

    def salvar_itens_folha(self, folha_id, itens):
        with self._conn() as c:
            c.execute("DELETE FROM itens_folha WHERE folha_id=?", (folha_id,))
            c.executemany("""INSERT INTO itens_folha
                (folha_id, bolsista_id, dias_trabalhados, dias_mes,
                 valor_calculado, valor_pago, observacao)
                VALUES (?,?,?,?,?,?,?)""", itens)

    def finalizar_folha(self, folha_id):
        with self._conn() as c:
            c.execute("UPDATE folhas_pagamento SET status='finalizada' WHERE id=?", (folha_id,))

    def reabrir_folha(self, folha_id):
        with self._conn() as c:
            c.execute("UPDATE folhas_pagamento SET status='rascunho' WHERE id=?", (folha_id,))

    def excluir_folha(self, folha_id):
        with self._conn() as c:
            c.execute("DELETE FROM folhas_pagamento WHERE id=?", (folha_id,))

    def listar_itens_folha(self, folha_id):
        with self._conn() as c:
            return c.execute("""
                SELECT i.*, b.nome, b.cpf, b.banco, b.agencia, b.conta,
                       b.operacao, b.identificacao_pt,
                       t.codigo as tipo_codigo, t.valor as tipo_valor,
                       p.campus, p.titulo_acao as nome_projeto
                FROM itens_folha i
                JOIN bolsistas b ON i.bolsista_id = b.id
                LEFT JOIN tipos_bolsa t ON b.tipo_bolsa_id = t.id
                LEFT JOIN projetos p ON b.projeto_id = p.id
                WHERE i.folha_id=?
                ORDER BY p.campus, b.nome
            """, (folha_id,)).fetchall()

    # ─── RELATÓRIOS / DASHBOARD ───────────────────────────────────────────────

    def total_pago_ano(self, ano):
        with self._conn() as c:
            r = c.execute("""
                SELECT COALESCE(SUM(i.valor_pago), 0)
                FROM itens_folha i
                JOIN folhas_pagamento f ON i.folha_id = f.id
                WHERE f.status='finalizada' AND f.ano=?
            """, (ano,)).fetchone()
            return r[0] if r else 0.0

    def total_pago_por_mes(self, ano):
        with self._conn() as c:
            rows = c.execute("""
                SELECT f.mes, COALESCE(SUM(i.valor_pago), 0) as total
                FROM folhas_pagamento f
                LEFT JOIN itens_folha i ON f.id = i.folha_id
                WHERE f.status='finalizada' AND f.ano=?
                GROUP BY f.mes ORDER BY f.mes
            """, (ano,)).fetchall()
            return {r["mes"]: r["total"] for r in rows}

    def gasto_por_projeto(self, ano):
        with self._conn() as c:
            return c.execute("""
                SELECT p.id, p.campus, p.titulo_acao, p.nome_coordenador,
                       COUNT(DISTINCT CASE WHEN b.ativo=1 THEN b.id END) as bolsistas_ativos,
                       COALESCE(SUM(CASE WHEN f.status='finalizada' AND f.ano=?
                                    THEN i.valor_pago ELSE 0 END), 0) as total_pago_ano
                FROM projetos p
                LEFT JOIN bolsistas b ON b.projeto_id = p.id
                LEFT JOIN itens_folha i ON i.bolsista_id = b.id
                LEFT JOIN folhas_pagamento f ON i.folha_id = f.id
                WHERE p.ativo=1
                GROUP BY p.id
                ORDER BY p.campus, p.titulo_acao
            """, (ano,)).fetchall()

    def gasto_mensal_estimado(self):
        with self._conn() as c:
            r = c.execute("""
                SELECT COALESCE(SUM(t.valor), 0)
                FROM bolsistas b
                JOIN tipos_bolsa t ON b.tipo_bolsa_id = t.id
                WHERE b.ativo=1
            """).fetchone()
            return r[0] if r else 0.0

    def total_bolsistas_ativos(self):
        with self._conn() as c:
            r = c.execute("SELECT COUNT(*) FROM bolsistas WHERE ativo=1").fetchone()
            return r[0] if r else 0
