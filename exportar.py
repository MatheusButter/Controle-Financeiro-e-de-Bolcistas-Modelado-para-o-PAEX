import os
from datetime import datetime

try:
    import openpyxl
    from openpyxl.styles import (Font, PatternFill, Alignment,
                                  Border, Side, GradientFill)
    from openpyxl.utils import get_column_letter
    OPENPYXL_OK = True
except ImportError:
    OPENPYXL_OK = False

from utils import nome_mes, formatar_moeda

PASTA_EXPORT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "exportacoes")

VERDE_ESCURO  = "1B6B2F"
VERDE_MEDIO   = "2f9e41"
VERDE_CLARO   = "e8f5e9"
BRANCO        = "FFFFFF"
CINZA_CLARO   = "F5F7F5"
AMARELO       = "FFF3CD"
TEXTO_ESCURO  = "1a2e1a"


def _check_openpyxl():
    if not OPENPYXL_OK:
        raise ImportError(
            "openpyxl não instalado.\nExecute instalar.bat ou: pip install openpyxl"
        )


def _thin_border():
    thin = Side(style="thin", color="CBD5E1")
    return Border(left=thin, right=thin, top=thin, bottom=thin)


def _header_font():
    return Font(name="Calibri", bold=True, color=BRANCO, size=10)


def _header_fill():
    return PatternFill("solid", fgColor=VERDE_ESCURO)


def _subheader_fill():
    return PatternFill("solid", fgColor=VERDE_CLARO)


def exportar_folha_excel(folha, itens, caminho=None):
    """Gera Excel da folha de pagamento no formato oficial PAEX/IFES."""
    _check_openpyxl()

    wb = openpyxl.Workbook()

    # ── Aba 1: Folha oficial ──────────────────────────────────────────────────
    ws = wb.active
    ws.title = "Folha de Pagamento"

    mes_nome = nome_mes(folha["mes"])
    mes_ano_str = f"{folha['mes']:02d}/{folha['ano']}"
    borda = _thin_border()

    # Linha 1 – título principal
    ws.merge_cells("A1:J1")
    ws["A1"] = "Folha de Pagamento de Bolsa de Extensão"
    ws["A1"].font = Font(name="Calibri", bold=True, size=14, color=BRANCO)
    ws["A1"].fill = PatternFill("solid", fgColor=VERDE_ESCURO)
    ws["A1"].alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[1].height = 32

    # Linha 2 – subtítulo
    ws.merge_cells("A2:J2")
    ws["A2"] = "Anexo do Ofício – Edital Paex/Proex n.o 02/2024"
    ws["A2"].font = Font(name="Calibri", bold=False, size=11, color=TEXTO_ESCURO)
    ws["A2"].fill = PatternFill("solid", fgColor=VERDE_CLARO)
    ws["A2"].alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[2].height = 22

    # Linha 3 – referência do mês
    ws.merge_cells("A3:J3")
    ws["A3"] = f"Mês/Ano de referência do pagamento: {mes_ano_str}"
    ws["A3"].font = Font(name="Calibri", bold=True, size=11, color=TEXTO_ESCURO)
    ws["A3"].fill = PatternFill("solid", fgColor=VERDE_CLARO)
    ws["A3"].alignment = Alignment(horizontal="left", vertical="center")
    ws["A3"].border = borda
    ws.row_dimensions[3].height = 20

    # Linha 4 – cabeçalhos da tabela
    colunas = [
        ("Unidade do Ifes", 20),
        ("Identificação do\nPlano de Trabalho", 22),
        ("Nome completo do bolsista", 30),
        ("CPF do bolsista", 16),
        ("Número da Agência", 16),
        ("Número da Conta", 20),
        ("Número do banco", 22),
        ("Operação", 12),
        ("Tipo de Bolsa", 12),
        ("Valor a ser pago\nref. a " + mes_nome[:3] + f"/{str(folha['ano'])[2:]}", 16),
    ]

    for col_idx, (titulo, largura) in enumerate(colunas, 1):
        cell = ws.cell(row=4, column=col_idx, value=titulo)
        cell.font = _header_font()
        cell.fill = _header_fill()
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = borda
        ws.column_dimensions[get_column_letter(col_idx)].width = largura
    ws.row_dimensions[4].height = 36

    # Dados
    fill_par = PatternFill("solid", fgColor=CINZA_CLARO)
    fill_impar = PatternFill("solid", fgColor=BRANCO)
    total = 0.0

    for i, item in enumerate(itens):
        row = i + 5
        fill = fill_par if i % 2 == 0 else fill_impar

        valores = [
            item["campus"] or "",
            item["identificacao_pt"] or "",
            item["nome"] or "",
            item["cpf"] or "",
            item["agencia"] or "",
            item["conta"] or "",
            item["banco"] or "",
            item["operacao"] or "",
            item["tipo_codigo"] or "",
            item["valor_pago"],
        ]

        for j, val in enumerate(valores, 1):
            cell = ws.cell(row=row, column=j, value=val)
            cell.font = Font(name="Calibri", size=10)
            cell.fill = fill
            cell.border = borda
            is_valor = j == 10
            is_texto = j in (1, 2, 3, 4, 7)
            cell.alignment = Alignment(
                horizontal="left" if is_texto else "center",
                vertical="center"
            )
            if is_valor:
                cell.number_format = '#,##0.00'

        total += item["valor_pago"]
        ws.row_dimensions[row].height = 20

    # Linha de total
    total_row = len(itens) + 5
    ws.merge_cells(f"A{total_row}:I{total_row}")
    tc = ws.cell(row=total_row, column=1, value="TOTAL")
    tc.font = Font(name="Calibri", bold=True, size=11, color=BRANCO)
    tc.fill = PatternFill("solid", fgColor=VERDE_ESCURO)
    tc.alignment = Alignment(horizontal="right", vertical="center")
    tc.border = borda

    tv = ws.cell(row=total_row, column=10, value=total)
    tv.font = Font(name="Calibri", bold=True, size=11, color=BRANCO)
    tv.fill = PatternFill("solid", fgColor=VERDE_ESCURO)
    tv.number_format = '#,##0.00'
    tv.alignment = Alignment(horizontal="center", vertical="center")
    tv.border = borda
    ws.row_dimensions[total_row].height = 26

    # Rodapé com instrução oficial
    rodape_row = total_row + 2
    ws.merge_cells(f"A{rodape_row}:J{rodape_row + 4}")
    rodape_text = (
        "Instruções para envio à Proex/Ifes: encaminhar a folha de pagamento em anexo a memorando eletrônico "
        "autenticado pelo gestor de extensão (DPPGE ou equivalente) para o setor REI – COORDENADORIA GERAL DE "
        "AÇÕES DE EXTENSÃO (11.02.37.14.03), via Protocolo Eletrônico (SIPAC) e também enviar cópia de ambos os "
        "documentos (memorando com solicitação de pagamento e respectiva folha de pagamento) por e-mail para o "
        "endereço cadastro.extensão@ifes.edu.br. Manter os formatos originais dos arquivos (.odt), bem como a formatação.\n"
        "(*) Siglas: EFC (curso FIC); EJ1 – Técnico concomitante/integrado ou EM/Fundamental; "
        "EJ2 – Técnico subsequente/especialização (EM concluído); ETG – Graduando; EXT-D – Extensionista graduado "
        "(pós-graduação lato e stricto sensu), conforme Resolução C.S. IFES No 44/2016 de 05/08/2016."
    )
    rc = ws.cell(row=rodape_row, column=1, value=rodape_text)
    rc.font = Font(name="Calibri", size=8, italic=True, color="555555")
    rc.alignment = Alignment(horizontal="left", vertical="top", wrap_text=True)
    for r in range(rodape_row, rodape_row + 5):
        ws.row_dimensions[r].height = 14

    ws.freeze_panes = "A5"

    # ── Aba 2: Por Projeto ────────────────────────────────────────────────────
    ws2 = wb.create_sheet("Por Projeto")
    ws2["A1"] = f"Resumo por Projeto — {mes_nome}/{folha['ano']}"
    ws2["A1"].font = Font(name="Calibri", bold=True, size=13, color=VERDE_ESCURO)
    ws2.merge_cells("A1:D1")
    ws2.row_dimensions[1].height = 26

    for col, (h, w) in enumerate(
        [("Campus", 20), ("Projeto/Ação", 40), ("Bolsistas", 12), ("Total Pago (R$)", 18)], 1
    ):
        c = ws2.cell(row=2, column=col, value=h)
        c.font = _header_font()
        c.fill = _header_fill()
        c.alignment = Alignment(horizontal="center", vertical="center")
        c.border = _thin_border()
        ws2.column_dimensions[get_column_letter(col)].width = w
    ws2.row_dimensions[2].height = 22

    projetos_agrupados = {}
    for item in itens:
        key = (item["campus"] or "Sem campus", item["nome_projeto"] or "Sem projeto")
        if key not in projetos_agrupados:
            projetos_agrupados[key] = {"qtd": 0, "total": 0.0}
        projetos_agrupados[key]["qtd"] += 1
        projetos_agrupados[key]["total"] += item["valor_pago"]

    for r, ((campus, proj), vals) in enumerate(sorted(projetos_agrupados.items()), 3):
        fill = fill_par if r % 2 == 0 else fill_impar
        for col, val in enumerate([campus, proj, vals["qtd"], vals["total"]], 1):
            c = ws2.cell(row=r, column=col, value=val)
            c.font = Font(name="Calibri", size=10)
            c.fill = fill
            c.border = _thin_border()
            c.alignment = Alignment(horizontal="center" if col > 2 else "left",
                                    vertical="center")
            if col == 4:
                c.number_format = '#,##0.00'
        ws2.row_dimensions[r].height = 20

    # ── Aba 3: Dados Pagamento (importação no sistema IFES) ───────────────────
    ws3 = wb.create_sheet("Dados Pagamento")
    ws3["A1"] = "Dados para importação no sistema de pagamento IFES"
    ws3["A1"].font = Font(name="Calibri", bold=True, size=12, color=VERDE_ESCURO)
    ws3.merge_cells("A1:G1")
    ws3.row_dimensions[1].height = 24

    headers3 = ["Nome", "CPF", "Banco", "Agência", "Conta", "Operação", "Valor"]
    for col, h in enumerate(headers3, 1):
        c = ws3.cell(row=2, column=col, value=h)
        c.font = _header_font()
        c.fill = _header_fill()
        c.alignment = Alignment(horizontal="center")
        c.border = _thin_border()
        ws3.column_dimensions[get_column_letter(col)].width = 22

    for r, item in enumerate(itens, 3):
        for col, val in enumerate([
            item["nome"], item["cpf"], item["banco"],
            item["agencia"], item["conta"], item["operacao"],
            item["valor_pago"]
        ], 1):
            c = ws3.cell(row=r, column=col, value=val)
            c.font = Font(name="Calibri", size=10)
            c.alignment = Alignment(horizontal="center" if col > 2 else "left")
            c.border = _thin_border()
            if col == 7:
                c.number_format = '0.00'
        ws3.row_dimensions[r].height = 20

    # Salvar
    os.makedirs(PASTA_EXPORT, exist_ok=True)
    if not caminho:
        nome_arq = f"Folha_{mes_nome}_{folha['ano']}.xlsx"
        caminho = os.path.join(PASTA_EXPORT, nome_arq)

    wb.save(caminho)
    return caminho


def exportar_relatorio_projetos(dados_projetos, ano):
    """Exporta relatório de gastos por projeto."""
    _check_openpyxl()

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Projetos"
    borda = _thin_border()

    ws.merge_cells("A1:G1")
    ws["A1"] = f"Relatório de Projetos PAEX IFES — {ano}"
    ws["A1"].font = Font(name="Calibri", bold=True, size=14, color=BRANCO)
    ws["A1"].fill = PatternFill("solid", fgColor=VERDE_ESCURO)
    ws["A1"].alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[1].height = 30

    headers = [
        ("Campus", 18), ("Projeto / Título da Ação", 40),
        ("Coordenador", 25), ("Bolsistas Ativos", 14),
        ("Total Pago no Ano (R$)", 20), ("Gasto Médio/Mês (R$)", 18),
    ]
    for col, (h, w) in enumerate(headers, 1):
        c = ws.cell(row=2, column=col, value=h)
        c.font = _header_font()
        c.fill = _header_fill()
        c.alignment = Alignment(horizontal="center", vertical="center")
        c.border = borda
        ws.column_dimensions[get_column_letter(col)].width = w
    ws.row_dimensions[2].height = 22

    fill_par = PatternFill("solid", fgColor=CINZA_CLARO)
    fill_impar = PatternFill("solid", fgColor=BRANCO)

    for i, p in enumerate(dados_projetos):
        row = i + 3
        fill = fill_par if i % 2 == 0 else fill_impar
        media = round(p["total_pago_ano"] / 12, 2)
        for col, val in enumerate([
            p["campus"], p["titulo_acao"], p["nome_coordenador"],
            p["bolsistas_ativos"], p["total_pago_ano"], media
        ], 1):
            c = ws.cell(row=row, column=col, value=val)
            c.font = Font(name="Calibri", size=10)
            c.fill = fill
            c.border = borda
            c.alignment = Alignment(horizontal="left" if col <= 3 else "center",
                                    vertical="center")
            if col in (5, 6):
                c.number_format = '#,##0.00'
        ws.row_dimensions[row].height = 20

    os.makedirs(PASTA_EXPORT, exist_ok=True)
    caminho = os.path.join(PASTA_EXPORT, f"Relatorio_Projetos_{ano}.xlsx")
    wb.save(caminho)
    return caminho
