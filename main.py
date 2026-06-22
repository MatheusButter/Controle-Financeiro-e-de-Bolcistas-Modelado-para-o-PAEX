import tkinter as tk
from tkinter import ttk
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from database import Database
from telas.dashboard_tela import DashboardTela
from telas.projetos_tela import ProjetosTela
from telas.bolsistas_tela import BolsistasTela
from telas.folha_tela import FolhaTela
from telas.historico_tela import HistoricoTela
from telas.configuracoes_tela import ConfiguracoesTela

VERDE_ESCURO = "#1B6B2F"
VERDE_MEDIO  = "#2f9e41"
VERDE_CLARO  = "#e8f5e9"
BG           = "#f5f7f5"
TEXTO        = "#1a2e1a"
BRANCO       = "#FFFFFF"

SIDEBAR_WIDTH = 220

NAV_ITENS = [
    ("dashboard",     "  Dashboard"),
    ("projetos",      "  Projetos"),
    ("bolsistas",     "  Bolsistas"),
    ("folha",         "  Folha de Pagamento"),
    ("historico",     "  Histórico de Folhas"),
]


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("PAEX IFES — Controle de Bolsistas e Projetos")
        self.geometry("1350x780")
        self.minsize(1100, 650)
        self.configure(bg=VERDE_ESCURO)

        # Ícone (ignora se não encontrar)
        try:
            self.iconbitmap("")
        except Exception:
            pass

        self.db = Database()
        self.db.inicializar()

        self._build_ui()
        self.mostrar_tela("dashboard")

    # ─── Layout principal ────────────────────────────────────────────────────

    def _build_ui(self):
        self._build_sidebar()

        self.content = tk.Frame(self, bg=BG)
        self.content.pack(side="right", fill="both", expand=True)

    def _build_sidebar(self):
        self.sidebar = tk.Frame(self, bg=VERDE_ESCURO, width=SIDEBAR_WIDTH)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        # Logo / Título
        logo_frame = tk.Frame(self.sidebar, bg=VERDE_ESCURO, pady=20)
        logo_frame.pack(fill="x")

        tk.Label(logo_frame, text="PAEX IFES",
                 bg=VERDE_ESCURO, fg=BRANCO,
                 font=("Helvetica", 20, "bold")).pack()
        tk.Label(logo_frame, text="Controle de Bolsas",
                 bg=VERDE_ESCURO, fg="#a8d5b5",
                 font=("Helvetica", 9)).pack()

        # Separador
        tk.Frame(self.sidebar, bg=VERDE_MEDIO, height=1).pack(fill="x", padx=15, pady=(0, 10))

        # Botões de navegação
        self.nav_btns: dict[str, tk.Button] = {}
        for key, label in NAV_ITENS:
            btn = self._btn_nav(key, label)
            self.nav_btns[key] = btn

        # Separador e Config
        tk.Frame(self.sidebar, bg=VERDE_MEDIO, height=1).pack(fill="x", padx=15, pady=10)

        cfg_btn = self._btn_nav("configuracoes", "  Configurações")
        self.nav_btns["configuracoes"] = cfg_btn

        # Versão no rodapé
        tk.Label(self.sidebar, text="v1.0  •  PAEX IFES",
                 bg=VERDE_ESCURO, fg="#4a9960",
                 font=("Helvetica", 8)).pack(side="bottom", pady=12)

    def _btn_nav(self, key: str, label: str) -> tk.Button:
        btn = tk.Button(
            self.sidebar,
            text=label,
            bg=VERDE_ESCURO,
            fg=BRANCO,
            font=("Helvetica", 11),
            bd=0,
            padx=18,
            pady=11,
            anchor="w",
            cursor="hand2",
            relief="flat",
            activebackground=VERDE_MEDIO,
            activeforeground=BRANCO,
            command=lambda k=key: self.mostrar_tela(k),
        )
        btn.pack(fill="x", pady=1)
        return btn

    # ─── Navegação ───────────────────────────────────────────────────────────

    def mostrar_tela(self, nome: str):
        # Destaca botão ativo
        for key, btn in self.nav_btns.items():
            if key == nome:
                btn.configure(bg=VERDE_MEDIO)
            else:
                btn.configure(bg=VERDE_ESCURO)

        # Destrói conteúdo atual
        for widget in self.content.winfo_children():
            widget.destroy()

        # Instancia tela correta
        telas = {
            "dashboard":     DashboardTela,
            "projetos":      ProjetosTela,
            "bolsistas":     BolsistasTela,
            "folha":         FolhaTela,
            "historico":     HistoricoTela,
            "configuracoes": ConfiguracoesTela,
        }

        tela_cls = telas.get(nome)
        if tela_cls:
            tela_cls(self.content, self.db).pack(fill="both", expand=True)


def main():
    # Garante que o diretório de trabalho seja o da aplicação
    os.chdir(os.path.dirname(os.path.abspath(__file__)))

    app = App()

    # Centraliza na tela
    app.update_idletasks()
    w = app.winfo_width()
    h = app.winfo_height()
    sw = app.winfo_screenwidth()
    sh = app.winfo_screenheight()
    app.geometry(f"{w}x{h}+{(sw - w) // 2}+{(sh - h) // 2}")

    app.mainloop()


if __name__ == "__main__":
    main()
