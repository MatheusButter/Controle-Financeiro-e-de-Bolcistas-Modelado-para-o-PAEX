import calendar
from datetime import date, datetime

MESES = [
    "Janeiro", "Fevereiro", "Março", "Abril", "Maio", "Junho",
    "Julho", "Agosto", "Setembro", "Outubro", "Novembro", "Dezembro"
]

MESES_CURTO = [
    "Jan", "Fev", "Mar", "Abr", "Mai", "Jun",
    "Jul", "Ago", "Set", "Out", "Nov", "Dez"
]


def nome_mes(mes: int) -> str:
    return MESES[mes - 1] if 1 <= mes <= 12 else str(mes)


def nome_mes_curto(mes: int) -> str:
    return MESES_CURTO[mes - 1] if 1 <= mes <= 12 else str(mes)


def formatar_moeda(valor: float) -> str:
    return f"R$ {valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def parse_data(texto: str):
    texto = str(texto or "").strip()
    if not texto:
        return None

    for formato in ("%d/%m/%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(texto, formato).date()
        except ValueError:
            pass
    return None


def data_para_banco(texto: str) -> str:
    data = parse_data(texto)
    return data.isoformat() if data else ""


def formatar_data(texto: str) -> str:
    data = parse_data(texto)
    return data.strftime("%d/%m/%Y") if data else (str(texto) if texto else "")


def formatar_data_hora(texto: str) -> str:
    texto = str(texto or "").strip()
    if not texto:
        return ""

    data_part = texto.split()[0].split("T")[0]
    hora_part = ""
    if " " in texto:
        hora_part = texto.split(" ", 1)[1][:5]
    elif "T" in texto:
        hora_part = texto.split("T", 1)[1][:5]

    data_fmt = formatar_data(data_part)
    return f"{data_fmt} {hora_part}".strip() if data_fmt else texto


def calcular_dias_trabalhados(data_inicio_str: str, data_desligamento_str: str,
                               mes: int, ano: int) -> tuple[int, int]:
    """Retorna (dias_trabalhados, dias_no_mes)."""
    dias_mes = calendar.monthrange(ano, mes)[1]
    primeiro = date(ano, mes, 1)
    ultimo = date(ano, mes, dias_mes)

    inicio = parse_data(data_inicio_str)
    if not inicio:
        return 0, dias_mes

    if data_desligamento_str and data_desligamento_str.strip():
        fim = parse_data(data_desligamento_str) or ultimo
    else:
        fim = ultimo

    inicio_ef = max(inicio, primeiro)
    fim_ef = min(fim, ultimo)

    if inicio_ef > fim_ef:
        return 0, dias_mes

    return (fim_ef - inicio_ef).days + 1, dias_mes


def calcular_valor(valor_bolsa: float, dias_trabalhados: int, dias_mes: int) -> float:
    if dias_mes == 0:
        return 0.0
    return round((valor_bolsa * dias_trabalhados) / dias_mes, 2)


def projetar_saldo(saldo_atual: float, gasto_mensal: float, mes_inicio: int, ano: int) -> list:
    """
    Retorna lista de dicts com projeção de saldo para os meses restantes do ano.
    mes_inicio: próximo mês ainda não processado.
    """
    resultado = []
    saldo = saldo_atual
    mes = mes_inicio
    while mes <= 12:
        saldo -= gasto_mensal
        resultado.append({
            "mes": mes,
            "ano": ano,
            "nome_mes": nome_mes(mes),
            "gasto_estimado": gasto_mensal,
            "saldo_apos": saldo,
            "negativo": saldo < 0,
        })
        mes += 1
    return resultado


def ano_atual() -> int:
    return date.today().year


def mes_atual() -> int:
    return date.today().month


def hoje_iso() -> str:
    return date.today().isoformat()


def hoje_formatado() -> str:
    return date.today().strftime("%d/%m/%Y")


def validar_data(texto: str) -> bool:
    return parse_data(texto) is not None
