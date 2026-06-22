import tkinter as tk
from tkinter import ttk, messagebox
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from utils import data_para_banco, formatar_data, formatar_moeda, hoje_formatado, validar_data

VERDE_ESCURO = "#1B6B2F"
VERDE_MEDIO  = "#2f9e41"
VERDE_CLARO  = "#e8f5e9"
BG           = "#f5f7f5"
TEXTO        = "#1a2e1a"
AMARELO      = "#f39c12"
VERMELHO     = "#c0392b"
BRANCO       = "#FFFFFF"
PLACEHOLDER_DATA = "DD/MM/AAAA"


def _fmt_data(iso_str):
    return formatar_data(iso_str)


class BolsistasTela(tk.Frame):
    def __init__(self, parent, db):
        super().__init__(parent, bg=BG)
        self.db = db
        # mapa label → id para o combobox de projetos
        self._projetos_map = {}
        self._build_ui()
        self._carregar_combo_projetos()
        self._carregar()

    def _build_ui(self):
        # ── Header ──────────────────────────────────────────────────────────
        header = tk.Frame(self, bg=VERDE_ESCURO, height=55)
        header.pack(fill="x")
        header.pack_propagate(False)

        tk.Label(header, text="Bolsistas", bg=VERDE_ESCURO, fg=BRANCO,
                 font=("Helvetica", 15, "bold")).pack(side="left", padx=20, pady=15)

        btn_frame = tk.Frame(header, bg=VERDE_ESCURO)
        btn_frame.pack(side="right", padx=15, pady=10)

        tk.Button(btn_frame, text="+ Novo Bolsista", bg=VERDE_MEDIO, fg=BRANCO,
                  font=("Helvetica", 10, "bold"), bd=0, padx=14, pady=7,
                  cursor="hand2", command=self._novo).pack()

        # ── Filtros ──────────────────────────────────────────────────────────
        filtro_frame = tk.Frame(self, bg=BG, pady=8)
        filtro_frame.pack(fill="x", padx=15)

        tk.Label(filtro_frame, text="Projeto:", bg=BG, fg=TEXTO,
                 font=("Helvetica", 10)).pack(side="left")

        self.combo_projeto = ttk.Combobox(filtro_frame, state="readonly", width=28,
                                          font=("Helvetica", 10))
        self.combo_projeto.pack(side="left", padx=(5, 15))

        tk.Label(filtro_frame, text="Status:", bg=BG, fg=TEXTO,
                 font=("Helvetica", 10)).pack(side="left")

        self.combo_status = ttk.Combobox(filtro_frame, state="readonly", width=14,
                                          font=("Helvetica", 10),
                                          values=["Todos", "Ativos", "Desligados"])
        self.combo_status.current(0)
        self.combo_status.pack(side="left", padx=(5, 15))

        tk.Label(filtro_frame, text="Nome:", bg=BG, fg=TEXTO,
                 font=("Helvetica", 10)).pack(side="left")

        self.ent_pesquisa_nome = tk.Entry(filtro_frame, width=24,
                                          font=("Helvetica", 10),
                                          relief="solid", bd=1)
        self.ent_pesquisa_nome.pack(side="left", padx=(5, 15))
        self.ent_pesquisa_nome.bind("<Return>", lambda e: self._carregar())

        tk.Button(filtro_frame, text="Filtrar", bg=VERDE_ESCURO, fg=BRANCO,
                  font=("Helvetica", 10, "bold"), bd=0, padx=12, pady=4,
                  cursor="hand2", command=self._carregar).pack(side="left")

        # ── Lista ─────────────────────────────────────────────────────────────
        lista_frame = tk.LabelFrame(self, text=" Lista de Bolsistas ", bg=BG, fg=TEXTO,
                                    font=("Helvetica", 10, "bold"), padx=10, pady=8)
        lista_frame.pack(fill="both", expand=True, padx=15, pady=(0, 5))

        cols = ("campus", "nome", "cpf", "projeto", "tipo", "valor",
                "data_inicio", "data_deslig", "status")
        self.tree = ttk.Treeview(lista_frame, columns=cols, show="headings",
                                 selectmode="browse")

        style = ttk.Style()
        style.configure("Treeview", rowheight=26, font=("Helvetica", 10),
                         fieldbackground=BRANCO)
        style.configure("Treeview.Heading", font=("Helvetica", 10, "bold"),
                         background=VERDE_CLARO, foreground=TEXTO)
        style.map("Treeview.Heading",
                  background=[("active", "#d7edd9")],
                  foreground=[("active", TEXTO)])
        self.tree.tag_configure("par", background="#f0f7f1")
        self.tree.tag_configure("impar", background=BRANCO)
        self.tree.tag_configure("ativo",     foreground=VERDE_MEDIO)
        self.tree.tag_configure("desligado", foreground="#9e9e9e")

        definicoes = [
            ("campus",     "Campus",         110, "center"),
            ("nome",       "Nome",           200, "w"),
            ("cpf",        "CPF",            120, "center"),
            ("projeto",    "Projeto",        180, "center"),
            ("tipo",       "Tipo",            70, "center"),
            ("valor",      "Valor",           80, "center"),
            ("data_inicio","Início",          90, "center"),
            ("data_deslig","Desligamento",   110, "center"),
            ("status",     "Status",          80, "center"),
        ]
        for col, heading, width, anchor in definicoes:
            self.tree.heading(col, text=heading)
            self.tree.column(col, width=width, anchor=anchor, minwidth=50)

        vsb = ttk.Scrollbar(lista_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=vsb.set)
        vsb.pack(side="right", fill="y")
        self.tree.pack(fill="both", expand=True)

        self.tree.bind("<Double-1>", lambda e: self._editar())

        # ── Ações ─────────────────────────────────────────────────────────────
        acoes_frame = tk.Frame(self, bg=BG, pady=8)
        acoes_frame.pack(fill="x", padx=15)

        esq = tk.Frame(acoes_frame, bg=BG)
        esq.pack(side="left")

        tk.Button(esq, text="Editar", bg=VERDE_MEDIO, fg=BRANCO,
                  font=("Helvetica", 10, "bold"), bd=0, padx=14, pady=7,
                  cursor="hand2", command=self._editar).pack(side="left", padx=(0, 8))

        tk.Button(esq, text="Desligar", bg=AMARELO, fg=BRANCO,
                  font=("Helvetica", 10, "bold"), bd=0, padx=14, pady=7,
                  cursor="hand2", command=self._desligar).pack(side="left", padx=(0, 8))

        tk.Button(esq, text="Excluir", bg=VERMELHO, fg=BRANCO,
                  font=("Helvetica", 10, "bold"), bd=0, padx=14, pady=7,
                  cursor="hand2", command=self._excluir).pack(side="left")

    # ── helpers ───────────────────────────────────────────────────────────────

    def _carregar_combo_projetos(self):
        self._projetos_map = {}
        opcoes = ["Todos"]
        try:
            projetos = self.db.listar_projetos()
            ativos = [p for p in projetos if p.get("ativo", 1)]
            for p in ativos:
                label = p.get("titulo_acao", f"ID {p['id']}")
                self._projetos_map[label] = p["id"]
                opcoes.append(label)
        except Exception:
            pass
        self.combo_projeto["values"] = opcoes
        self.combo_projeto.current(0)

    def _carregar(self):
        for row in self.tree.get_children():
            self.tree.delete(row)

        # filtro de projeto
        proj_sel = self.combo_projeto.get()
        projeto_id = self._projetos_map.get(proj_sel) if proj_sel != "Todos" else None

        # filtro de status
        status_sel = self.combo_status.get()

        try:
            kwargs = {}
            if projeto_id is not None:
                kwargs["projeto_id"] = projeto_id
            bolsistas = self.db.listar_bolsistas(**kwargs)
        except Exception as exc:
            messagebox.showerror("Erro", f"Não foi possível carregar bolsistas:\n{exc}")
            return

        if status_sel == "Ativos":
            bolsistas = [b for b in bolsistas if b.get("ativo", 1)]
        elif status_sel == "Desligados":
            bolsistas = [b for b in bolsistas if not b.get("ativo", 1)]

        termo_nome = self.ent_pesquisa_nome.get().strip().lower()
        if termo_nome:
            bolsistas = [
                b for b in bolsistas
                if termo_nome in str(b.get("nome", "")).lower()
            ]

        idx_vis = 0
        for b in bolsistas:
            ativo = bool(b.get("ativo", 1))
            status_txt = "Ativo" if ativo else "Desligado"

            try:
                valor_fmt = formatar_moeda(b.get("valor", 0))
            except Exception:
                valor_fmt = str(b.get("valor", ""))

            tags = []
            tags.append("par" if idx_vis % 2 == 0 else "impar")
            tags.append("ativo" if ativo else "desligado")

            self.tree.insert("", "end", iid=str(b["id"]),
                             values=(
                                 b.get("campus", ""),
                                 b.get("nome", ""),
                                 b.get("cpf", ""),
                                 b.get("titulo_acao", ""),
                                 b.get("tipo_codigo", ""),
                                 valor_fmt,
                                 _fmt_data(b.get("data_inicio")),
                                 _fmt_data(b.get("data_desligamento")),
                                 status_txt,
                             ),
                             tags=tuple(tags))
            idx_vis += 1

    def _selecionado_id(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("Aviso", "Selecione um bolsista na lista.")
            return None
        return int(sel[0])

    def _novo(self):
        BolsistaDialog(self, self.db, callback=self._carregar)

    def _editar(self):
        bid = self._selecionado_id()
        if bid is None:
            return
        BolsistaDialog(self, self.db, bolsista_id=bid, callback=self._carregar)

    def _desligar(self):
        bid = self._selecionado_id()
        if bid is None:
            return
        DesligamentoDialog(self, self.db, bid, callback=self._carregar)

    def _excluir(self):
        bid = self._selecionado_id()
        if bid is None:
            return
        if not messagebox.askyesno("Confirmar exclusão",
                                   "Deseja realmente excluir este bolsista?"):
            return
        try:
            self.db.excluir_bolsista(bid)
            self._carregar()
        except Exception as exc:
            messagebox.showerror("Erro", f"Não foi possível excluir:\n{exc}")


# ─────────────────────────────────────────────────────────────────────────────
class BolsistaDialog(tk.Toplevel):
    def __init__(self, parent, db, bolsista_id=None, callback=None):
        super().__init__(parent)
        self.db = db
        self.bolsista_id = bolsista_id
        self.callback = callback

        self.title("Editar Bolsista" if bolsista_id else "Novo Bolsista")
        self.geometry("640x560")
        self.resizable(False, False)
        self.configure(bg=BRANCO)
        self.grab_set()

        # mapas label→id para combos
        self._projetos_map = {}   # label → projeto_id
        self._tipos_map    = {}   # label → tipo_id

        self._build_ui()
        self._centralizar(parent)

        if bolsista_id:
            self._preencher()

    def _centralizar(self, parent):
        self.update_idletasks()
        x = parent.winfo_rootx() + (parent.winfo_width() // 2 - self.winfo_width() // 2)
        y = parent.winfo_rooty() + (parent.winfo_height() // 2 - self.winfo_height() // 2)
        self.geometry(f"+{x}+{y}")

    def _build_ui(self):
        # Título
        tk.Label(self,
                 text="Editar Bolsista" if self.bolsista_id else "Novo Bolsista",
                 bg=BRANCO, fg=VERDE_ESCURO,
                 font=("Helvetica", 14, "bold")).pack(pady=(18, 6), padx=20, anchor="w")

        form = tk.Frame(self, bg=BRANCO)
        form.pack(fill="both", expand=True, padx=30)

        self._entries = {}

        # linha 0: Nome (full width)
        tk.Label(form, text="Nome *", bg=BRANCO, fg=TEXTO,
                 font=("Helvetica", 10), anchor="w").grid(
            row=0, column=0, sticky="w", pady=4, padx=(0, 8))
        ent_nome = tk.Entry(form, font=("Helvetica", 11), width=45,
                            relief="solid", bd=1)
        ent_nome.grid(row=0, column=1, columnspan=3, sticky="w", pady=4)
        self._entries["nome"] = ent_nome

        # linhas duplas: (label, chave, width) × 2 por linha
        duplas = [
            [("CPF",          "cpf",           20), ("Identificação PT", "identificacao_pt", 20)],
            [("Banco",        "banco",          20), ("Agência",          "agencia",          20)],
            [("Conta",        "conta",          20), ("Operação",         "operacao",          20)],
        ]

        linha = 1
        for par in duplas:
            for col_idx, (label, chave, width) in enumerate(par):
                col_base = col_idx * 2
                tk.Label(form, text=label, bg=BRANCO, fg=TEXTO,
                         font=("Helvetica", 10), anchor="w").grid(
                    row=linha, column=col_base, sticky="w", pady=4, padx=(0, 6))
                ent = tk.Entry(form, font=("Helvetica", 11), width=width,
                               relief="solid", bd=1)
                ent.grid(row=linha, column=col_base + 1, sticky="w", pady=4, padx=(0, 12))
                self._entries[chave] = ent
            linha += 1

        # Projeto
        tk.Label(form, text="Projeto:", bg=BRANCO, fg=TEXTO,
                 font=("Helvetica", 10), anchor="w").grid(
            row=linha, column=0, sticky="w", pady=4, padx=(0, 8))
        self.combo_proj = ttk.Combobox(form, state="readonly", width=38,
                                       font=("Helvetica", 10))
        self.combo_proj.grid(row=linha, column=1, columnspan=3, sticky="w", pady=4)
        self._carregar_projetos()
        linha += 1

        # Tipo de Bolsa
        tk.Label(form, text="Tipo de Bolsa:", bg=BRANCO, fg=TEXTO,
                 font=("Helvetica", 10), anchor="w").grid(
            row=linha, column=0, sticky="w", pady=4, padx=(0, 8))
        self.combo_tipo = ttk.Combobox(form, state="readonly", width=38,
                                       font=("Helvetica", 10))
        self.combo_tipo.grid(row=linha, column=1, columnspan=3, sticky="w", pady=4)
        self._carregar_tipos()
        linha += 1

        # Data início | Data desligamento
        tk.Label(form, text="Data de Início *", bg=BRANCO, fg=TEXTO,
                 font=("Helvetica", 10), anchor="w").grid(
            row=linha, column=0, sticky="w", pady=4, padx=(0, 8))
        ent_inicio = tk.Entry(form, font=("Helvetica", 11), width=15,
                              relief="solid", bd=1)
        ent_inicio.insert(0, PLACEHOLDER_DATA)
        ent_inicio.config(fg="#aaa")
        ent_inicio.bind("<FocusIn>",  lambda e: self._placeholder_in(ent_inicio,  PLACEHOLDER_DATA))
        ent_inicio.bind("<FocusOut>", lambda e: self._placeholder_out(ent_inicio, PLACEHOLDER_DATA))
        ent_inicio.grid(row=linha, column=1, sticky="w", pady=4, padx=(0, 12))
        self._entries["data_inicio"] = ent_inicio

        tk.Label(form, text="Data de Desligamento", bg=BRANCO, fg=TEXTO,
                 font=("Helvetica", 10), anchor="w").grid(
            row=linha, column=2, sticky="w", pady=4, padx=(0, 8))
        ent_deslig = tk.Entry(form, font=("Helvetica", 11), width=15,
                              relief="solid", bd=1)
        ent_deslig.insert(0, PLACEHOLDER_DATA)
        ent_deslig.config(fg="#aaa")
        ent_deslig.bind("<FocusIn>",  lambda e: self._placeholder_in(ent_deslig,  PLACEHOLDER_DATA))
        ent_deslig.bind("<FocusOut>", lambda e: self._placeholder_out(ent_deslig, PLACEHOLDER_DATA))
        ent_deslig.grid(row=linha, column=3, sticky="w", pady=4)
        self._entries["data_deslig"] = ent_deslig
        linha += 1

        # Checkbutton ativo
        self._ativo_var = tk.BooleanVar(value=True)
        tk.Checkbutton(form, text="Bolsista ativo", variable=self._ativo_var,
                       bg=BRANCO, fg=TEXTO,
                       font=("Helvetica", 10)).grid(
            row=linha, column=0, columnspan=4, sticky="w", pady=(8, 0))

        # Rodapé
        rodape = tk.Frame(self, bg=BRANCO)
        rodape.pack(fill="x", padx=30, pady=16)

        tk.Button(rodape, text="Cancelar", bg="#e0e0e0", fg=TEXTO,
                  font=("Helvetica", 10, "bold"), bd=0, padx=14, pady=7,
                  cursor="hand2", command=self.destroy).pack(side="right", padx=(8, 0))

        tk.Button(rodape, text="Salvar", bg=VERDE_MEDIO, fg=BRANCO,
                  font=("Helvetica", 10, "bold"), bd=0, padx=14, pady=7,
                  cursor="hand2", command=self._salvar).pack(side="right")

    # ── placeholder helpers ───────────────────────────────────────────────────

    @staticmethod
    def _placeholder_in(entry, placeholder):
        if entry.get() == placeholder:
            entry.delete(0, "end")
            entry.config(fg=TEXTO)

    @staticmethod
    def _placeholder_out(entry, placeholder):
        if not entry.get().strip():
            entry.insert(0, placeholder)
            entry.config(fg="#aaa")

    # ── carregar combos ───────────────────────────────────────────────────────

    def _carregar_projetos(self):
        self._projetos_map = {}
        opcoes = []
        try:
            projetos = self.db.listar_projetos()
            for p in projetos:
                if p.get("ativo", 1):
                    label = p.get("titulo_acao", f"ID {p['id']}")
                    self._projetos_map[label] = p["id"]
                    opcoes.append(label)
        except Exception:
            pass
        self.combo_proj["values"] = opcoes
        if opcoes:
            self.combo_proj.current(0)

    def _carregar_tipos(self):
        self._tipos_map = {}
        opcoes = []
        try:
            tipos = self.db.listar_tipos_bolsa()
            for t in tipos:
                if t.get("ativo", 1):
                    try:
                        val_fmt = formatar_moeda(t.get("valor", 0))
                    except Exception:
                        val_fmt = str(t.get("valor", ""))
                    label = f"{t.get('codigo', '')} - {t.get('descricao', '')} (R$ {val_fmt})"
                    self._tipos_map[label] = t["id"]
                    opcoes.append(label)
        except Exception:
            pass
        self.combo_tipo["values"] = opcoes
        if opcoes:
            self.combo_tipo.current(0)

    # ── preencher ─────────────────────────────────────────────────────────────

    def _preencher(self):
        try:
            b = self.db.buscar_bolsista(self.bolsista_id)
        except Exception as exc:
            messagebox.showerror("Erro", f"Não foi possível carregar bolsista:\n{exc}",
                                 parent=self)
            self.destroy()
            return

        if not b:
            messagebox.showerror("Erro", "Bolsista não encontrado.", parent=self)
            self.destroy()
            return

        campos_simples = [
            ("nome",            b.get("nome", "")),
            ("cpf",             b.get("cpf", "")),
            ("identificacao_pt",b.get("identificacao_pt", "")),
            ("banco",           b.get("banco", "")),
            ("agencia",         b.get("agencia", "")),
            ("conta",           b.get("conta", "")),
            ("operacao",        b.get("operacao", "")),
        ]
        for chave, valor in campos_simples:
            ent = self._entries[chave]
            ent.config(fg=TEXTO)
            ent.delete(0, "end")
            ent.insert(0, valor)

        # datas
        for chave, campo_db in [("data_inicio", "data_inicio"),
                                 ("data_deslig",  "data_desligamento")]:
            ent = self._entries[chave]
            ent.config(fg=TEXTO)
            ent.delete(0, "end")
            val = b.get(campo_db, "")
            ent.insert(0, formatar_data(val) if val else "")

        # combo projeto
        proj_id = b.get("projeto_id")
        if proj_id is not None:
            for label, pid in self._projetos_map.items():
                if pid == proj_id:
                    self.combo_proj.set(label)
                    break

        # combo tipo
        tipo_id = b.get("tipo_id")
        if tipo_id is not None:
            for label, tid in self._tipos_map.items():
                if tid == tipo_id:
                    self.combo_tipo.set(label)
                    break

        self._ativo_var.set(bool(b.get("ativo", 1)))

    # ── salvar ────────────────────────────────────────────────────────────────

    def _salvar(self):
        nome            = self._entries["nome"].get().strip()
        cpf             = self._entries["cpf"].get().strip()
        banco           = self._entries["banco"].get().strip()
        agencia         = self._entries["agencia"].get().strip()
        conta           = self._entries["conta"].get().strip()
        operacao        = self._entries["operacao"].get().strip()
        identificacao_pt= self._entries["identificacao_pt"].get().strip()
        ativo           = int(self._ativo_var.get())

        raw_inicio = self._entries["data_inicio"].get().strip()
        raw_deslig = self._entries["data_deslig"].get().strip()

        data_inicio = raw_inicio if raw_inicio != PLACEHOLDER_DATA else ""
        data_deslig = raw_deslig if raw_deslig != PLACEHOLDER_DATA else ""

        proj_label = self.combo_proj.get()
        projeto_id = self._projetos_map.get(proj_label)

        tipo_label = self.combo_tipo.get()
        tipo_id    = self._tipos_map.get(tipo_label)

        erros = []
        if not nome:
            erros.append("Nome é obrigatório.")
        if not data_inicio:
            erros.append("Data de Início é obrigatória.")
        elif not validar_data(data_inicio):
            erros.append("Data de Início inválida (use DD/MM/AAAA).")
        if data_deslig and not validar_data(data_deslig):
            erros.append("Data de Desligamento inválida (use DD/MM/AAAA).")

        if erros:
            messagebox.showerror("Campos obrigatórios", "\n".join(erros), parent=self)
            return

        data_inicio_db = data_para_banco(data_inicio)
        data_deslig_db = data_para_banco(data_deslig) if data_deslig else None

        dados = (nome, cpf, banco, agencia, conta, operacao,
                 identificacao_pt, projeto_id, tipo_id,
                 data_inicio_db, data_deslig_db, ativo)
        try:
            self.db.salvar_bolsista(dados, self.bolsista_id)
        except Exception as exc:
            messagebox.showerror("Erro", f"Não foi possível salvar:\n{exc}", parent=self)
            return

        self.destroy()
        if self.callback:
            self.callback()


# ─────────────────────────────────────────────────────────────────────────────
class DesligamentoDialog(tk.Toplevel):
    def __init__(self, parent, db, bolsista_id, callback=None):
        super().__init__(parent)
        self.db = db
        self.bolsista_id = bolsista_id
        self.callback = callback

        self.title("Desligar Bolsista")
        self.geometry("380x200")
        self.resizable(False, False)
        self.configure(bg=BRANCO)
        self.grab_set()

        self._build_ui()
        self._centralizar(parent)

    def _centralizar(self, parent):
        self.update_idletasks()
        x = parent.winfo_rootx() + (parent.winfo_width() // 2 - self.winfo_width() // 2)
        y = parent.winfo_rooty() + (parent.winfo_height() // 2 - self.winfo_height() // 2)
        self.geometry(f"+{x}+{y}")

    def _build_ui(self):
        tk.Label(self, text="Desligar Bolsista", bg=BRANCO, fg=VERDE_ESCURO,
                 font=("Helvetica", 14, "bold")).pack(pady=(20, 12), padx=20, anchor="w")

        form = tk.Frame(self, bg=BRANCO)
        form.pack(padx=30, fill="x")

        tk.Label(form, text="Data de Desligamento:", bg=BRANCO, fg=TEXTO,
                 font=("Helvetica", 10)).grid(row=0, column=0, sticky="w", pady=6, padx=(0, 10))

        self._ent_data = tk.Entry(form, font=("Helvetica", 11), width=15,
                                  relief="solid", bd=1)
        self._ent_data.insert(0, hoje_formatado())
        self._ent_data.grid(row=0, column=1, sticky="w", pady=6)

        rodape = tk.Frame(self, bg=BRANCO)
        rodape.pack(fill="x", padx=30, pady=20)

        tk.Button(rodape, text="Cancelar", bg="#e0e0e0", fg=TEXTO,
                  font=("Helvetica", 10, "bold"), bd=0, padx=14, pady=7,
                  cursor="hand2", command=self.destroy).pack(side="right", padx=(8, 0))

        tk.Button(rodape, text="Confirmar Desligamento", bg=AMARELO, fg=BRANCO,
                  font=("Helvetica", 10, "bold"), bd=0, padx=14, pady=7,
                  cursor="hand2", command=self._confirmar).pack(side="right")

    def _confirmar(self):
        data_deslig = self._ent_data.get().strip()

        if not data_deslig:
            messagebox.showerror("Erro", "Informe a data de desligamento.", parent=self)
            return
        if not validar_data(data_deslig):
            messagebox.showerror("Erro", "Data inválida. Use o formato DD/MM/AAAA.",
                                 parent=self)
            return

        try:
            b = self.db.buscar_bolsista(self.bolsista_id)
        except Exception as exc:
            messagebox.showerror("Erro", f"Não foi possível carregar bolsista:\n{exc}",
                                 parent=self)
            return

        if not b:
            messagebox.showerror("Erro", "Bolsista não encontrado.", parent=self)
            self.destroy()
            return

        dados = (
            b.get("nome", ""),
            b.get("cpf", ""),
            b.get("banco", ""),
            b.get("agencia", ""),
            b.get("conta", ""),
            b.get("operacao", ""),
            b.get("identificacao_pt", ""),
            b.get("projeto_id"),
            b.get("tipo_id"),
            b.get("data_inicio", ""),
            data_para_banco(data_deslig),
            0,  # ativo = False
        )

        try:
            self.db.salvar_bolsista(dados, self.bolsista_id)
        except Exception as exc:
            messagebox.showerror("Erro", f"Não foi possível desligar bolsista:\n{exc}",
                                 parent=self)
            return

        self.destroy()
        if self.callback:
            self.callback()
