import tkinter as tk
from tkinter import ttk, messagebox
import sys, os, calendar
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from utils import (formatar_moeda, calcular_dias_trabalhados, calcular_valor,
                   nome_mes, validar_data, mes_atual, ano_atual, formatar_data)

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


class FolhaTela(tk.Frame):
    def __init__(self, parent, db):
        super().__init__(parent, bg=BG)
        self.db = db
        self.folha_id = None
        self.status = None
        self.itens = []
        self.mes = None
        self.ano = None
        self._build_ui()

    # ─────────────────────────────────────────────────────────────────────────
    # Construção da Interface
    # ─────────────────────────────────────────────────────────────────────────

    def _build_ui(self):
        self._build_header()
        self._build_controles()
        self._build_treeview()
        self._build_total_bar()
        self._build_botoes()

    def _build_header(self):
        header = tk.Frame(self, bg=VERDE_ESCURO, height=55)
        header.pack(fill="x")
        header.pack_propagate(False)

        tk.Label(header, text="Folha de Pagamento", bg=VERDE_ESCURO, fg=BRANCO,
                 font=("Helvetica", 15, "bold")).pack(side="left", padx=20, pady=15)

        btn_frame = tk.Frame(header, bg=VERDE_ESCURO)
        btn_frame.pack(side="right", padx=15, pady=10)

        tk.Button(btn_frame, text="Salvar Rascunho", bg=VERDE_MEDIO, fg=BRANCO,
                  font=("Helvetica", 9, "bold"), bd=0, padx=10, pady=5,
                  cursor="hand2", command=self._salvar_rascunho).pack(side="left", padx=4)

        tk.Button(btn_frame, text="Finalizar", bg="#145222", fg=BRANCO,
                  font=("Helvetica", 9, "bold"), bd=0, padx=10, pady=5,
                  cursor="hand2", command=self._finalizar).pack(side="left", padx=4)

        tk.Button(btn_frame, text="Exportar Excel", bg=AMARELO, fg=TEXTO,
                  font=("Helvetica", 9, "bold"), bd=0, padx=10, pady=5,
                  cursor="hand2", command=self._exportar).pack(side="left", padx=4)

    def _build_controles(self):
        ctrl = tk.Frame(self, bg=BG, pady=10)
        ctrl.pack(fill="x", padx=15)

        tk.Label(ctrl, text="Mês:", bg=BG, fg=TEXTO,
                 font=("Helvetica", 10)).pack(side="left")

        self.combo_mes = ttk.Combobox(ctrl, state="readonly", width=12,
                                      font=("Helvetica", 10), values=MESES)
        self.combo_mes.current(mes_atual() - 1)
        self.combo_mes.pack(side="left", padx=(5, 15))

        tk.Label(ctrl, text="Ano:", bg=BG, fg=TEXTO,
                 font=("Helvetica", 10)).pack(side="left")

        anos = [str(a) for a in range(ano_atual() - 2, ano_atual() + 2)]
        self.combo_ano = ttk.Combobox(ctrl, state="readonly", width=7,
                                      font=("Helvetica", 10), values=anos)
        self.combo_ano.set(str(ano_atual()))
        self.combo_ano.pack(side="left", padx=(5, 15))

        tk.Button(ctrl, text="Gerar / Carregar Folha", bg=VERDE_ESCURO, fg=BRANCO,
                  font=("Helvetica", 10, "bold"), bd=0, padx=14, pady=5,
                  cursor="hand2", command=self._gerar_folha).pack(side="left", padx=(0, 20))

        self.lbl_status = tk.Label(ctrl, text="", bg=BG,
                                   font=("Helvetica", 10, "bold"))
        self.lbl_status.pack(side="left")

    def _build_treeview(self):
        container = tk.Frame(self, bg=BG)
        container.pack(fill="both", expand=True, padx=15, pady=(0, 5))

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

        # Cabeçalhos e larguras
        specs = [
            ("campus",     "Campus",       110, "center"),
            ("pt",         "Identificação PT", 150, "center"),
            ("nome",       "Bolsista",     200, "w"),
            ("tipo",       "Tipo",          70, "center"),
            ("dias_trab",  "Dias Trab.",    75, "center"),
            ("dias_mes",   "Dias Mês",      75, "center"),
            ("valor_calc", "Calculado",    100, "center"),
            ("valor_pago", "A Pagar",      100, "center"),
        ]
        for col_id, heading, width, anchor in specs:
            self.tree.heading(col_id, text=heading)
            self.tree.column(col_id, width=width, anchor=anchor, minwidth=50)

        self.tree.tag_configure("par", background="#f0f7f1")
        self.tree.tag_configure("impar", background=BRANCO)

        # Scrollbars
        vsb = ttk.Scrollbar(container, orient="vertical", command=self.tree.yview)
        hsb = ttk.Scrollbar(container, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)

        vsb.pack(side="right", fill="y")
        hsb.pack(side="bottom", fill="x")
        self.tree.pack(fill="both", expand=True)

        self.tree.bind("<Double-1>", self._on_double_click)

        # Dica de uso
        tk.Label(self, text="Dica: clique duplo em 'Dias Trab.' ou 'A Pagar' para editar.",
                 bg=BG, fg="#666", font=("Helvetica", 8, "italic")).pack(anchor="w", padx=15)

    def _build_total_bar(self):
        self.total_frame = tk.Frame(self, bg=VERDE_ESCURO, height=38)
        self.total_frame.pack(fill="x", padx=15, pady=(2, 4))
        self.total_frame.pack_propagate(False)

        self.lbl_total = tk.Label(self.total_frame, text="Total: R$ 0,00",
                                   bg=VERDE_ESCURO, fg=BRANCO,
                                   font=("Helvetica", 13, "bold"))
        self.lbl_total.pack(side="left", padx=18, pady=6)

        self.lbl_qtd = tk.Label(self.total_frame, text="Nº bolsistas: 0",
                                  bg=VERDE_ESCURO, fg=BRANCO,
                                  font=("Helvetica", 10))
        self.lbl_qtd.pack(side="right", padx=18, pady=6)

    def _build_botoes(self):
        btn_bar = tk.Frame(self, bg=BG, pady=8)
        btn_bar.pack(fill="x", padx=15)

        tk.Button(btn_bar, text="Salvar Rascunho", bg=VERDE_MEDIO, fg=BRANCO,
                  font=("Helvetica", 10, "bold"), bd=0, padx=14, pady=7,
                  cursor="hand2", command=self._salvar_rascunho).pack(side="left", padx=(0, 8))

        tk.Button(btn_bar, text="Finalizar Folha", bg=VERDE_ESCURO, fg=BRANCO,
                  font=("Helvetica", 10, "bold"), bd=0, padx=14, pady=7,
                  cursor="hand2", command=self._finalizar).pack(side="left", padx=(0, 8))

        tk.Button(btn_bar, text="Exportar Excel", bg=AMARELO, fg=TEXTO,
                  font=("Helvetica", 10, "bold"), bd=0, padx=14, pady=7,
                  cursor="hand2", command=self._exportar).pack(side="left", padx=(0, 8))

        tk.Button(btn_bar, text="Excluir Folha", bg=VERMELHO, fg=BRANCO,
                  font=("Helvetica", 10, "bold"), bd=0, padx=14, pady=7,
                  cursor="hand2", command=self._excluir).pack(side="left")

    # ─────────────────────────────────────────────────────────────────────────
    # Lógica principal
    # ─────────────────────────────────────────────────────────────────────────

    def _gerar_folha(self):
        mes_nome = self.combo_mes.get()
        if not mes_nome:
            messagebox.showwarning("Aviso", "Selecione o mês.", parent=self)
            return
        try:
            ano = int(self.combo_ano.get())
        except ValueError:
            messagebox.showwarning("Aviso", "Ano inválido.", parent=self)
            return

        mes = MESES.index(mes_nome) + 1
        self.mes = mes
        self.ano = ano

        folha = self.db.buscar_ou_criar_folha(mes, ano)
        self.folha_id = folha["id"]
        self.status = folha["status"]

        # Tenta carregar itens existentes
        itens_existentes = self.db.listar_itens_folha(self.folha_id)

        if itens_existentes:
            # Folha já tem dados — carrega respeitando edições salvas
            self.itens = []
            for row in itens_existentes:
                self.itens.append({
                    "bolsista_id":    row["bolsista_id"],
                    "campus":         row["campus"] or "",
                    "pt":             row["identificacao_pt"] or "",
                    "nome":           row["nome"] or "",
                    "tipo_codigo":    row["tipo_codigo"] or "",
                    "tipo_valor":     row["tipo_valor"] if row["tipo_valor"] else 0.0,
                    "dias_trabalhados": row["dias_trabalhados"],
                    "dias_mes":       row["dias_mes"],
                    "valor_calculado": row["valor_calculado"],
                    "valor_pago":     row["valor_pago"],
                    "observacao":     row["observacao"] or "",
                    "cpf":            row["cpf"] or "",
                    "banco":          row["banco"] or "",
                    "agencia":        row["agencia"] or "",
                    "conta":          row["conta"] or "",
                    "operacao":       row["operacao"] or "",
                    "identificacao_pt": row["identificacao_pt"] or "",
                    "nome_projeto":   row["nome_projeto"] or "",
                })
        else:
            # Folha nova — calcula automático a partir dos bolsistas ativos
            bolsistas = self.db.bolsistas_ativos_no_mes(mes, ano)
            dias_mes = calendar.monthrange(ano, mes)[1]
            self.itens = []
            for b in bolsistas:
                dias_trab, dias_mes_calc = calcular_dias_trabalhados(
                    b["data_inicio"],
                    b["data_desligamento"] if b["data_desligamento"] else "",
                    mes, ano
                )
                tipo_valor = b["tipo_valor"] if b["tipo_valor"] else 0.0
                valor_calc = calcular_valor(tipo_valor, dias_trab, dias_mes_calc)
                observacao = ""
                if 0 < dias_trab < dias_mes_calc:
                    if b["data_inicio"] and b["data_inicio"] > f"{ano:04d}-{mes:02d}-01":
                        observacao = f"Proporcional por entrada em {formatar_data(b['data_inicio'])}"
                    elif b["data_desligamento"]:
                        observacao = f"Proporcional por desligamento em {formatar_data(b['data_desligamento'])}"
                    else:
                        observacao = "Pagamento proporcional"
                self.itens.append({
                    "bolsista_id":    b["id"],
                    "campus":         b["campus"] or "",
                    "pt":             b["identificacao_pt"] or "",
                    "nome":           b["nome"] or "",
                    "tipo_codigo":    b["tipo_codigo"] or "",
                    "tipo_valor":     tipo_valor,
                    "dias_trabalhados": dias_trab,
                    "dias_mes":       dias_mes_calc,
                    "valor_calculado": valor_calc,
                    "valor_pago":     valor_calc,
                    "observacao":     observacao,
                    "cpf":            b["cpf"] or "",
                    "banco":          b["banco"] or "",
                    "agencia":        b["agencia"] or "",
                    "conta":          b["conta"] or "",
                    "operacao":       b["operacao"] or "",
                    "identificacao_pt": b["identificacao_pt"] or "",
                    "nome_projeto":   b["nome_projeto"] or "",
                })

        self._renderizar_tabela()
        self._atualizar_status_label()

    def _renderizar_tabela(self):
        for row in self.tree.get_children():
            self.tree.delete(row)

        total = 0.0
        for i, item in enumerate(self.itens):
            tag = "par" if i % 2 == 0 else "impar"
            self.tree.insert("", "end", iid=str(i), tags=(tag,), values=(
                item["campus"],
                item["pt"],
                item["nome"],
                item["tipo_codigo"],
                item["dias_trabalhados"],
                item["dias_mes"],
                f"{item['valor_calculado']:.2f}",
                f"{item['valor_pago']:.2f}",
            ))
            total += item["valor_pago"]

        self.lbl_total.config(text=f"Total: {formatar_moeda(total)}")
        self.lbl_qtd.config(text=f"Nº bolsistas: {len(self.itens)}")

    def _atualizar_status_label(self):
        if self.status == "finalizada":
            self.lbl_status.config(text="Finalizada", fg=VERDE_MEDIO)
        elif self.status == "rascunho":
            self.lbl_status.config(text="Rascunho", fg=AMARELO)
        else:
            self.lbl_status.config(text="Nova", fg="#888888")

    # ─────────────────────────────────────────────────────────────────────────
    # Edição inline via duplo clique
    # ─────────────────────────────────────────────────────────────────────────

    def _on_double_click(self, event):
        region = self.tree.identify("region", event.x, event.y)
        if region != "cell":
            return

        col = self.tree.identify_column(event.x)
        col_idx = int(col.replace("#", "")) - 1
        col_name = self.tree["columns"][col_idx]

        if col_name not in ("dias_trab", "valor_pago"):
            return

        item_id = self.tree.identify_row(event.y)
        if not item_id:
            return

        if self.status == "finalizada":
            messagebox.showwarning("Aviso",
                "Folha finalizada. Reabra-a no Histórico para editar.", parent=self)
            return

        try:
            idx = int(item_id)
        except ValueError:
            return

        bbox = self.tree.bbox(item_id, col)
        if not bbox:
            return
        x, y, w, h = bbox

        entry = tk.Entry(self.tree, font=("Helvetica", 10), bd=1, relief="solid")

        if col_name == "dias_trab":
            val_atual = str(self.itens[idx]["dias_trabalhados"])
        else:
            val_atual = str(self.itens[idx]["valor_pago"])

        entry.insert(0, val_atual)
        entry.select_range(0, "end")
        entry.place(x=x, y=y, width=w, height=h)
        entry.focus_set()

        def _confirmar(e=None):
            try:
                novo_val = float(entry.get().replace(",", "."))
                if col_name == "dias_trab":
                    dias = max(0, int(round(novo_val)))
                    self.itens[idx]["dias_trabalhados"] = dias
                    novo_calc = calcular_valor(
                        self.itens[idx].get("tipo_valor", 0.0),
                        dias,
                        self.itens[idx]["dias_mes"]
                    )
                    self.itens[idx]["valor_calculado"] = novo_calc
                    self.itens[idx]["valor_pago"] = novo_calc
                else:
                    self.itens[idx]["valor_pago"] = round(novo_val, 2)
            except Exception:
                pass
            entry.destroy()
            self._renderizar_tabela()

        entry.bind("<Return>", _confirmar)
        entry.bind("<FocusOut>", _confirmar)
        entry.bind("<Escape>", lambda e: entry.destroy())

    # ─────────────────────────────────────────────────────────────────────────
    # Ações
    # ─────────────────────────────────────────────────────────────────────────

    def _salvar_rascunho(self, silencioso=False):
        if not self.folha_id:
            if not silencioso:
                messagebox.showwarning("Aviso", "Gere a folha primeiro.", parent=self)
            return False

        if self.status == "finalizada":
            if not silencioso:
                messagebox.showwarning("Aviso",
                    "Folha já finalizada. Não é possível salvar como rascunho.", parent=self)
            return False

        if not self.itens:
            if not silencioso:
                messagebox.showwarning("Aviso", "Nenhum item para salvar.", parent=self)
            return False

        itens_tuplas = [
            (
                self.folha_id,
                item["bolsista_id"],
                item["dias_trabalhados"],
                item["dias_mes"],
                item["valor_calculado"],
                item["valor_pago"],
                item["observacao"],
            )
            for item in self.itens
        ]

        try:
            self.db.salvar_itens_folha(self.folha_id, itens_tuplas)
        except Exception as exc:
            messagebox.showerror("Erro", f"Falha ao salvar:\n{exc}", parent=self)
            return False

        if not silencioso:
            messagebox.showinfo("Sucesso", "Rascunho salvo com sucesso.", parent=self)
        return True

    def _finalizar(self):
        if not self.folha_id:
            messagebox.showwarning("Aviso", "Gere a folha primeiro.", parent=self)
            return

        if not self.itens:
            messagebox.showwarning("Aviso", "A folha não possui itens.", parent=self)
            return

        if self.status == "finalizada":
            messagebox.showinfo("Aviso", "Esta folha já está finalizada.", parent=self)
            return

        confirmado = messagebox.askyesno(
            "Confirmar",
            f"Deseja finalizar a folha de {nome_mes(self.mes)}/{self.ano}?\n\n"
            "Após finalizada, a folha não poderá ser editada diretamente.",
            parent=self
        )
        if not confirmado:
            return

        # Salva antes de finalizar
        salvo = self._salvar_rascunho(silencioso=True)
        if not salvo:
            return

        try:
            self.db.finalizar_folha(self.folha_id)
        except Exception as exc:
            messagebox.showerror("Erro", f"Falha ao finalizar:\n{exc}", parent=self)
            return

        self.status = "finalizada"
        self._atualizar_status_label()
        messagebox.showinfo("Sucesso",
            f"Folha de {nome_mes(self.mes)}/{self.ano} finalizada com sucesso.", parent=self)

    def _exportar(self):
        if not self.folha_id:
            messagebox.showwarning("Aviso", "Gere a folha primeiro.", parent=self)
            return

        if not self.itens:
            messagebox.showwarning("Aviso", "A folha não possui itens.", parent=self)
            return

        # Salva rascunho antes de exportar se ainda não finalizada
        if self.status != "finalizada":
            self._salvar_rascunho(silencioso=True)

        try:
            folha_row = self.db.buscar_folha_por_mes_ano(self.mes, self.ano)
            itens_db = self.db.listar_itens_folha(self.folha_id)

            from exportar import exportar_folha_excel
            caminho = exportar_folha_excel(folha_row, itens_db)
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

    def _excluir(self):
        if not self.folha_id:
            return

        msg = (f"Deseja excluir a folha de {nome_mes(self.mes)}/{self.ano}?\n\n"
               "Todos os itens serão removidos permanentemente.")

        if self.status == "finalizada":
            msg = ("ATENÇÃO: Esta folha está FINALIZADA.\n\n" + msg)
            confirmado = messagebox.askyesno("Confirmar exclusão", msg, parent=self)
            if not confirmado:
                return
            # Segunda confirmação para folha finalizada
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
            self.db.excluir_folha(self.folha_id)
        except Exception as exc:
            messagebox.showerror("Erro", f"Falha ao excluir:\n{exc}", parent=self)
            return

        # Reseta o estado
        self.folha_id = None
        self.status = None
        self.itens = []
        self.mes = None
        self.ano = None

        for row in self.tree.get_children():
            self.tree.delete(row)

        self.lbl_total.config(text="Total: R$ 0,00")
        self.lbl_qtd.config(text="Nº bolsistas: 0")
        self.lbl_status.config(text="")

        messagebox.showinfo("Sucesso", "Folha excluída com sucesso.", parent=self)
