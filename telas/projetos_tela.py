import tkinter as tk
from tkinter import ttk, messagebox
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from utils import formatar_moeda, validar_data, nome_mes

VERDE_ESCURO = "#1B6B2F"
VERDE_MEDIO  = "#2f9e41"
VERDE_CLARO  = "#e8f5e9"
BG           = "#f5f7f5"
TEXTO        = "#1a2e1a"
AMARELO      = "#f39c12"
VERMELHO     = "#c0392b"
BRANCO       = "#FFFFFF"


class ProjetosTela(tk.Frame):
    def __init__(self, parent, db):
        super().__init__(parent, bg=BG)
        self.db = db
        self._build_ui()
        self._carregar()

    def _build_ui(self):
        # ── Header ──────────────────────────────────────────────────────────
        header = tk.Frame(self, bg=VERDE_ESCURO, height=55)
        header.pack(fill="x")
        header.pack_propagate(False)

        tk.Label(header, text="Projetos", bg=VERDE_ESCURO, fg=BRANCO,
                 font=("Helvetica", 15, "bold")).pack(side="left", padx=20, pady=15)

        btn_frame = tk.Frame(header, bg=VERDE_ESCURO)
        btn_frame.pack(side="right", padx=15, pady=10)

        tk.Button(btn_frame, text="+ Novo Projeto", bg=VERDE_MEDIO, fg=BRANCO,
                  font=("Helvetica", 10, "bold"), bd=0, padx=14, pady=7,
                  cursor="hand2", command=self._novo).pack()

        # ── Filtros ──────────────────────────────────────────────────────────
        filtro_frame = tk.Frame(self, bg=BG, pady=8)
        filtro_frame.pack(fill="x", padx=15)

        tk.Label(filtro_frame, text="Campus:", bg=BG, fg=TEXTO,
                 font=("Helvetica", 10)).pack(side="left")

        self.combo_campus = ttk.Combobox(filtro_frame, state="readonly", width=22,
                                         font=("Helvetica", 10))
        self.combo_campus.pack(side="left", padx=(5, 10))

        tk.Button(filtro_frame, text="Filtrar", bg=VERDE_ESCURO, fg=BRANCO,
                  font=("Helvetica", 10, "bold"), bd=0, padx=12, pady=4,
                  cursor="hand2", command=self._carregar).pack(side="left")

        self._atualizar_combo_campus()

        # ── Lista ─────────────────────────────────────────────────────────────
        lista_frame = tk.LabelFrame(self, text=" Lista de Projetos ", bg=BG, fg=TEXTO,
                                    font=("Helvetica", 10, "bold"), padx=10, pady=8)
        lista_frame.pack(fill="both", expand=True, padx=15, pady=(0, 5))

        cols = ("campus", "sipac", "titulo", "coordenador", "planos_trab",
                "bolsistas", "status")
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
        self.tree.tag_configure("inativo", foreground="#9e9e9e")

        definicoes = [
            ("campus",      "Campus",           130, "center"),
            ("sipac",       "Nº SIPAC",         150, "center"),
            ("titulo",      "Título da Ação",   250, "w"),
            ("coordenador", "Coordenador",      160, "center"),
            ("planos_trab", "Planos de Trabalho",170, "center"),
            ("bolsistas",   "Bolsistas Ativos", 110, "center"),
            ("status",      "Status",            80, "center"),
        ]
        for col, heading, width, anchor in definicoes:
            self.tree.heading(col, text=heading)
            self.tree.column(col, width=width, anchor=anchor, minwidth=60)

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

        tk.Button(esq, text="Excluir", bg=VERMELHO, fg=BRANCO,
                  font=("Helvetica", 10, "bold"), bd=0, padx=14, pady=7,
                  cursor="hand2", command=self._excluir).pack(side="left")

        dir_ = tk.Frame(acoes_frame, bg=BG)
        dir_.pack(side="right")

        tk.Button(dir_, text="Exportar Excel", bg=AMARELO, fg=BRANCO,
                  font=("Helvetica", 10, "bold"), bd=0, padx=14, pady=7,
                  cursor="hand2", command=self._exportar_excel).pack()

    # ── helpers ───────────────────────────────────────────────────────────────

    def _atualizar_combo_campus(self):
        campus_lista = ["Todos"]
        try:
            campus_lista += [c for c in self.db.listar_campus() if c]
        except Exception:
            pass
        self.combo_campus["values"] = campus_lista
        self.combo_campus.current(0)

    def _carregar(self):
        for row in self.tree.get_children():
            self.tree.delete(row)

        filtro = self.combo_campus.get()
        filtro_campus = None if filtro == "Todos" else filtro

        try:
            projetos = self.db.listar_projetos()
        except Exception as exc:
            messagebox.showerror("Erro", f"Não foi possível carregar projetos:\n{exc}")
            return

        if filtro_campus:
            projetos = [p for p in projetos if p.get("campus") == filtro_campus]

        for idx, p in enumerate(projetos):
            try:
                bolsistas_ativos = self.db.listar_bolsistas(
                    projeto_id=p["id"], apenas_ativos=True
                )
                qtd = len(bolsistas_ativos) if bolsistas_ativos else 0
            except Exception:
                qtd = 0

            ativo = p.get("ativo", 1)
            status_txt = "Ativo" if ativo else "Inativo"

            tags = []
            tags.append("par" if idx % 2 == 0 else "impar")
            if not ativo:
                tags.append("inativo")

            self.tree.insert("", "end", iid=str(p["id"]),
                             values=(
                                 p.get("campus", ""),
                                 p.get("sipac", ""),
                                 p.get("titulo_acao", ""),
                                 p.get("coordenador", ""),
                                 p.get("planos_trabalho", ""),
                                 qtd,
                                 status_txt,
                             ),
                             tags=tuple(tags))

    def _selecionado_id(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("Aviso", "Selecione um projeto na lista.")
            return None
        return int(sel[0])

    def _novo(self):
        ProjetoDialog(self, self.db, callback=self._carregar)

    def _editar(self):
        pid = self._selecionado_id()
        if pid is None:
            return
        ProjetoDialog(self, self.db, projeto_id=pid, callback=self._carregar)

    def _excluir(self):
        pid = self._selecionado_id()
        if pid is None:
            return
        if not messagebox.askyesno("Confirmar exclusão",
                                   "Deseja realmente excluir este projeto?\n"
                                   "Bolsistas vinculados também podem ser afetados."):
            return
        try:
            self.db.excluir_projeto(pid)
            self._carregar()
            self._atualizar_combo_campus()
        except Exception as exc:
            messagebox.showerror("Erro", f"Não foi possível excluir:\n{exc}")

    def _exportar_excel(self):
        try:
            import openpyxl
            from tkinter import filedialog
            from datetime import datetime
        except ImportError:
            messagebox.showerror("Erro", "Biblioteca openpyxl não encontrada.")
            return

        caminho = filedialog.asksaveasfilename(
            defaultextension=".xlsx",
            filetypes=[("Excel", "*.xlsx")],
            initialfile=f"projetos_{datetime.today().strftime('%Y%m%d')}.xlsx",
        )
        if not caminho:
            return

        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Projetos"

        cabecalhos = ["Campus", "Nº SIPAC", "Título da Ação",
                      "Coordenador", "Planos de Trabalho",
                      "Bolsistas Ativos", "Status"]
        ws.append(cabecalhos)

        for iid in self.tree.get_children():
            ws.append(list(self.tree.item(iid, "values")))

        try:
            wb.save(caminho)
            messagebox.showinfo("Exportado", f"Arquivo salvo em:\n{caminho}")
        except Exception as exc:
            messagebox.showerror("Erro", f"Não foi possível salvar:\n{exc}")


# ─────────────────────────────────────────────────────────────────────────────
class ProjetoDialog(tk.Toplevel):
    def __init__(self, parent, db, projeto_id=None, callback=None):
        super().__init__(parent)
        self.db = db
        self.projeto_id = projeto_id
        self.callback = callback

        self.title("Editar Projeto" if projeto_id else "Novo Projeto")
        self.geometry("580x455")
        self.resizable(False, False)
        self.configure(bg=BRANCO)
        self.grab_set()

        self._build_ui()
        self._centralizar(parent)

        if projeto_id:
            self._preencher()

    def _centralizar(self, parent):
        self.update_idletasks()
        x = parent.winfo_rootx() + (parent.winfo_width() // 2 - self.winfo_width() // 2)
        y = parent.winfo_rooty() + (parent.winfo_height() // 2 - self.winfo_height() // 2)
        self.geometry(f"+{x}+{y}")

    def _build_ui(self):
        # Título
        tk.Label(self, text="Editar Projeto" if self.projeto_id else "Novo Projeto",
                 bg=BRANCO, fg=VERDE_ESCURO,
                 font=("Helvetica", 14, "bold")).pack(pady=(18, 10), padx=20, anchor="w")

        # Formulário
        form = tk.Frame(self, bg=BRANCO)
        form.pack(fill="both", expand=True, padx=30)

        campos = [
            ("Título da Ação *",       "titulo"),
            ("Campus *",               "campus"),
            ("Coordenador *",          "coordenador"),
            ("Nº Processo SIPAC",      "sipac"),
            ("Nº Plano de Trabalho 1", "plano_trab"),
            ("Nº Plano de Trabalho 2", "plano_trab_2"),
        ]

        self._entries = {}
        for linha, (label, chave) in enumerate(campos):
            tk.Label(form, text=label, bg=BRANCO, fg=TEXTO,
                     font=("Helvetica", 10), anchor="w").grid(
                row=linha, column=0, sticky="w", pady=5, padx=(0, 10))
            ent = tk.Entry(form, font=("Helvetica", 11), width=40,
                           relief="solid", bd=1)
            ent.grid(row=linha, column=1, sticky="w", pady=5)
            self._entries[chave] = ent

        # Checkbutton ativo
        self._ativo_var = tk.BooleanVar(value=True)
        tk.Checkbutton(form, text="Projeto ativo", variable=self._ativo_var,
                       bg=BRANCO, fg=TEXTO,
                       font=("Helvetica", 10)).grid(
            row=len(campos), column=0, columnspan=2, sticky="w", pady=(10, 0))

        # Rodapé
        rodape = tk.Frame(self, bg=BRANCO)
        rodape.pack(fill="x", padx=30, pady=20)

        tk.Button(rodape, text="Cancelar", bg="#e0e0e0", fg=TEXTO,
                  font=("Helvetica", 10, "bold"), bd=0, padx=14, pady=7,
                  cursor="hand2", command=self.destroy).pack(side="right", padx=(8, 0))

        tk.Button(rodape, text="Salvar", bg=VERDE_MEDIO, fg=BRANCO,
                  font=("Helvetica", 10, "bold"), bd=0, padx=14, pady=7,
                  cursor="hand2", command=self._salvar).pack(side="right")

    def _preencher(self):
        try:
            projeto = self.db.buscar_projeto(self.projeto_id)
        except Exception as exc:
            messagebox.showerror("Erro", f"Não foi possível carregar projeto:\n{exc}",
                                 parent=self)
            self.destroy()
            return

        if not projeto:
            messagebox.showerror("Erro", "Projeto não encontrado.", parent=self)
            self.destroy()
            return

        self._entries["titulo"].insert(0,     projeto.get("titulo_acao", ""))
        self._entries["campus"].insert(0,     projeto.get("campus", ""))
        self._entries["coordenador"].insert(0, projeto.get("coordenador", ""))
        self._entries["sipac"].insert(0,      projeto.get("sipac", ""))
        self._entries["plano_trab"].insert(0, projeto.get("plano_trabalho", ""))
        self._entries["plano_trab_2"].insert(0, projeto.get("plano_trabalho_2", ""))
        self._ativo_var.set(bool(projeto.get("ativo", 1)))

    def _salvar(self):
        titulo      = self._entries["titulo"].get().strip()
        campus      = self._entries["campus"].get().strip()
        coordenador = self._entries["coordenador"].get().strip()
        sipac       = self._entries["sipac"].get().strip()
        plano_trab  = self._entries["plano_trab"].get().strip()
        plano_trab_2 = self._entries["plano_trab_2"].get().strip()
        ativo       = int(self._ativo_var.get())

        erros = []
        if not titulo:
            erros.append("Título da Ação é obrigatório.")
        if not campus:
            erros.append("Campus é obrigatório.")
        if not coordenador:
            erros.append("Coordenador é obrigatório.")

        if erros:
            messagebox.showerror("Campos obrigatórios",
                                 "\n".join(erros), parent=self)
            return

        dados = (sipac, coordenador, titulo, campus, plano_trab, plano_trab_2, ativo)
        try:
            self.db.salvar_projeto(dados, self.projeto_id)
        except Exception as exc:
            messagebox.showerror("Erro", f"Não foi possível salvar:\n{exc}", parent=self)
            return

        self.destroy()
        if self.callback:
            self.callback()
