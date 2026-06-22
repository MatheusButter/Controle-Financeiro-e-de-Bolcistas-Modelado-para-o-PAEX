import calendar
import os
import re
from dataclasses import dataclass
from datetime import date


MESES_ARQUIVO = {
    "JAN": 1,
    "FEV": 2,
    "MAR": 3,
    "ABR": 4,
    "MAI": 5,
    "JUN": 6,
    "JUL": 7,
    "AGO": 8,
    "SET": 9,
    "OUT": 10,
    "NOV": 11,
    "DEZ": 12,
}


@dataclass
class RegistroPagamento:
    campus: str
    identificacao_pt: str
    nome: str
    cpf: str
    agencia: str
    conta: str
    banco: str
    operacao: str
    tipo_codigo: str
    valor_pago: float


def importar_folha_docx(db, caminho, substituir=False, finalizar=True, atualizar_status=False):
    mes, ano, registros = extrair_folha_docx(caminho)
    if not registros:
        raise ValueError("Nenhum bolsista pago foi encontrado no arquivo.")

    folha_existente = db.buscar_folha_por_mes_ano(mes, ano)
    if folha_existente and db.listar_itens_folha(folha_existente["id"]) and not substituir:
        raise ValueError(
            f"Ja existe uma folha com itens para {mes:02d}/{ano}. "
            "Confirme a substituicao antes de importar novamente."
        )

    folha = db.buscar_ou_criar_folha(mes, ano)
    folha_id = folha["id"]
    primeira_folha_com_itens = not _existe_outra_folha_com_itens(db, folha_id)
    dias_mes = calendar.monthrange(ano, mes)[1]
    data_inicio = f"{ano:04d}-{mes:02d}-01"

    criados = 0
    reaproveitados = 0
    vinculados_projeto = 0
    ids_importados = set()
    ids_proporcionais = set()
    itens = []

    for registro in registros:
        tipo = db.buscar_tipo_bolsa_por_codigo(registro.tipo_codigo) if registro.tipo_codigo else None
        projeto = db.buscar_projeto_por_plano_trabalho(registro.identificacao_pt)
        projeto_id = projeto["id"] if projeto else None
        bolsista = db.buscar_bolsista_por_cpf(registro.cpf) if registro.cpf else None
        if not bolsista:
            bolsista = db.buscar_bolsista_por_nome(registro.nome)

        if bolsista:
            bolsista_id = bolsista["id"]
            reaproveitados += 1
            if projeto_id and bolsista.get("projeto_id") != projeto_id:
                db.vincular_bolsista_projeto(bolsista_id, projeto_id, registro.identificacao_pt)
                vinculados_projeto += 1
        else:
            bolsista_id = db.criar_bolsista_minimo(
                nome=registro.nome,
                cpf=registro.cpf,
                banco=registro.banco,
                agencia=registro.agencia,
                conta=registro.conta,
                operacao=registro.operacao,
                identificacao_pt=registro.identificacao_pt,
                projeto_id=projeto_id,
                tipo_bolsa_id=tipo["id"] if tipo else None,
                data_inicio=data_inicio,
            )
            criados += 1
            if projeto_id:
                vinculados_projeto += 1

        ids_importados.add(bolsista_id)
        if tipo and tipo["valor"] and 0 < registro.valor_pago < (float(tipo["valor"]) - 0.01):
            ids_proporcionais.add(bolsista_id)

        itens.append((
            folha_id,
            bolsista_id,
            dias_mes,
            dias_mes,
            registro.valor_pago,
            registro.valor_pago,
            "Importado de DOCX",
        ))

    db.salvar_itens_folha(folha_id, itens)
    if finalizar:
        db.finalizar_folha(folha_id)

    status_resultado = {
        "ativados": 0,
        "inativados_ausentes": 0,
        "inativados_proporcionais": 0,
        "data_desligamento": "",
        "primeira_folha_status": False,
    }
    if atualizar_status:
        status_resultado = atualizar_status_bolsistas_folha(
            db, mes, ano, ids_importados, ids_proporcionais,
            primeira_folha=primeira_folha_com_itens
        )

    total = sum(r.valor_pago for r in registros)
    return {
        "folha_id": folha_id,
        "mes": mes,
        "ano": ano,
        "qtd": len(registros),
        "total": total,
        "criados": criados,
        "reaproveitados": reaproveitados,
        "vinculados_projeto": vinculados_projeto,
        **status_resultado,
    }


def atualizar_status_bolsistas_folha(
    db, mes, ano, ids_importados, ids_proporcionais=None, primeira_folha=False
):
    ids_importados = set(ids_importados or [])
    ids_proporcionais = set(ids_proporcionais or [])

    if primeira_folha:
        for bid in ids_importados:
            db.definir_status_bolsista(bid, True)
        return {
            "ativados": len(ids_importados),
            "inativados_ausentes": 0,
            "inativados_proporcionais": 0,
            "data_desligamento": "",
            "primeira_folha_status": True,
        }

    data_saida = _data_saida_aproximada(mes, ano)

    ativados = 0
    for bid in ids_importados - ids_proporcionais:
        db.definir_status_bolsista(bid, True)
        ativados += 1

    folha_anterior = db.ultima_folha_antes(mes, ano)
    ids_anteriores = set()
    if folha_anterior:
        ids_anteriores = db.bolsistas_ids_pagos_em_folha(folha_anterior["id"])

    ids_ausentes = ids_anteriores - ids_importados
    for bid in ids_ausentes:
        db.definir_status_bolsista(bid, False, data_saida)

    for bid in ids_proporcionais:
        db.definir_status_bolsista(bid, False, data_saida)

    return {
        "ativados": ativados,
        "inativados_ausentes": len(ids_ausentes),
        "inativados_proporcionais": len(ids_proporcionais),
        "data_desligamento": data_saida,
        "primeira_folha_status": False,
    }


def _existe_outra_folha_com_itens(db, folha_id_atual):
    for folha in db.listar_folhas():
        if folha["id"] != folha_id_atual and folha.get("qtd_bolsistas", 0) > 0:
            return True
    return False


def _data_saida_aproximada(mes, ano):
    if mes == 1:
        mes_saida = 12
        ano_saida = ano - 1
    else:
        mes_saida = mes - 1
        ano_saida = ano
    return date(ano_saida, mes_saida, 20).isoformat()


def extrair_folha_docx(caminho):
    try:
        from docx import Document
    except ImportError as exc:
        raise ImportError(
            "Biblioteca python-docx nao encontrada. Execute instalar.bat para instalar."
        ) from exc

    doc = Document(caminho)
    textos = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
    mes, ano = _extrair_mes_ano(textos, caminho)

    registros = []
    for table in doc.tables:
        linhas = [[_limpar(c.text) for c in row.cells] for row in table.rows]
        if not linhas:
            continue

        header_idx, mapa = _mapear_cabecalho(linhas)
        if header_idx is None:
            continue

        for row in linhas[header_idx + 1:]:
            registro = _registro_da_linha(row, mapa)
            if registro:
                registros.append(registro)

    return mes, ano, registros


def _extrair_mes_ano(textos, caminho):
    combinado = "\n".join(textos)
    match = re.search(
        r"refer[eê]ncia\s+do\s+pagamento\s*:\s*(\d{1,2})\s*/\s*(\d{4})",
        combinado,
        re.IGNORECASE,
    )
    if not match:
        datas = re.findall(r"(\d{1,2})\s*/\s*(\d{4})", combinado)
        match = datas[-1] if datas else None
    if match:
        mes = int(match.group(1) if hasattr(match, "group") else match[0])
        ano = int(match.group(2) if hasattr(match, "group") else match[1])
        if 1 <= mes <= 12:
            return mes, ano

    nome = os.path.basename(caminho).upper()
    for abreviado, mes in MESES_ARQUIVO.items():
        if abreviado in nome:
            ano_match = re.search(r"(\d{2,4})", nome)
            if ano_match:
                ano_txt = ano_match.group(1)
                ano = int(ano_txt)
                if ano < 100:
                    ano += 2000
                return mes, ano

    raise ValueError("Nao foi possivel identificar o mes/ano da folha.")


def _mapear_cabecalho(linhas):
    aliases = {
        "campus": ("unidade",),
        "identificacao_pt": ("identificacao", "plano de trabalho"),
        "nome": ("nome completo", "bolsista"),
        "cpf": ("cpf",),
        "agencia": ("agencia",),
        "conta": ("conta",),
        "banco": ("banco",),
        "operacao": ("operacao",),
        "tipo_codigo": ("tipo de bolsa",),
        "valor_pago": ("valor", "pago"),
    }

    for idx, row in enumerate(linhas[:10]):
        normalizadas = [_normalizar(c) for c in row]
        mapa = {}
        for campo, termos in aliases.items():
            for col, texto in enumerate(normalizadas):
                if all(termo in texto for termo in termos):
                    mapa[campo] = col
                    break
        if {"nome", "cpf", "valor_pago"}.issubset(mapa):
            return idx, mapa
    return None, {}


def _registro_da_linha(row, mapa):
    nome = _pegar(row, mapa, "nome")
    cpf = _pegar(row, mapa, "cpf")
    valor = _parse_valor(_pegar(row, mapa, "valor_pago"))
    if not nome or nome.upper().startswith("TOTAL") or valor <= 0:
        return None

    return RegistroPagamento(
        campus=_pegar(row, mapa, "campus"),
        identificacao_pt=_pegar(row, mapa, "identificacao_pt"),
        nome=nome,
        cpf=cpf,
        agencia=_pegar(row, mapa, "agencia"),
        conta=_pegar(row, mapa, "conta"),
        banco=_pegar(row, mapa, "banco"),
        operacao=_pegar(row, mapa, "operacao"),
        tipo_codigo=_pegar(row, mapa, "tipo_codigo").upper(),
        valor_pago=valor,
    )


def _parse_valor(texto):
    texto = _limpar(texto).replace("R$", "").replace(" ", "")
    if not texto:
        return 0.0
    texto = re.sub(r"[^0-9,.-]", "", texto)
    if "," in texto:
        texto = texto.replace(".", "").replace(",", ".")
    try:
        return round(float(texto), 2)
    except ValueError:
        return 0.0


def _pegar(row, mapa, campo):
    col = mapa.get(campo)
    if col is None or col >= len(row):
        return ""
    return _limpar(row[col])


def _limpar(texto):
    return " ".join(str(texto or "").replace("\xa0", " ").split()).strip()


def _normalizar(texto):
    import unicodedata

    texto = unicodedata.normalize("NFKD", _limpar(texto).lower())
    return "".join(ch for ch in texto if not unicodedata.combining(ch))
