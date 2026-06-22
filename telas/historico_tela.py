import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import sys, os, calendar
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from utils import (formatar_moeda, calcular_dias_trabalhados, calcular_valor,
                   nome_mes, validar_data, mes_atual, ano_atual,
                   formatar_data, formatar_data_hora)
from importador_docx import extrair_folha_docx, importar_folha_docx

VERDE_ESCURO = "#1B6B2F"
VERDE_MEDIO  = "#2f9e41"
VERDE_CLARO  = "#e8f5e9"
BG           = "#f5f7f5"
TEXTO        = "#1a2e1a"
AMARELO      = "#f39c12"
VERMELHO     = "#c0392b"
BRANCO       = "#FFFFFF"

MESES = [
    "Janeiro", "Fevereiro", "Março", "Abril", "Maio", "Junho",
    "Julho", "Agosto", "Setembro", "Outubro", "Novembro", "Dezembro"
]


# ─────────────────────────────────────────────────────────────────────────────
# Diálogo de Detalhes da Folha
# ─────────────────────────────────────────────────────────────────────────────

class DetalhesFolhaDialog(tk.Toplevel):
    def __init__(self, parent, db, folha_id):
        super().__init__(parent)
        self.db = db
        self.folha_id = folha_id

        folha = db.buscar_folha_por_mes_ano(
            *self._get_mes_ano_from_id(folha_id)
        )
        if folha is None:
            # fallback: busca direta por id
            folha = self._buscar_folha_by_id(folha_id)

        self.folha = folha
        mes_str = nome_mes(folha["mes"]) if folha else "?"
        ano_str = str(folha["ano"]) if folha else "?"

        self.title(f"Folha — {mes_str}/{ano_str}")
        self.geometry("950x580")
        self.resizable(True, True)
        self.configure(bg=BG)
        self.grab_set()

        self._build_ui(mes_str, ano_str)
        self._carregar()

    def _get_mes_ano_from_id(self, folha_id):
        """Busca mes/ano pelo id da folha via query direta."""
        try:
            with self.db._conn() as c:
                row = c.execute(
                    "SELECT mes, ano FROM folhas_pagamento WHERE id=?", (folha_id,)
                ).fetchone()
                if row:
                    return row["mes"], row["ano"]
        except Exception:
            pass
        return 1, ano_atual()

    def _buscar_folha_by_id(self, folha_id):
        try:
            with self.db._conn() as c:
                return c.execute(
                    "SELECT * FROM folhas_pagamento WHERE id=?", (folha_id,)
                ).fetchone()
        except Exception:
            return None

    def _build_ui(self, mes_str, ano_str):
        # Header
        header = tk.Frame(self, bg=VERDE_ESCURO, height=50)
        header.pack(fill="x")
        header.pack_propagate(False)
        tk.Label(header,
                 text=f"Detalhes — {mes_str}/{ano_str}",
                 bg=VERDE_ESCURO, fg=BRANCO,
                 font=("Helvetica", 13, "bold")).pack(side="left", padx=18, pady=12)

        # Treeview
        container = tk.Frame(self, bg=BG)
        container.pack(fill="both", expand=True, padx=12, pady=10)

        style = ttk.Style()
        style.configure("Treeview", rowheight=26, font=("Helvetica", 10),
                         fieldbackground=BRANCO)
        style.configure("Treeview.Heading", font=("Helvetica", 10, "bold"),
                         background=VERDE_CLARO, foreground=TEXTO)
        style.map("Treeview.Heading",
                  background=[("active", "#d7edd9")],
                  foreground=[("active", TEXTO)])
        style.map("Treeview",
                  background=[("selected", VERDE_CLARO)],
                  foreground=[("selected", TEXTO)])

        cols = ("campus", "pt", "nome", "tipo", "dias_trab", "dias_mes",
                "valor_calc", "valor_pago")
        self.tree = ttk.Treeview(container, columns=cols, show="headings",
                                  selectmode="browse")

        specs = [
            ("campus",     "Campus",         110, "center"),
            ("pt",         "Identificação PT", 150, "center"),
            ("nome",       "Bolsista",        200, "w"),
            ("tipo",       "Tipo",             70, "center"),
            ("dias_trab",  "Dias Trab.",       75, "center"),
            ("dias_mes",   "Dias Mês",         75, "center"),
            ("valor_calc", "Calculado",       100, "center"),
            ("valor_pago", "Pago",            100, "center"),
        ]
        for col_id, heading, width, anchor in specs:
            self.tree.heading(col_id, text=heading)
            self.tree.column(col_id, width=width, anchor=anchor, minwidth=50)

        self.tree.tag_configure("par", background="#f0f7f1")
        self.tree.tag_configure("impar", background=BRANCO)

        vsb = ttk.Scrollbar(container, orient="vertical", command=self.tree.yview)
        hsb = ttk.Scrollbar(container, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)

        vsb.pack(side="right", fill="y")
        hsb.pack(side="bottom", fill="x")
        self.tree.pack(fill="both", expand=True)

        # Total
        self.total_frame = tk.Frame(self, bg=VERDE_ESCURO, height=36)
        self.total_frame.pack(fill="x", padx=12, pady=(0, 6))
        self.total_frame.pack_propagate(False)

        self.lbl_total = tk.Label(self.total_frame, text="Total: R$ 0,00",
                                   bg=VERDE_ESCURO, fg=BRANCO,
                                   font=("Helvetica", 12, "bold"))
        self.lbl_total.pack(side="left", padx=16, pady=6)

        self.lbl_qtd = tk.Label(self.total_frame, text="Nº bolsistas: 0",
                                  bg=VERDE_ESCURO, fg=BRANCO,
                                  font=("Helvetica", 10))
        self.lbl_qtd.pack(side="right", padx=16, pady=6)

        # Botões rodapé
        btn_bar = tk.Frame(self, bg=BG, pady=8)
        btn_bar.pack(fill="x", padx=12)

        tk.Button(btn_bar, text="Exportar Excel", bg=AMARELO, fg=TEXTO,
                  font=("Helvetica", 10, "bold"), bd=0, padx=14, pady=7,
                  cursor="hand2", command=self._exportar).pack(side="left", padx=(0, 10))

        tk.Button(btn_bar, text="Fechar", bg=VERDE_ESCURO, fg=BRANCO,
                  font=("Helvetica", 10, "bold"), bd=0, padx=14, pady=7,
                  cursor="hand2", command=self.destroy).pack(side="right")

    def _carregar(self):
        for row in self.tree.get_children():
            self.tree.delete(row)

        itens = self.db.listar_itens_folha(self.folha_id)
        total = 0.0
        for i, item in enumerate(itens):
            tag = "par" if i % 2 == 0 else "impar"
            self.tree.insert("", "end", iid=str(i), tags=(tag,), values=(
                item["campus"] or "",
                item["identificacao_pt"] or "",
                item["nome"] or "",
                item["tipo_codigo"] or "",
                item["dias_trabalhados"],
                item["dias_mes"],
                f"{item['valor_calculado']:.2f}",
                f"{item['valor_pago']:.2f}",
            ))
            total += item["valor_pago"]

        self.lbl_total.config(text=f"Total: {formatar_moeda(total)}")
        self.lbl_qtd.config(text=f"Nº bolsistas: {len(itens)}")

    def _exportar(self):
        if not self.folha:
            messagebox.showerror("Erro", "Dados da folha não encontrados.", parent=self)
            return

        itens = self.db.listar_itens_folha(self.folha_id)
        if not itens:
            messagebox.showwarning("Aviso", "Folha sem itens para exportar.", parent=self)
            return

        try:
            from exportar import exportar_folha_excel
            caminho = exportar_folha_excel(self.folha, itens)
        except ImportError:
            messagebox.showerror("Erro",
                "Módulo openpyxl não encontrado.\nInstale com: pip install openpyxl",
                parent=self)
            return
        except Exception as exc:
            messagebox.showerror("Erro", f"Falha ao exportar:\n{exc}", parent=self)
            return

        messagebox.showinfo("Exportado",
            f"Arquivo gerado com sucesso:\n{caminho}", parent=self)
        try:
            os.startfile(caminho)
        except Exception:
            pass


# ─────────────────────────────────────────────────────────────────────────────
# Tela Principal de Histórico
# ─────────────────────────────────────────────────────────────────────────────

class HistoricoTela(tk.Frame):
    def __init__(self, parent, db):
        super().__init__(parent, bg=BG)
        self.db = db
        self._folhas_map = {}   # {str(folha_id): row_dict}
        self._build_ui()
        self._carregar()

    # ─────────────────────────────────────────────────────────────────────────
    # Construção da Interface
    # ─────────────────────────────────────────────────────────────────────────

    def _build_ui(self):
        self._build_header()
        self._build_filtros()
        self._build_treeview()
        self._build_botoes()

    def _build_header(self):
        header = tk.Frame(self, bg=VERDE_ESCURO, height=55)
        header.pack(fill="x")
        header.pack_propagate(False)

        tk.Label(header, text="Histórico de Folhas", bg=VERDE_ESCURO, fg=BRANCO,
                 font=("Helvetica", 15, "bold")).pack(side="left", padx=20, pady=15)

        btn_frame = tk.Frame(header, bg=VERDE_ESCURO)
        btn_frame.pack(side="right", padx=15, pady=10)

        tk.Button(btn_frame, text="Atualizar", bg=VERDE_MEDIO, fg=BRANCO,
                  font=("Helvetica", 9, "bold"), bd=0, padx=10, pady=5,
                  cursor="hand2", command=self._carregar).pack(side="left", padx=4)

        tk.Button(btn_frame, text="Importar DOCX", bg=AMARELO, fg=TEXTO,
                  font=("Helvetica", 9, "bold"), bd=0, padx=10, pady=5,
                  cursor="hand2", command=self._importar_docx).pack(side="left", padx=4)

    def _build_filtros(self):
        filtro = tk.Frame(self, bg=BG, pady=8)
        filtro.pack(fill="x", padx=15)

        tk.Label(filtro, text="Ano:", bg=BG, fg=TEXTO,
                 font=("Helvetica", 10)).pack(side="left")

        anos = ["Todos os anos"] + [str(a) for a in range(ano_atual() - 4, ano_atual() + 2)]
        self.combo_ano = ttk.Combobox(filtro, state="readonly", width=14,
                                       font=("Helvetica", 10), values=anos)
        self.combo_ano.current(0)
        self.combo_ano.pack(side="left", padx=(5, 12))

        tk.Button(filtro, text="Filtrar", bg=VERDE_ESCURO, fg=BRANCO,
                  font=("Helvetica", 10, "bold"), bd=0, padx=12, pady=4,
                  cursor="hand2", command=self._carregar).pack(side="left", padx=(0, 10))

        tk.Button(filtro, text="Atualizar", bg=VERDE_MEDIO, fg=BRANCO,
                  font=("Helvetica", 10, "bold"), bd=0, padx=12, pady=4,
                  cursor="hand2",
                  command=lambda: (self.combo_ano.current(0), self._carregar())
                  ).pack(side="left")

    def _build_treeview(self):
        lf = tk.LabelFrame(self, text="Folhas Geradas", bg=BG, fg=TEXTO,
                            font=("Helvetica", 10, "bold"), padx=6, pady=6)
        lf.pack(fill="both", expand=True, padx=15, pady=(0, 5))

        style = ttk.Style()
        style.configure("Treeview", rowheight=26, font=("Helvetica", 10),
                         fieldbackground=BRANCO)
        style.configure("Treeview.Heading", font=("Helvetica", 10, "bold"),
                         background=VERDE_CLARO, foreground=TEXTO)
        style.map("Treeview.Heading",
                  background=[("active", "#d7edd9")],
                  foreground=[("active", TEXTO)])
        style.map("Treeview",
                  background=[("selected", VERDE_CLARO)],
                  foreground=[("selected", TEXTO)])

        cols = ("mes_ano", "qtd", "total", "status", "criado_em")
        self.tree = ttk.Treeview(lf, columns=cols, show="headings",
                                   selectmode="browse")

        specs = [
            ("mes_ano",   "Mês/Ano",    110, "center"),
            ("qtd",       "Bolsistas",   90, "center"),
            ("total",     "Total Pago", 130, "center"),
            ("status",    "Status",     100, "center"),
            ("criado_em", "Criada em",  140, "center"),
        ]
        for col_id, heading, width, anchor in specs:
            self.tree.heading(col_id, text=heading)
            self.tree.column(col_id, width=width, anchor=anchor, minwidth=60)

        self.tree.tag_configure("finalizada",
                                 foreground=VERDE_MEDIO,
                                 font=("Helvetica", 10, "bold"))
        self.tree.tag_configure("rascunho", foreground=AMARELO)

        vsb = ttk.Scrollbar(lf, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=vsb.set)
        vsb.pack(side="right", fill="y")
        self.tree.pack(fill="both", expand=True)

        self.tree.bind("<Double-1>", lambda e: self._ver_detalhes())

    def _build_botoes(self):
        btn_bar = tk.Frame(self, bg=BG, pady=8)
        btn_bar.pack(fill="x", padx=15)

        tk.Button(btn_bar, text="Ver Detalhes", bg=VERDE_ESCURO, fg=BRANCO,
                  font=("Helvetica", 10, "bold"), bd=0, padx=14, pady=7,
                  cursor="hand2", command=self._ver_detalhes).pack(side="left", padx=(0, 8))

        tk.Button(btn_bar, text="Exportar Excel", bg=AMARELO, fg=TEXTO,
                  font=("Helvetica", 10, "bold"), bd=0, padx=14, pady=7,
                  cursor="hand2", command=self._exportar).pack(side="left", padx=(0, 8))

        tk.Button(btn_bar, text="Reabrir", bg="#e67e22", fg=BRANCO,
                  font=("Helvetica", 10, "bold"), bd=0, padx=14, pady=7,
                  cursor="hand2", command=self._reabrir).pack(side="left", padx=(0, 8))

        tk.Button(btn_bar, text="Excluir", bg=VERMELHO, fg=BRANCO,
                  font=("Helvetica", 10, "bold"), bd=0, padx=14, pady=7,
                  cursor="hand2", command=self._excluir).pack(side="left")

        tk.Button(btn_bar, text="Importar DOCX", bg=VERDE_MEDIO, fg=BRANCO,
                  font=("Helvetica", 10, "bold"), bd=0, padx=14, pady=7,
                  cursor="hand2", command=self._importar_docx).pack(side="right")

    # ─────────────────────────────────────────────────────────────────────────
    # Lógica
    # ─────────────────────────────────────────────────────────────────────────

    def _carregar(self):
        for row in self.tree.get_children():
            self.tree.delete(row)

        self._folhas_map = {}

        ano_sel = self.combo_ano.get()
        try:
            ano_filtro = int(ano_sel)
            folhas = self.db.listar_folhas(ano=ano_filtro)
        except (ValueError, TypeError):
            folhas = self.db.listar_folhas()

        for f in folhas:
            fid = str(f["id"])
            self._folhas_map[fid] = f

            mes_ano_str = f"{nome_mes(f['mes'])}/{f['ano']}"
            total_str = formatar_moeda(f["total_pago"]) if f["total_pago"] else "R$ 0,00"
            status_cap = str(f["status"]).capitalize()

            # Formata data de criação
            criado = formatar_data_hora(f["criado_em"])

            tag = f["status"] if f["status"] in ("finalizada", "rascunho") else ""

            self.tree.insert("", "end", iid=fid, tags=(tag,), values=(
                mes_ano_str,
                f["qtd_bolsistas"],
                total_str,
                status_cap,
                criado,
            ))

    def _selecao_atual(self):
        """Retorna (iid, folha_dict) da linha selecionada ou (None, None)."""
        sel = self.tree.selection()
        if not sel:
            return None, None
        iid = sel[0]
        folha = self._folhas_map.get(iid)
        return iid, folha

    def _importar_docx(self):
        caminho = filedialog.askopenfilename(
            title="Selecionar folha de pagamento DOCX",
            filetypes=[("Word", "*.docx"), ("Todos os arquivos", "*.*")],
            parent=self,
        )
        if not caminho:
            return

        try:
            mes, ano, registros = extrair_folha_docx(caminho)
        except ImportError:
            messagebox.showerror(
                "Dependencia ausente",
                "A biblioteca python-docx nao esta instalada.\nExecute instalar.bat e tente novamente.",
                parent=self,
            )
            return
        except Exception as exc:
            messagebox.showerror("Erro", f"Nao foi possivel ler o arquivo:\n{exc}", parent=self)
            return

        if not registros:
            messagebox.showwarning("Sem dados", "Nenhum pagamento foi encontrado no arquivo.", parent=self)
            return

        folha = self.db.buscar_folha_por_mes_ano(mes, ano)
        substituir = False
        if folha and self.db.listar_itens_folha(folha["id"]):
            substituir = messagebox.askyesno(
                "Substituir folha existente",
                f"Ja existe uma folha com itens para {nome_mes(mes)}/{ano}.\n\n"
                "Deseja substituir os itens atuais pelos dados do DOCX?",
                parent=self,
            )
            if not substituir:
                return

        total = sum(r.valor_pago for r in registros)
        confirmar = messagebox.askyesno(
            "Confirmar importacao",
            f"Importar {len(registros)} pagamentos de {nome_mes(mes)}/{ano}?\n\n"
            f"Total encontrado: {formatar_moeda(total)}\n"
            "A folha sera marcada como finalizada.",
            parent=self,
        )
        if not confirmar:
            return

        atualizar_status = messagebox.askyesno(
            "Atualizar status dos bolsistas",
            "Deseja atualizar o status dos bolsistas com base nesta folha?\n\n"
            "Quem esta na folha sera mantido como ativo.\n"
            "Quem estava na folha anterior e nao aparece nesta sera marcado como inativo.\n"
            "Quem recebeu valor proporcional tambem sera marcado como inativo.\n"
            f"A data aproximada de saida sera dia 20 do mes anterior a {nome_mes(mes)}/{ano}.",
            parent=self,
        )

        try:
            resultado = importar_folha_docx(
                self.db,
                caminho,
                substituir=substituir,
                finalizar=True,
                atualizar_status=atualizar_status,
            )
        except Exception as exc:
            messagebox.showerror("Erro", f"Falha ao importar:\n{exc}", parent=self)
            return

        self._carregar()
        status_msg = ""
        if atualizar_status:
            if resultado.get("primeira_folha_status"):
                status_msg = (
                    f"\nAtivados: {resultado['ativados']}\n"
                    "Primeira folha importada: nenhum bolsista foi marcado como inativo."
                )
            else:
                status_msg = (
                    f"\nAtivados: {resultado['ativados']}\n"
                    f"Inativados ausentes: {resultado['inativados_ausentes']}\n"
                    f"Inativados proporcionais: {resultado['inativados_proporcionais']}\n"
                    f"Data de saida: {formatar_data(resultado['data_desligamento'])}"
                )
        messagebox.showinfo(
            "Importacao concluida",
            f"Folha de {nome_mes(resultado['mes'])}/{resultado['ano']} importada.\n\n"
            f"Pagamentos: {resultado['qtd']}\n"
            f"Total: {formatar_moeda(resultado['total'])}\n"
            f"Bolsistas novos: {resultado['criados']}\n"
            f"Bolsistas ja cadastrados: {resultado['reaproveitados']}\n"
            f"Vinculados a projetos: {resultado['vinculados_projeto']}"
            f"{status_msg}",
            parent=self,
        )

    def _ver_detalhes(self):
        iid, folha = self._selecao_atual()
        if not folha:
            messagebox.showwarning("Aviso", "Selecione uma folha.", parent=self)
            return
        DetalhesFolhaDialog(self, self.db, folha["id"])

    def _exportar(self):
        iid, folha = self._selecao_atual()
        if not folha:
            messagebox.showwarning("Aviso", "Selecione uma folha para exportar.", parent=self)
            return

        itens = self.db.listar_itens_folha(folha["id"])
        if not itens:
            messagebox.showwarning("Aviso", "Esta folha não possui itens.", parent=self)
            return

        try:
            from exportar import exportar_folha_excel
            caminho = exportar_folha_excel(folha, itens)
        except ImportError:
            messagebox.showerror("Erro",
                "Módulo openpyxl não encontrado.\nInstale com: pip install openpyxl",
                parent=self)
            return
        except Exception as exc:
            messagebox.showerror("Erro", f"Falha ao exportar:\n{exc}", parent=self)
            return

        messagebox.showinfo("Exportado",
            f"Arquivo gerado com sucesso:\n{caminho}", parent=self)
        try:
            os.startfile(caminho)
        except Exception:
            pass

    def _reabrir(self):
        iid, folha = self._selecao_atual()
        if not folha:
            messagebox.showwarning("Aviso", "Selecione uma folha.", parent=self)
            return

        if folha["status"] != "finalizada":
            messagebox.showinfo("Aviso",
                "Somente folhas finalizadas podem ser reabertas.", parent=self)
            return

        confirmado = messagebox.askyesno(
            "Reabrir Folha",
            f"Deseja reabrir a folha de {nome_mes(folha['mes'])}/{folha['ano']}?\n\n"
            "A folha voltará ao status 'Rascunho' e poderá ser editada novamente.\n"
            "Os valores calculados serão mantidos conforme o último salvamento.",
            parent=self
        )
        if not confirmado:
            return

        try:
            self.db.reabrir_folha(folha["id"])
        except Exception as exc:
            messagebox.showerror("Erro", f"Falha ao reabrir:\n{exc}", parent=self)
            return

        self._carregar()
        messagebox.showinfo("Sucesso",
            f"Folha de {nome_mes(folha['mes'])}/{folha['ano']} reaberta.", parent=self)

    def _excluir(self):
        iid, folha = self._selecao_atual()
        if not folha:
            messagebox.showwarning("Aviso", "Selecione uma folha.", parent=self)
            return

        msg = (f"Deseja excluir a folha de {nome_mes(folha['mes'])}/{folha['ano']}?\n\n"
               "Todos os itens serão removidos permanentemente.")

        if folha["status"] == "finalizada":
            msg = "ATENÇÃO: Esta folha está FINALIZADA.\n\n" + msg
            confirmado = messagebox.askyesno("Confirmar exclusão", msg, parent=self)
            if not confirmado:
                return
            confirmado2 = messagebox.askyesno(
                "Confirmar novamente",
                "Tem certeza? Esta ação não pode ser desfeita.",
                parent=self
            )
            if not confirmado2:
                return
        else:
            confirmado = messagebox.askyesno("Confirmar exclusão", msg, parent=self)
            if not confirmado:
                return

        try:
            self.db.excluir_folha(folha["id"])
        except Exception as exc:
            messagebox.showerror("Erro", f"Falha ao excluir:\n{exc}", parent=self)
            return

        self._carregar()
        messagebox.showinfo("Sucesso", "Folha excluída com sucesso.", parent=self)
