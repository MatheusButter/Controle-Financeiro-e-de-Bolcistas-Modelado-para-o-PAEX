import tkinter as tk
from tkinter import ttk, messagebox
from datetime import date

# ── Paleta de cores ──────────────────────────────────────────────────────────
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


# ╔══════════════════════════════════════════════════════════════════════════╗
# ║                       TipoBolsaDialog                                   ║
# ╚══════════════════════════════════════════════════════════════════════════╝

class TipoBolsaDialog(tk.Toplevel):
    """Diálogo para criar / editar um tipo de bolsa."""

    def __init__(self, parent, db, tipo_id=None, callback=None):
        super().__init__(parent)
        self.db       = db
        self.tipo_id  = tipo_id
        self.callback = callback

        titulo_str = "Editar Tipo de Bolsa" if tipo_id else "Novo Tipo de Bolsa"
        self.title(titulo_str)
        self.geometry("500x320")
        self.resizable(False, False)
        self.configure(bg=BRANCO)
        self.grab_set()

        # ── Centraliza em relação ao pai ──────────────────────────────────
        self.update_idletasks()
        px = parent.winfo_rootx() + (parent.winfo_width()  - 500) // 2
        py = parent.winfo_rooty() + (parent.winfo_height() - 320) // 2
        self.geometry(f"500x320+{px}+{py}")

        self._build_ui()
        if tipo_id:
            self._preencher(tipo_id)

    # ── Construção da UI ──────────────────────────────────────────────────

    def _build_ui(self):
        # Cabeçalho
        tk.Label(
            self, text="Tipo de Bolsa",
            bg=VERDE_ESCURO, fg=BRANCO,
            font=("Helvetica", 14, "bold"),
            pady=10
        ).pack(fill="x")

        # Corpo
        corpo = tk.Frame(self, bg=BRANCO, padx=24, pady=16)
        corpo.pack(fill="both", expand=True)

        entry_cfg = dict(
            relief="solid", bd=1,
            highlightthickness=1,
            highlightcolor=VERDE_MEDIO,
            font=("Helvetica", 10),
            bg=BRANCO
        )

        # Código
        tk.Label(corpo, text="Código:", bg=BRANCO, fg=TEXTO,
                 font=("Helvetica", 10)).grid(row=0, column=0, sticky="w", pady=6)
        self.ent_codigo = tk.Entry(corpo, width=14, **entry_cfg)
        self.ent_codigo.grid(row=0, column=1, sticky="w", padx=(8, 0), pady=6)

        # Descrição
        tk.Label(corpo, text="Descrição:", bg=BRANCO, fg=TEXTO,
                 font=("Helvetica", 10)).grid(row=1, column=0, sticky="w", pady=6)
        self.ent_descricao = tk.Entry(corpo, width=38, **entry_cfg)
        self.ent_descricao.grid(row=1, column=1, sticky="w", padx=(8, 0), pady=6)

        # Valor
        tk.Label(corpo, text="Valor R$:", bg=BRANCO, fg=TEXTO,
                 font=("Helvetica", 10)).grid(row=2, column=0, sticky="w", pady=6)
        self.ent_valor = tk.Entry(corpo, width=14, **entry_cfg)
        self.ent_valor.grid(row=2, column=1, sticky="w", padx=(8, 0), pady=6)
        self.ent_valor.insert(0, "0.00")

        # Ativo
        self.var_ativo = tk.BooleanVar(value=True)
        tk.Checkbutton(
            corpo, text="Ativo", variable=self.var_ativo,
            bg=BRANCO, fg=TEXTO,
            font=("Helvetica", 10),
            activebackground=BRANCO,
            selectcolor=VERDE_CLARO
        ).grid(row=3, column=1, sticky="w", padx=(8, 0), pady=6)

        # ── Rodapé com botões ──────────────────────────────────────────────
        rodape = tk.Frame(self, bg=BRANCO, pady=12)
        rodape.pack(fill="x")

        btn_cfg_primario = dict(
            bg=VERDE_MEDIO, fg=BRANCO,
            font=("Helvetica", 10, "bold"),
            bd=0, padx=14, pady=7, cursor="hand2",
            relief="flat"
        )
        btn_cfg_neutro = dict(
            bg="#e0e0e0", fg=TEXTO,
            font=("Helvetica", 10, "bold"),
            bd=0, padx=14, pady=7, cursor="hand2",
            relief="flat"
        )

        tk.Button(rodape, text="Salvar", command=self._salvar, **btn_cfg_primario).pack(
            side="left", padx=(160, 8))
        tk.Button(rodape, text="Cancelar", command=self.destroy, **btn_cfg_neutro).pack(
            side="left")

    # ── Preenchimento (edição) ────────────────────────────────────────────

    def _preencher(self, tipo_id):
        tipo = self.db.buscar_tipo_bolsa(tipo_id)
        if not tipo:
            messagebox.showerror("Erro", "Tipo de bolsa não encontrado.", parent=self)
            self.destroy()
            return
        self.ent_codigo.delete(0, tk.END)
        self.ent_codigo.insert(0, tipo["codigo"])
        self.ent_descricao.delete(0, tk.END)
        self.ent_descricao.insert(0, tipo["descricao"])
        self.ent_valor.delete(0, tk.END)
        self.ent_valor.insert(0, f"{tipo['valor']:.2f}")
        self.var_ativo.set(bool(tipo["ativo"]))

    # ── Salvar ────────────────────────────────────────────────────────────

    def _salvar(self):
        codigo    = self.ent_codigo.get().strip().upper()
        descricao = self.ent_descricao.get().strip()
        valor_str = self.ent_valor.get().strip().replace(",", ".")

        if not codigo:
            messagebox.showwarning("Atenção", "O campo Código é obrigatório.", parent=self)
            self.ent_codigo.focus()
            return
        if not descricao:
            messagebox.showwarning("Atenção", "O campo Descrição é obrigatório.", parent=self)
            self.ent_descricao.focus()
            return
        try:
            valor = float(valor_str)
        except ValueError:
            messagebox.showwarning("Atenção", "Valor inválido. Use ponto ou vírgula como separador decimal.",
                                   parent=self)
            self.ent_valor.focus()
            return

        ativo = 1 if self.var_ativo.get() else 0
        dados = (codigo, descricao, valor, ativo)

        try:
            self.db.salvar_tipo_bolsa(dados, self.tipo_id)
        except Exception as exc:
            messagebox.showerror("Erro ao salvar",
                                 f"Não foi possível salvar o tipo de bolsa:\n{exc}",
                                 parent=self)
            return

        if self.callback:
            self.callback()
        self.destroy()


# ╔══════════════════════════════════════════════════════════════════════════╗
# ║                       ConfiguracoesTela                                  ║
# ╚══════════════════════════════════════════════════════════════════════════╝

class ConfiguracoesTela(tk.Frame):
    """Tela de configurações com abas: Tipos de Bolsa e Orçamento Anual."""

    def __init__(self, parent, db):
        super().__init__(parent, bg=BG)
        self.db = db
        self._build_ui()
        self._carregar_tipos()
        self._carregar_orcamentos()

    # ── Construção da UI principal ────────────────────────────────────────

    def _build_ui(self):
        # Header
        header = tk.Frame(self, bg=VERDE_ESCURO, height=55)
        header.pack(fill="x")
        header.pack_propagate(False)
        tk.Label(
            header, text="Configurações",
            bg=VERDE_ESCURO, fg=BRANCO,
            font=("Helvetica", 14, "bold"),
            padx=20
        ).pack(side="left", pady=10)

        # Notebook
        style = ttk.Style()
        style.configure("TNotebook", background=BG, borderwidth=0)
        style.configure("TNotebook.Tab", font=("Helvetica", 10, "bold"),
                        padding=[14, 6], background="#eef5ef", foreground=TEXTO)
        style.map("TNotebook.Tab",
                  background=[("selected", VERDE_CLARO), ("active", "#d7edd9")],
                  foreground=[("selected", TEXTO), ("active", TEXTO)])

        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill="both", expand=True, padx=20, pady=15)

        # Aba 1
        self.aba_tipos = tk.Frame(self.notebook, bg=BG)
        self.notebook.add(self.aba_tipos, text="  Tipos de Bolsa  ")
        self._build_aba_tipos()

        # Aba 2
        self.aba_orcamento = tk.Frame(self.notebook, bg=BG)
        self.notebook.add(self.aba_orcamento, text="  Orçamento Anual  ")
        self._build_aba_orcamento()

    # ── Aba 1: Tipos de Bolsa ─────────────────────────────────────────────

    def _build_aba_tipos(self):
        # Estilo da Treeview
        style = ttk.Style()
        style.configure("Tipos.Treeview",
                        background=BRANCO,
                        fieldbackground=BRANCO,
                        foreground=TEXTO,
                        rowheight=26,
                        font=("Helvetica", 10))
        style.configure("Tipos.Treeview.Heading",
                        background=VERDE_CLARO,
                        foreground=TEXTO,
                        font=("Helvetica", 10, "bold"),
                        relief="flat")
        style.map("Tipos.Treeview.Heading",
                  background=[("active", "#d7edd9")],
                  foreground=[("active", TEXTO)])
        style.map("Tipos.Treeview",
                  background=[("selected", VERDE_MEDIO)],
                  foreground=[("selected", BRANCO)])

        # Frame da tabela
        frame_tabela = tk.Frame(self.aba_tipos, bg=BG)
        frame_tabela.pack(fill="both", expand=True, padx=10, pady=(14, 0))

        colunas = ("codigo", "descricao", "valor", "status")
        self.tree_tipos = ttk.Treeview(
            frame_tabela,
            columns=colunas,
            show="headings",
            height=15,
            style="Tipos.Treeview"
        )

        # Cabeçalhos e larguras
        self.tree_tipos.heading("codigo",    text="Código")
        self.tree_tipos.heading("descricao", text="Descrição")
        self.tree_tipos.heading("valor",     text="Valor (R$)")
        self.tree_tipos.heading("status",    text="Status")

        self.tree_tipos.column("codigo",    width=80,  anchor="w")
        self.tree_tipos.column("descricao", width=300, anchor="w")
        self.tree_tipos.column("valor",     width=100, anchor="center")
        self.tree_tipos.column("status",    width=80,  anchor="center")

        # Tags
        self.tree_tipos.tag_configure("par",    background="#f0f7f1")
        self.tree_tipos.tag_configure("impar",  background=BRANCO)
        self.tree_tipos.tag_configure("inativo", foreground="#9e9e9e")
        self.tree_tipos.tag_configure("inativo_par",   background="#f0f7f1", foreground="#9e9e9e")
        self.tree_tipos.tag_configure("inativo_impar", background=BRANCO,   foreground="#9e9e9e")

        # Scrollbar
        sb = ttk.Scrollbar(frame_tabela, orient="vertical",
                           command=self.tree_tipos.yview)
        self.tree_tipos.configure(yscrollcommand=sb.set)
        self.tree_tipos.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")

        # Botões
        frame_btns = tk.Frame(self.aba_tipos, bg=BG, pady=12)
        frame_btns.pack(fill="x", padx=10)

        btn_cfg_primario = dict(
            bg=VERDE_MEDIO, fg=BRANCO,
            font=("Helvetica", 10, "bold"),
            bd=0, padx=14, pady=7, cursor="hand2", relief="flat"
        )
        btn_cfg_neutro = dict(
            bg="#e0e0e0", fg=TEXTO,
            font=("Helvetica", 10, "bold"),
            bd=0, padx=14, pady=7, cursor="hand2", relief="flat"
        )

        tk.Button(frame_btns, text="Novo Tipo",
                  command=self._novo_tipo, **btn_cfg_primario).pack(side="left", padx=(0, 8))
        tk.Button(frame_btns, text="Editar",
                  command=self._editar_tipo, **btn_cfg_neutro).pack(side="left", padx=(0, 8))
        tk.Button(frame_btns, text="Ativar / Desativar",
                  command=self._toggle_tipo, **btn_cfg_neutro).pack(side="left")

    def _carregar_tipos(self):
        for item in self.tree_tipos.get_children():
            self.tree_tipos.delete(item)

        tipos = self.db.listar_tipos_bolsa()
        for i, t in enumerate(tipos):
            ativo  = bool(t["ativo"])
            status = "Ativo" if ativo else "Inativo"
            valor  = f"R$ {t['valor']:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")

            if ativo:
                tag = "par" if i % 2 == 0 else "impar"
            else:
                tag = "inativo_par" if i % 2 == 0 else "inativo_impar"

            self.tree_tipos.insert(
                "", "end",
                iid=str(t["id"]),
                values=(t["codigo"], t["descricao"], valor, status),
                tags=(tag,)
            )

    def _novo_tipo(self):
        TipoBolsaDialog(self, self.db, callback=self._carregar_tipos)

    def _editar_tipo(self):
        sel = self.tree_tipos.selection()
        if not sel:
            messagebox.showwarning("Atenção", "Selecione um tipo de bolsa para editar.")
            return
        tipo_id = int(sel[0])
        TipoBolsaDialog(self, self.db, tipo_id=tipo_id, callback=self._carregar_tipos)

    def _toggle_tipo(self):
        sel = self.tree_tipos.selection()
        if not sel:
            messagebox.showwarning("Atenção", "Selecione um tipo de bolsa.")
            return
        tipo_id = int(sel[0])
        tipo = self.db.buscar_tipo_bolsa(tipo_id)
        acao = "desativar" if tipo and tipo["ativo"] else "ativar"
        if not messagebox.askyesno("Confirmar",
                                   f"Deseja {acao} este tipo de bolsa?"):
            return
        self.db.toggle_tipo_bolsa(tipo_id)
        self._carregar_tipos()

    # ── Aba 2: Orçamento Anual ────────────────────────────────────────────

    def _build_aba_orcamento(self):
        conteudo = tk.Frame(self.aba_orcamento, bg=BG, padx=20, pady=15)
        conteudo.pack(fill="both", expand=True)

        # ── LabelFrame: Definir Orçamento ─────────────────────────────────
        lf_definir = tk.LabelFrame(
            conteudo, text="Definir Orçamento",
            bg=BG, fg=VERDE_ESCURO,
            font=("Helvetica", 11, "bold"),
            pady=12, padx=16
        )
        lf_definir.pack(fill="x", pady=(0, 18))

        entry_cfg = dict(
            relief="solid", bd=1,
            highlightthickness=1,
            highlightcolor=VERDE_MEDIO,
            font=("Helvetica", 10),
            bg=BRANCO
        )

        linha = tk.Frame(lf_definir, bg=BG)
        linha.pack(anchor="w")

        tk.Label(linha, text="Nome:", bg=BG, fg=TEXTO,
                 font=("Helvetica", 10)).pack(side="left")
        self.ent_nome_orc = tk.Entry(linha, width=20, **entry_cfg)
        self.ent_nome_orc.pack(side="left", padx=(6, 18))
        self.ent_nome_orc.insert(0, f"Orçamento {date.today().year}")

        tk.Label(linha, text="Valor (R$):", bg=BG, fg=TEXTO,
                 font=("Helvetica", 10)).pack(side="left")
        self.ent_valor_orc = tk.Entry(linha, width=16, **entry_cfg)
        self.ent_valor_orc.pack(side="left", padx=(6, 18))

        linha2 = tk.Frame(lf_definir, bg=BG)
        linha2.pack(anchor="w", pady=(10, 0))

        tk.Label(linha2, text="Início:", bg=BG, fg=TEXTO,
                 font=("Helvetica", 10)).pack(side="left")
        self.cmb_mes_inicio = ttk.Combobox(linha2, values=MESES, width=12,
                                           state="readonly", font=("Helvetica", 10))
        self.cmb_mes_inicio.current(0)
        self.cmb_mes_inicio.pack(side="left", padx=(6, 6))
        self.ent_ano_inicio = tk.Entry(linha2, width=8, **entry_cfg)
        self.ent_ano_inicio.pack(side="left", padx=(0, 18))
        self.ent_ano_inicio.insert(0, str(date.today().year))

        tk.Label(linha2, text="Fim:", bg=BG, fg=TEXTO,
                 font=("Helvetica", 10)).pack(side="left")
        self.cmb_mes_fim = ttk.Combobox(linha2, values=MESES, width=12,
                                        state="readonly", font=("Helvetica", 10))
        self.cmb_mes_fim.current(11)
        self.cmb_mes_fim.pack(side="left", padx=(6, 6))
        self.ent_ano_fim = tk.Entry(linha2, width=8, **entry_cfg)
        self.ent_ano_fim.pack(side="left", padx=(0, 18))
        self.ent_ano_fim.insert(0, str(date.today().year))

        tk.Button(
            linha2, text="Salvar",
            command=self._salvar_orcamento,
            bg=VERDE_MEDIO, fg=BRANCO,
            font=("Helvetica", 10, "bold"),
            bd=0, padx=14, pady=5, cursor="hand2", relief="flat"
        ).pack(side="left")

        # ── LabelFrame: Histórico de Orçamentos ───────────────────────────
        lf_hist = tk.LabelFrame(
            conteudo, text="Histórico de Orçamentos",
            bg=BG, fg=VERDE_ESCURO,
            font=("Helvetica", 11, "bold"),
            pady=12, padx=16
        )
        lf_hist.pack(fill="both", expand=True)

        # Estilo
        style = ttk.Style()
        style.configure("Orc.Treeview",
                        background=BRANCO,
                        fieldbackground=BRANCO,
                        foreground=TEXTO,
                        rowheight=26,
                        font=("Helvetica", 10))
        style.configure("Orc.Treeview.Heading",
                        background=VERDE_CLARO,
                        foreground=TEXTO,
                        font=("Helvetica", 10, "bold"),
                        relief="flat")
        style.map("Orc.Treeview.Heading",
                  background=[("active", "#d7edd9")],
                  foreground=[("active", TEXTO)])
        style.map("Orc.Treeview",
                  background=[("selected", VERDE_MEDIO)],
                  foreground=[("selected", BRANCO)])

        frame_hist = tk.Frame(lf_hist, bg=BG)
        frame_hist.pack(fill="both", expand=True)

        self.tree_orc = ttk.Treeview(
            frame_hist,
            columns=("nome", "vigencia", "valor"),
            show="headings",
            height=8,
            style="Orc.Treeview"
        )
        self.tree_orc.heading("nome",   text="Orçamento")
        self.tree_orc.heading("vigencia", text="Vigência")
        self.tree_orc.heading("valor", text="Valor (R$)")
        self.tree_orc.column("nome",   width=180, anchor="w")
        self.tree_orc.column("vigencia", width=220, anchor="center")
        self.tree_orc.column("valor", width=150, anchor="center")

        self.tree_orc.tag_configure("par",   background="#f0f7f1")
        self.tree_orc.tag_configure("impar", background=BRANCO)

        sb_orc = ttk.Scrollbar(frame_hist, orient="vertical",
                                command=self.tree_orc.yview)
        self.tree_orc.configure(yscrollcommand=sb_orc.set)
        self.tree_orc.pack(side="left", fill="both", expand=True)
        sb_orc.pack(side="right", fill="y")

    def _salvar_orcamento(self):
        nome = self.ent_nome_orc.get().strip()
        valor_str = self.ent_valor_orc.get().strip().replace(",", ".")
        ano_inicio_str = self.ent_ano_inicio.get().strip()
        ano_fim_str = self.ent_ano_fim.get().strip()

        if not nome:
            messagebox.showwarning("Atenção", "Informe o nome do orçamento.")
            return
        try:
            valor = float(valor_str)
            if valor < 0:
                raise ValueError
        except ValueError:
            messagebox.showwarning("Atenção", "Informe um valor válido maior ou igual a zero.")
            return

        if not ano_inicio_str.isdigit() or len(ano_inicio_str) != 4:
            messagebox.showwarning("Atenção", "Informe um ano inicial válido (4 dígitos).")
            return
        if not ano_fim_str.isdigit() or len(ano_fim_str) != 4:
            messagebox.showwarning("Atenção", "Informe um ano final válido (4 dígitos).")
            return

        mes_inicio = self.cmb_mes_inicio.current() + 1
        mes_fim = self.cmb_mes_fim.current() + 1
        ano_inicio = int(ano_inicio_str)
        ano_fim = int(ano_fim_str)
        if (ano_fim, mes_fim) < (ano_inicio, mes_inicio):
            messagebox.showwarning("Atenção", "A vigência final não pode ser anterior ao início.")
            return

        self.db.salvar_orcamento(nome, valor, mes_inicio, ano_inicio, mes_fim, ano_fim)
        messagebox.showinfo("Sucesso", f"Orçamento '{nome}' salvo com sucesso!")
        self.ent_valor_orc.delete(0, tk.END)
        self._carregar_orcamentos()

    def _carregar_orcamentos(self):
        for item in self.tree_orc.get_children():
            self.tree_orc.delete(item)

        orcamentos = self.db.listar_orcamentos()
        for i, orc in enumerate(orcamentos):
            valor_fmt = f"R$ {orc['valor']:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
            vigencia = (
                f"{MESES[orc['mes_inicio'] - 1]}/{orc['ano_inicio']} a "
                f"{MESES[orc['mes_fim'] - 1]}/{orc['ano_fim']}"
            )
            tag = "par" if i % 2 == 0 else "impar"
            self.tree_orc.insert("", "end", values=(orc["nome"], vigencia, valor_fmt), tags=(tag,))
