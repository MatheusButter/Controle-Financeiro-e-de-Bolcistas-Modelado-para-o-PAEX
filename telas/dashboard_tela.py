import tkinter as tk
from tkinter import ttk, messagebox
from datetime import date
import math
import sys, os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import utils
from utils import formatar_moeda, nome_mes, projetar_saldo, ano_atual, mes_atual

try:
    import exportar
    EXPORTAR_OK = True
except ImportError:
    EXPORTAR_OK = False

try:
    import openpyxl  # noqa: F401
    OPENPYXL_OK = True
except ImportError:
    OPENPYXL_OK = False

# ── Paleta de cores ──────────────────────────────────────────────────────────
VERDE_ESCURO = "#1B6B2F"
VERDE_MEDIO  = "#2f9e41"
VERDE_CLARO  = "#e8f5e9"
BG           = "#f5f7f5"
TEXTO        = "#1a2e1a"
AMARELO      = "#f39c12"
VERMELHO     = "#c0392b"
BRANCO       = "#FFFFFF"


# ── Helpers ──────────────────────────────────────────────────────────────────

def _criar_card(parent, titulo, valor, cor):
    """Cria e retorna um card com borda colorida à esquerda."""
    card = tk.Frame(parent, bg=BRANCO, relief="flat",
                    highlightthickness=1, highlightbackground="#e2e8e2")
    borda_esq = tk.Frame(card, bg=cor, width=6)
    borda_esq.pack(side="left", fill="y")
    inner = tk.Frame(card, bg=BRANCO, padx=14, pady=12)
    inner.pack(side="left")
    lbl_titulo = tk.Label(inner, text=titulo, bg=BRANCO, fg="#64748b",
                          font=("Helvetica", 9))
    lbl_titulo.pack(anchor="w")
    lbl_valor = tk.Label(inner, text=valor, bg=BRANCO, fg=TEXTO,
                         font=("Helvetica", 15, "bold"))
    lbl_valor.pack(anchor="w")
    return card, lbl_valor


# ╔══════════════════════════════════════════════════════════════════════════╗
# ║                          DashboardTela                                   ║
# ╚══════════════════════════════════════════════════════════════════════════╝

class DashboardTela(tk.Frame):
    """Tela principal — Dashboard de Orçamento e Projeção."""

    def __init__(self, parent, db):
        super().__init__(parent, bg=BG)
        self.db = db
        self._refs_cards = {}          # label de valor de cada card
        self._dados_projetos = []      # cache para exportação

        self._build_ui()
        self._atualizar()

    # ── Construção do esqueleto ───────────────────────────────────────────

    def _build_ui(self):
        # Header
        header = tk.Frame(self, bg=VERDE_ESCURO, height=55)
        header.pack(fill="x")
        header.pack_propagate(False)
        tk.Label(
            header,
            text="Dashboard — Orçamento e Projeção",
            bg=VERDE_ESCURO, fg=BRANCO,
            font=("Helvetica", 14, "bold"),
            padx=20
        ).pack(side="left", pady=10)

        # Canvas com scroll para o conteúdo
        outer = tk.Frame(self, bg=BG)
        outer.pack(fill="both", expand=True)

        self.canvas = tk.Canvas(outer, bg=BG, highlightthickness=0)
        vsb = ttk.Scrollbar(outer, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=vsb.set)

        vsb.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)

        self.inner = tk.Frame(self.canvas, bg=BG)
        self._win_id = self.canvas.create_window((0, 0), window=self.inner, anchor="nw")

        self.inner.bind("<Configure>", self._on_frame_configure)
        self.canvas.bind("<Configure>", self._on_canvas_configure)

        # Scroll com mouse
        self.canvas.bind_all("<MouseWheel>", self._on_mousewheel)

        # ── Seção 1: Seletor de ano + cards ──────────────────────────────
        self._build_secao_ano()
        self._build_cards()
        self._build_secao_graficos()

        # ── Seção 2: Projeção mês a mês ──────────────────────────────────
        self._build_secao_projecao()

        # ── Seção 3: Gasto por projeto ────────────────────────────────────
        self._build_secao_projetos()

    # ── Eventos do Canvas ─────────────────────────────────────────────────

    def _on_frame_configure(self, event):
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))

    def _on_canvas_configure(self, event):
        self.canvas.itemconfig(self._win_id, width=event.width)

    def _on_mousewheel(self, event):
        self.canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

    # ── Seção 1: Seletor de Ano ───────────────────────────────────────────

    def _build_secao_ano(self):
        frame = tk.Frame(self.inner, bg=BG, padx=20, pady=15)
        frame.pack(fill="x")

        tk.Label(frame, text="Orçamento:", bg=BG, fg=TEXTO,
                 font=("Helvetica", 10, "bold")).pack(side="left")

        self._orcamentos_map = {}
        self.cmb_orcamento = ttk.Combobox(frame, values=[], width=32,
                                          state="readonly", font=("Helvetica", 10))
        self.cmb_orcamento.pack(side="left", padx=(6, 16))
        self._carregar_combo_orcamentos()

        tk.Button(
            frame, text="Atualizar",
            command=self._atualizar,
            bg=VERDE_MEDIO, fg=BRANCO,
            font=("Helvetica", 10, "bold"),
            bd=0, padx=14, pady=6, cursor="hand2", relief="flat"
        ).pack(side="left")

    # ── Cards ─────────────────────────────────────────────────────────────

    def _build_cards(self):
        self.frame_cards = tk.Frame(self.inner, bg=BG, padx=20, pady=4)
        self.frame_cards.pack(fill="x")

        # Card 1 – Orçamento da vigência
        c1, lbl = _criar_card(self.frame_cards, "Orçamento da Vigência", "R$ 0,00", VERDE_ESCURO)
        c1.pack(side="left", padx=(0, 10), ipadx=6, ipady=4)
        self._refs_cards["orcamento"] = lbl

        # Card 2 – Total Pago
        c2, lbl = _criar_card(self.frame_cards, "Total Pago", "R$ 0,00", VERMELHO)
        c2.pack(side="left", padx=(0, 10), ipadx=6, ipady=4)
        self._refs_cards["pago"] = lbl

        # Card 3 – Saldo Disponível
        c3, lbl = _criar_card(self.frame_cards, "Saldo Disponível", "R$ 0,00", VERDE_MEDIO)
        c3.pack(side="left", padx=(0, 10), ipadx=6, ipady=4)
        self._refs_cards["saldo"] = lbl
        self._card_saldo_widget = c3

        # Card 4 – Gasto Estimado/Mês
        c4, lbl = _criar_card(self.frame_cards, "Gasto Estimado/Mês", "R$ 0,00", AMARELO)
        c4.pack(side="left", padx=(0, 10), ipadx=6, ipady=4)
        self._refs_cards["estimado"] = lbl

        # Card 5 – Bolsistas Ativos (menor)
        c5 = tk.Frame(self.frame_cards, bg=BRANCO, relief="flat",
                      highlightthickness=1, highlightbackground="#e2e8e2")
        borda = tk.Frame(c5, bg=VERDE_ESCURO, width=6)
        borda.pack(side="left", fill="y")
        inner5 = tk.Frame(c5, bg=BRANCO, padx=12, pady=10)
        inner5.pack(side="left")
        tk.Label(inner5, text="Bolsistas Ativos", bg=BRANCO, fg="#64748b",
                 font=("Helvetica", 9)).pack(anchor="w")
        lbl5 = tk.Label(inner5, text="0", bg=BRANCO, fg=TEXTO,
                        font=("Helvetica", 15, "bold"))
        lbl5.pack(anchor="w")
        c5.pack(side="left", ipadx=4, ipady=4)
        self._refs_cards["ativos"] = lbl5

    # ── Seção 2: Projeção ─────────────────────────────────────────────────

    def _build_secao_graficos(self):
        frame_ext = tk.Frame(self.inner, bg=BG, padx=20, pady=8)
        frame_ext.pack(fill="both", expand=True)

        lf = tk.LabelFrame(
            frame_ext,
            text="Gráficos de Monitoramento",
            bg=BG, fg=VERDE_ESCURO,
            font=("Helvetica", 11, "bold"),
            pady=10, padx=14
        )
        lf.pack(fill="both", expand=True)

        self.canvas_meses = self._criar_canvas_grafico(lf, "Gasto por mês")
        self.canvas_tipos = self._criar_canvas_grafico(lf, "Distribuição por tipo")
        self.canvas_projetos = self._criar_canvas_grafico(lf, "Top projetos por gasto")

        self.canvas_meses.grid(row=0, column=0, sticky="nsew", padx=(0, 10), pady=(0, 10))
        self.canvas_tipos.grid(row=0, column=1, sticky="nsew", padx=(0, 10), pady=(0, 10))
        self.canvas_projetos.grid(row=0, column=2, sticky="nsew", pady=(0, 10))
        for col in range(3):
            lf.grid_columnconfigure(col, weight=1)

    def _criar_canvas_grafico(self, parent, titulo):
        canvas = tk.Canvas(
            parent,
            width=330,
            height=230,
            bg=BRANCO,
            highlightthickness=1,
            highlightbackground="#d9e6dc",
        )
        canvas.create_text(14, 12, text=titulo, anchor="nw",
                           fill=TEXTO, font=("Helvetica", 10, "bold"))
        return canvas

    def _preparar_canvas_grafico(self, canvas, titulo):
        canvas.delete("all")
        canvas.create_rectangle(0, 0, 2000, 2000, fill=BRANCO, outline="")
        canvas.create_text(14, 12, text=titulo, anchor="nw",
                           fill=TEXTO, font=("Helvetica", 10, "bold"))

    def _dimensoes_canvas(self, canvas):
        canvas.update_idletasks()
        largura = canvas.winfo_width() or int(canvas.cget("width"))
        altura = canvas.winfo_height() or int(canvas.cget("height"))
        return max(largura, 260), max(altura, 190)

    def _texto_sem_dados(self, canvas):
        largura, altura = self._dimensoes_canvas(canvas)
        canvas.create_text(
            largura / 2, altura / 2,
            text="Sem dados no periodo",
            fill="#7a8a7f",
            font=("Helvetica", 10)
        )

    def _abreviar(self, texto, limite=18):
        texto = str(texto or "").strip()
        return texto if len(texto) <= limite else texto[:limite - 3] + "..."

    def _atualizar_graficos(self, orcamento):
        meses = self.db.total_pago_por_mes_periodo(
            orcamento["mes_inicio"], orcamento["ano_inicio"],
            orcamento["mes_fim"], orcamento["ano_fim"]
        )
        tipos = self.db.gasto_por_tipo_periodo(
            orcamento["mes_inicio"], orcamento["ano_inicio"],
            orcamento["mes_fim"], orcamento["ano_fim"]
        )
        projetos = self.db.gasto_por_projeto_periodo(
            orcamento["mes_inicio"], orcamento["ano_inicio"],
            orcamento["mes_fim"], orcamento["ano_fim"]
        )

        self._desenhar_gasto_mensal(self.canvas_meses, meses)
        self._desenhar_distribuicao_tipo(self.canvas_tipos, tipos)
        self._desenhar_top_projetos(self.canvas_projetos, projetos)

    def _desenhar_gasto_mensal(self, canvas, dados):
        self._preparar_canvas_grafico(canvas, "Gasto por mes")
        largura, altura = self._dimensoes_canvas(canvas)
        dados = [d for d in dados if d["total"] > 0]
        if not dados:
            self._texto_sem_dados(canvas)
            return

        margem_esq, margem_dir = 42, 16
        topo, base = 48, altura - 42
        area_largura = largura - margem_esq - margem_dir
        area_altura = base - topo
        max_total = max(float(d["total"]) for d in dados) or 1
        passo = area_largura / max(len(dados), 1)
        barra_larg = max(12, min(28, passo * 0.55))

        canvas.create_line(margem_esq, topo, margem_esq, base, fill="#d7e4da")
        canvas.create_line(margem_esq, base, largura - margem_dir, base, fill="#d7e4da")

        for i, item in enumerate(dados):
            total = float(item["total"])
            h = (total / max_total) * area_altura
            x = margem_esq + passo * i + (passo - barra_larg) / 2
            y = base - h
            canvas.create_rectangle(x, y, x + barra_larg, base,
                                    fill=VERDE_MEDIO, outline="")
            canvas.create_text(x + barra_larg / 2, base + 12,
                               text=nome_mes(item["mes"])[:3],
                               fill="#52635a", font=("Helvetica", 8))
            if i == dados.index(max(dados, key=lambda d: d["total"])):
                canvas.create_text(x + barra_larg / 2, y - 8,
                                   text=formatar_moeda(total),
                                   fill=TEXTO, font=("Helvetica", 8, "bold"))

    def _desenhar_distribuicao_tipo(self, canvas, dados):
        self._preparar_canvas_grafico(canvas, "Distribuicao por tipo")
        largura, altura = self._dimensoes_canvas(canvas)
        dados = [d for d in dados if d["total"] > 0]
        if not dados:
            self._texto_sem_dados(canvas)
            return

        cores = [VERDE_ESCURO, VERDE_MEDIO, AMARELO, "#4f8fba", "#8a6fb0", VERMELHO]
        total = sum(float(d["total"]) for d in dados)
        cx, cy = 95, max(118, altura / 2 + 12)
        raio = min(58, max(42, altura / 4))
        inicio = 90

        for i, item in enumerate(dados):
            valor = float(item["total"])
            angulo = 360 * valor / total
            canvas.create_arc(cx - raio, cy - raio, cx + raio, cy + raio,
                              start=inicio, extent=-angulo,
                              fill=cores[i % len(cores)], outline=BRANCO, width=2)
            inicio -= angulo

        canvas.create_oval(cx - 24, cy - 24, cx + 24, cy + 24,
                           fill=BRANCO, outline=BRANCO)
        canvas.create_text(cx, cy - 4, text="Total", fill="#64748b",
                           font=("Helvetica", 8))
        canvas.create_text(cx, cy + 10, text=formatar_moeda(total),
                           fill=TEXTO, font=("Helvetica", 8, "bold"))

        legenda_x = 170
        legenda_y = 64
        for i, item in enumerate(dados[:5]):
            y = legenda_y + i * 26
            valor = float(item["total"])
            pct = valor / total * 100
            canvas.create_rectangle(legenda_x, y, legenda_x + 10, y + 10,
                                    fill=cores[i % len(cores)], outline="")
            canvas.create_text(legenda_x + 16, y - 2,
                               text=self._abreviar(item["tipo_codigo"], 16),
                               anchor="nw", fill=TEXTO,
                               font=("Helvetica", 8, "bold"))
            canvas.create_text(legenda_x + 16, y + 11,
                               text=f"{pct:.1f}% - {formatar_moeda(valor)}",
                               anchor="nw", fill="#64748b",
                               font=("Helvetica", 8))

    def _desenhar_top_projetos(self, canvas, dados):
        self._preparar_canvas_grafico(canvas, "Top projetos por gasto")
        largura, altura = self._dimensoes_canvas(canvas)
        dados = sorted(
            [d for d in dados if d["total_pago_ano"] > 0],
            key=lambda d: d["total_pago_ano"],
            reverse=True
        )[:5]
        if not dados:
            self._texto_sem_dados(canvas)
            return

        margem_esq, margem_dir = 118, 20
        topo = 52
        linha_h = max(24, min(32, (altura - topo - 20) / max(len(dados), 1)))
        max_total = max(float(d["total_pago_ano"]) for d in dados) or 1
        area_largura = largura - margem_esq - margem_dir

        for i, item in enumerate(dados):
            y = topo + i * linha_h
            total = float(item["total_pago_ano"])
            barra = max(4, area_largura * total / max_total)
            canvas.create_text(
                margem_esq - 8, y + 8,
                text=self._abreviar(item["titulo_acao"], 20),
                anchor="e", fill=TEXTO, font=("Helvetica", 8)
            )
            canvas.create_rectangle(margem_esq, y, margem_esq + barra, y + 16,
                                    fill=VERDE_MEDIO if i else VERDE_ESCURO,
                                    outline="")
            canvas.create_text(
                min(margem_esq + barra + 6, largura - margem_dir),
                y + 8,
                text=formatar_moeda(total),
                anchor="w" if margem_esq + barra + 76 < largura else "e",
                fill=TEXTO, font=("Helvetica", 8, "bold")
            )

    def _build_secao_projecao(self):
        frame_ext = tk.Frame(self.inner, bg=BG, padx=20, pady=8)
        frame_ext.pack(fill="both", expand=True)

        self.lf_projecao = tk.LabelFrame(
            frame_ext,
            text="Projeção de Saldo — Vigência Restante",
            bg=BG, fg=VERDE_ESCURO,
            font=("Helvetica", 11, "bold"),
            pady=10, padx=14
        )
        self.lf_projecao.pack(fill="both", expand=True)

        # Estilo
        style = ttk.Style()
        style.configure("Proj.Treeview",
                        background=BRANCO,
                        fieldbackground=BRANCO,
                        foreground=TEXTO,
                        rowheight=26,
                        font=("Helvetica", 10))
        style.configure("Proj.Treeview.Heading",
                        background=VERDE_CLARO,
                        foreground=TEXTO,
                        font=("Helvetica", 10, "bold"),
                        relief="flat")
        style.map("Proj.Treeview.Heading",
                  background=[("active", "#d7edd9")],
                  foreground=[("active", TEXTO)])
        style.map("Proj.Treeview",
                  background=[("selected", VERDE_MEDIO)],
                  foreground=[("selected", BRANCO)])

        frame_tv = tk.Frame(self.lf_projecao, bg=BG)
        frame_tv.pack(fill="both", expand=True)

        colunas = ("mes", "gasto_est", "saldo_apos", "situacao")
        self.tree_proj = ttk.Treeview(
            frame_tv,
            columns=colunas,
            show="headings",
            height=15,
            style="Proj.Treeview"
        )
        self.tree_proj.heading("mes",        text="Mês")
        self.tree_proj.heading("gasto_est",  text="Gasto Estimado")
        self.tree_proj.heading("saldo_apos", text="Saldo Após o Mês")
        self.tree_proj.heading("situacao",   text="Situação")

        self.tree_proj.column("mes",        width=120, anchor="w")
        self.tree_proj.column("gasto_est",  width=150, anchor="center")
        self.tree_proj.column("saldo_apos", width=160, anchor="center")
        self.tree_proj.column("situacao",   width=90,  anchor="center")

        # Tags de situação
        self.tree_proj.tag_configure("ok",      foreground="#16a34a", background=BRANCO)
        self.tree_proj.tag_configure("ok_par",  foreground="#16a34a", background="#f0f7f1")
        self.tree_proj.tag_configure("alerta",      foreground=AMARELO, background=BRANCO)
        self.tree_proj.tag_configure("alerta_par",  foreground=AMARELO, background="#f0f7f1")
        self.tree_proj.tag_configure("perigo",      foreground=VERMELHO, background="#fef2f2")
        self.tree_proj.tag_configure("perigo_par",  foreground=VERMELHO, background="#fef2f2")

        sb = ttk.Scrollbar(frame_tv, orient="vertical",
                           command=self.tree_proj.yview)
        self.tree_proj.configure(yscrollcommand=sb.set)
        self.tree_proj.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")

    # ── Seção 3: Gasto por projeto ────────────────────────────────────────

    def _build_secao_projetos(self):
        frame_ext = tk.Frame(self.inner, bg=BG, padx=20, pady=8)
        frame_ext.pack(fill="both", expand=True)

        self.lf_projetos = tk.LabelFrame(
            frame_ext,
            text="Distribuição por Projeto",
            bg=BG, fg=VERDE_ESCURO,
            font=("Helvetica", 11, "bold"),
            pady=10, padx=14
        )
        self.lf_projetos.pack(fill="both", expand=True)

        # Barra de botões
        frame_btns = tk.Frame(self.lf_projetos, bg=BG)
        frame_btns.pack(fill="x", pady=(0, 8))

        tk.Button(
            frame_btns, text="Exportar Excel",
            command=self._exportar_projetos,
            bg=VERDE_MEDIO, fg=BRANCO,
            font=("Helvetica", 10, "bold"),
            bd=0, padx=14, pady=6, cursor="hand2", relief="flat"
        ).pack(side="right")

        # Estilo
        style = ttk.Style()
        style.configure("Proj2.Treeview",
                        background=BRANCO,
                        fieldbackground=BRANCO,
                        foreground=TEXTO,
                        rowheight=26,
                        font=("Helvetica", 10))
        style.configure("Proj2.Treeview.Heading",
                        background=VERDE_CLARO,
                        foreground=TEXTO,
                        font=("Helvetica", 10, "bold"),
                        relief="flat")
        style.map("Proj2.Treeview.Heading",
                  background=[("active", "#d7edd9")],
                  foreground=[("active", TEXTO)])
        style.map("Proj2.Treeview",
                  background=[("selected", VERDE_MEDIO)],
                  foreground=[("selected", BRANCO)])

        frame_tv = tk.Frame(self.lf_projetos, bg=BG)
        frame_tv.pack(fill="both", expand=True)

        colunas = ("campus", "projeto", "coord", "ativos", "total_pago")
        self.tree_proj2 = ttk.Treeview(
            frame_tv,
            columns=colunas,
            show="headings",
            height=10,
            style="Proj2.Treeview"
        )
        self.tree_proj2.heading("campus",     text="Campus")
        self.tree_proj2.heading("projeto",    text="Projeto")
        self.tree_proj2.heading("coord",      text="Coordenador")
        self.tree_proj2.heading("ativos",     text="Bolsistas Ativos")
        self.tree_proj2.heading("total_pago", text="Total Pago no Ano")

        self.tree_proj2.column("campus",     width=120, anchor="w")
        self.tree_proj2.column("projeto",    width=280, anchor="w")
        self.tree_proj2.column("coord",      width=160, anchor="w")
        self.tree_proj2.column("ativos",     width=110, anchor="center")
        self.tree_proj2.column("total_pago", width=140, anchor="center")

        self.tree_proj2.tag_configure("par",   background="#f0f7f1")
        self.tree_proj2.tag_configure("impar", background=BRANCO)

        sb = ttk.Scrollbar(frame_tv, orient="vertical",
                           command=self.tree_proj2.yview)
        self.tree_proj2.configure(yscrollcommand=sb.set)
        self.tree_proj2.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")

    # ── Atualização de dados ──────────────────────────────────────────────

    def _carregar_combo_orcamentos(self):
        self._orcamentos_map = {}
        opcoes = []
        for orc in self.db.listar_orcamentos():
            label = self._label_orcamento(orc)
            self._orcamentos_map[label] = orc["id"]
            opcoes.append(label)
        self.cmb_orcamento["values"] = opcoes
        ativo = self.db.get_orcamento_ativo()
        if ativo:
            self.cmb_orcamento.set(self._label_orcamento(ativo))
        elif opcoes:
            self.cmb_orcamento.current(0)

    def _orcamento_selecionado(self):
        label = self.cmb_orcamento.get()
        oid = self._orcamentos_map.get(label)
        return self.db.buscar_orcamento(oid) if oid else None

    def _label_orcamento(self, orc):
        return (
            f"{orc['nome']} "
            f"({nome_mes(orc['mes_inicio'])}/{orc['ano_inicio']} a "
            f"{nome_mes(orc['mes_fim'])}/{orc['ano_fim']})"
        )

    def _proximo_mes_ano(self, mes, ano):
        return (1, ano + 1) if mes == 12 else (mes + 1, ano)

    def _projetar_saldo_periodo(self, saldo_atual, gasto_mensal, mes_inicio, ano_inicio, mes_fim, ano_fim):
        resultado = []
        saldo = saldo_atual
        mes, ano = mes_inicio, ano_inicio
        while (ano, mes) <= (ano_fim, mes_fim):
            saldo -= gasto_mensal
            resultado.append({
                "mes": mes,
                "ano": ano,
                "nome_mes": f"{nome_mes(mes)}/{ano}",
                "gasto_estimado": gasto_mensal,
                "saldo_apos": saldo,
            })
            mes, ano = self._proximo_mes_ano(mes, ano)
        return resultado

    def _atualizar(self):
        orcamento = self._orcamento_selecionado()
        if not orcamento:
            return

        # Atualiza título do LabelFrame de projetos
        self.lf_projetos.configure(
            text=f"Distribuição por Projeto — {orcamento['nome']}"
        )

        self._atualizar_cards(orcamento)
        self._atualizar_graficos(orcamento)
        self._atualizar_projecao(orcamento)
        self._atualizar_projetos(orcamento)

    # ── Cards ─────────────────────────────────────────────────────────────

    def _atualizar_cards(self, orcamento):
        valor_orc   = orcamento["valor"]
        pago        = self.db.total_pago_periodo(
            orcamento["mes_inicio"], orcamento["ano_inicio"],
            orcamento["mes_fim"], orcamento["ano_fim"]
        )
        saldo       = valor_orc - pago
        estimado    = self.db.gasto_mensal_estimado()
        ativos      = self.db.total_bolsistas_ativos()

        self._refs_cards["orcamento"].configure(text=formatar_moeda(valor_orc))
        self._refs_cards["pago"].configure(text=formatar_moeda(pago))
        self._refs_cards["estimado"].configure(text=formatar_moeda(estimado))
        self._refs_cards["ativos"].configure(text=str(ativos))

        # Saldo: cor vermelha se negativo
        cor_saldo = VERMELHO if saldo < 0 else VERDE_MEDIO
        self._refs_cards["saldo"].configure(
            text=formatar_moeda(saldo),
            fg=cor_saldo
        )

    # ── Projeção ──────────────────────────────────────────────────────────

    def _atualizar_projecao(self, orcamento):
        for item in self.tree_proj.get_children():
            self.tree_proj.delete(item)

        pago = self.db.total_pago_periodo(
            orcamento["mes_inicio"], orcamento["ano_inicio"],
            orcamento["mes_fim"], orcamento["ano_fim"]
        )
        saldo = orcamento["valor"] - pago
        estimado = self.db.gasto_mensal_estimado()

        proximo_mes, proximo_ano = self._proximo_mes(orcamento)

        if (proximo_ano, proximo_mes) > (orcamento["ano_fim"], orcamento["mes_fim"]):
            self.tree_proj.insert("", "end",
                                  values=("Vigência encerrada", "—", "—", "—"),
                                  tags=("ok",))
            return

        projecoes = self._projetar_saldo_periodo(
            saldo, estimado, proximo_mes, proximo_ano,
            orcamento["mes_fim"], orcamento["ano_fim"]
        )

        for i, p in enumerate(projecoes):
            par = i % 2 == 0

            gasto_fmt  = formatar_moeda(p["gasto_estimado"])
            saldo_fmt  = formatar_moeda(p["saldo_apos"])
            saldo_apos = p["saldo_apos"]

            if saldo_apos < 0:
                situacao = "✗ NEGATIVO"
                tag = "perigo_par" if par else "perigo"
            elif estimado > 0 and saldo_apos < estimado:
                situacao = "⚠ ATENÇÃO"
                tag = "alerta_par" if par else "alerta"
            else:
                situacao = "✓ OK"
                tag = "ok_par" if par else "ok"

            self.tree_proj.insert(
                "", "end",
                values=(p["nome_mes"], gasto_fmt, saldo_fmt, situacao),
                tags=(tag,)
            )

    def _proximo_mes(self, orcamento):
        """
        Retorna o próximo mês/ano a ser projetado dentro da vigência.
        """
        folhas = self.db.listar_folhas_periodo(
            orcamento["mes_inicio"], orcamento["ano_inicio"],
            orcamento["mes_fim"], orcamento["ano_fim"]
        )
        finalizadas = [f for f in folhas if f["status"] == "finalizada"]
        if finalizadas:
            ultima = max(finalizadas, key=lambda f: (f["ano"], f["mes"]))
            return self._proximo_mes_ano(ultima["mes"], ultima["ano"])

        hoje = date.today()
        if (hoje.year, hoje.month) < (orcamento["ano_inicio"], orcamento["mes_inicio"]):
            return orcamento["mes_inicio"], orcamento["ano_inicio"]
        if (hoje.year, hoje.month) > (orcamento["ano_fim"], orcamento["mes_fim"]):
            return orcamento["mes_fim"], orcamento["ano_fim"]
        return hoje.month, hoje.year

    # ── Projetos ──────────────────────────────────────────────────────────

    def _atualizar_projetos(self, orcamento):
        for item in self.tree_proj2.get_children():
            self.tree_proj2.delete(item)

        dados = self.db.gasto_por_projeto_periodo(
            orcamento["mes_inicio"], orcamento["ano_inicio"],
            orcamento["mes_fim"], orcamento["ano_fim"]
        )
        self._dados_projetos = list(dados)   # cache para exportação

        for i, p in enumerate(self._dados_projetos):
            total_fmt = formatar_moeda(p["total_pago_ano"])
            tag = "par" if i % 2 == 0 else "impar"
            self.tree_proj2.insert(
                "", "end",
                values=(
                    p["campus"] or "",
                    p["titulo_acao"] or "",
                    p["nome_coordenador"] or "",
                    p["bolsistas_ativos"],
                    total_fmt,
                ),
                tags=(tag,)
            )

    # ── Exportar ──────────────────────────────────────────────────────────

    def _exportar_projetos(self):
        if not EXPORTAR_OK:
            messagebox.showerror(
                "Módulo ausente",
                "O módulo 'exportar' não foi encontrado."
            )
            return
        if not OPENPYXL_OK:
            messagebox.showerror(
                "Dependência ausente",
                "O pacote 'openpyxl' não está instalado.\n"
                "Execute: pip install openpyxl"
            )
            return
        if not self._dados_projetos:
            messagebox.showinfo("Sem dados", "Não há dados de projetos para exportar.")
            return

        orcamento = self._orcamento_selecionado()
        ano = orcamento["nome"] if orcamento else ano_atual()

        try:
            caminho = exportar.exportar_relatorio_projetos(self._dados_projetos, ano)
            messagebox.showinfo(
                "Exportação concluída",
                f"Arquivo salvo em:\n{caminho}"
            )
            # Tenta abrir o arquivo no Explorer/aplicativo padrão
            import os
            os.startfile(caminho)
        except Exception as exc:
            messagebox.showerror(
                "Erro na exportação",
                f"Não foi possível exportar o relatório:\n{exc}"
            )
