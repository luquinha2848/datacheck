import re
import pandas as pd
from layouts.utils import normalizar_nome, similaridade, is_vazio
from layouts.mercadorias import CAMPOS_IGNORAR_HISTORY_IA

LAYOUT_MERCADORIA_SALDOS = [
    ('codigo', 'Código *', 'Texto', 20, True),
    ('tipo_localizacao', 'Tipo de Localização', 'Texto', 50, False),
    ('localizacao', 'Localização', 'Texto', 50, False),
    ('custo_medio', 'Custo Médio *', 'Numérico', 17, True),
    ('custo_medio_contabil', 'Custo Médio Contábil *', 'Numérico', 17, True),
    ('custo_ultima_compra', 'Custo Última Compra *', 'Numérico', 17, True),
    ('base_media_icms_st', 'Base Média ICMS ST', 'Numérico', 17, False),
    ('valor_medio_icms_st', 'Valor Médio ICMS ST', 'Numérico', 17, False),
    ('saldo', 'Saldo *', 'Numérico', 14, True),
    ('custo_contabil_ultima_compra', 'Custo Contábil Última Compra *', 'Numérico', 17, True),
]

def validar_campo_mercadorias_saldos(campo, valor):
    if isinstance(valor, str):
        valor_limpo = valor.strip()
    else:
        valor_limpo = valor
    layout_info = next((item for item in LAYOUT_MERCADORIA_SALDOS if item[0] == campo), None)
    if layout_info and layout_info[4] and (pd.isna(valor_limpo) or str(valor_limpo).strip() == ''):
        return False
    if not layout_info[4] and (pd.isna(valor_limpo) or str(valor_limpo).strip() == ''):
        return True
    max_len = layout_info[3] if layout_info and isinstance(layout_info[3], int) else float('inf')
    if campo == 'codigo':
        return isinstance(valor_limpo, str) and 1 <= len(str(valor_limpo)) <= max_len
    if campo in ['tipo_localizacao', 'localizacao']:
        return isinstance(valor_limpo, str) and len(str(valor_limpo)) <= max_len
    if campo in ['custo_medio', 'custo_medio_contabil', 'custo_ultima_compra', 'base_media_icms_st', 'valor_medio_icms_st', 'saldo', 'custo_contabil_ultima_compra']:
        try:
            float(str(valor_limpo).replace(',', '.'))
            return True
        except:
            return False
    return True

def auto_map_header_mercadorias_saldos(df, layout, keywords):
    auto_map = {}
    for campo, *_ in layout:
        melhor_col, melhor_score = None, 0
        for col in df.columns:
            col_norm = normalizar_nome(col)
            for key in keywords.get(campo, [campo]):
                key_norm = normalizar_nome(key)
                score = similaridade(col_norm, key_norm)
                if score > melhor_score and score >= 0.82:
                    melhor_col, melhor_score = col, score
        if melhor_col:
            auto_map[campo] = melhor_col
    return auto_map

def auto_map_by_data_mercadorias_saldos(df, layout, mapping_history):
    auto_map = {}
    for campo, *_ in layout:
        if campo in mapping_history and mapping_history[campo].get("amostras_validas"):
            campo_amostras = set(mapping_history[campo]["amostras_validas"])
            melhor_col, melhor_score = None, 0
            for col in df.columns:
                serie = df[col].dropna().astype(str)
                serie_validas = set([v for v in serie if validar_campo_mercadorias_saldos(campo, v)])
                if not serie_validas:
                    continue
                intersecao = campo_amostras.intersection(serie_validas)
                score = len(intersecao) / max(len(serie_validas), 1)
                if score > melhor_score and score >= 0.5:
                    melhor_col, melhor_score = col, score
            if melhor_col:
                auto_map[campo] = melhor_col
    return auto_map

def aprender_metadados_coluna_mercadorias_saldos(serie, campo_layout, old_samples=None):
    if campo_layout in CAMPOS_IGNORAR_HISTORY_IA:
        return old_samples or []
    valid_samples = set(s for s in (old_samples or []) if s != "")
    for val in pd.Series(serie.dropna().astype(str).unique()):
        if validar_campo_mercadorias_saldos(campo_layout, val) and val != "":
            valid_samples.add(val)
    return list(valid_samples)

def analisar_dados_mercadorias_saldos(df, layout, mapeamento):
    def is_numero_valido(valor):
        valor = str(valor).strip().replace(" ", "")
        regex = r'^[+-]?(\d+([.,]\d*)?|[.,]\d+)$'
        return bool(re.match(regex, valor))

    inconsistencias = {}
    stats = []
    total_linhas = len(df)
    linha_valida = [True] * total_linhas

    codigos_em_branco = []
    exemplos_codigo_em_branco = []
    codigos_duplicados = set()
    codigos_ultrapassa_tamanho = set()
    codigos_com_espaco = set()
    exemplos_codigo_duplicados = []
    exemplos_codigo_ultrapassa = []
    exemplos_codigo_espaco = []

    codigos_vistos = set()
    codigo_col = mapeamento.get('codigo')
    if codigo_col and codigo_col in df.columns:
        maxlen_codigo = [x[3] for x in layout if x[0] == 'codigo'][0]
        for idx, v in enumerate(df[codigo_col]):
            if is_vazio(v):
                codigos_em_branco.append("")
                if len(exemplos_codigo_em_branco) < 8:
                    exemplos_codigo_em_branco.append("")
                linha_valida[idx] = False
            else:
                valor = str(v).strip()
                if valor in codigos_vistos:
                    codigos_duplicados.add(valor)
                    if len(exemplos_codigo_duplicados) < 8:
                        exemplos_codigo_duplicados.append(valor)
                    linha_valida[idx] = False
                else:
                    codigos_vistos.add(valor)
                if ' ' in valor:
                    codigos_com_espaco.add(valor)
                    if len(exemplos_codigo_espaco) < 8:
                        exemplos_codigo_espaco.append(valor)
                if len(valor) > maxlen_codigo:
                    codigos_ultrapassa_tamanho.add(valor)
                    if len(exemplos_codigo_ultrapassa) < 8:
                        exemplos_codigo_ultrapassa.append(valor)
                    linha_valida[idx] = False

    if codigos_em_branco:
        inconsistencias['codigo_em_branco'] = {
            "label": "Código",
            "tipo": "em_branco",
            "mensagem": f"Em branco: {len(codigos_em_branco)} registro(s)",
            "amostra": []
        }
    if codigos_duplicados:
        inconsistencias['codigo_duplicado'] = {
            "label": "Código",
            "tipo": "duplicado",
            "mensagem": f"Duplicados: {len(codigos_duplicados)} registro(s)",
            "amostra": exemplos_codigo_duplicados
        }
    if codigos_ultrapassa_tamanho:
        inconsistencias['codigo_ultrapassa'] = {
            "label": "Código",
            "tipo": "ultrapassa_tamanho",
            "mensagem": f"Excede o limite de caracteres: {len(codigos_ultrapassa_tamanho)} registro(s)",
            "amostra": exemplos_codigo_ultrapassa
        }
    if codigos_com_espaco:
        inconsistencias['codigo_com_espaco'] = {
            "label": "Código",
            "tipo": "com_espaco",
            "mensagem": f"Possui espaço(s) indevido(s): {len(codigos_com_espaco)} registro(s)",
            "amostra": exemplos_codigo_espaco
        }

    texto_ultrapassa = {}
    negativos = {}
    nao_numericos = {}
    zerados = {}

    for campo, label, tipo, tamanho, obrigatorio in layout:
        col = mapeamento.get(campo)
        if obrigatorio and (not col or col not in df.columns):
            inconsistencias[campo] = {
                "label": label,
                "tipo": "invalido",
                "mensagem": "Campo obrigatório não mapeado ou não encontrado.",
                "amostra": []
            }
            stats.append({'campo': label, 'validos': 0, 'invalidos': total_linhas})
            linha_valida = [False] * total_linhas
            continue
        if not col or col not in df.columns:
            stats.append({'campo': label, 'validos': 0, 'invalidos': 0})
            continue

        serie = df[col].astype(str)
        validos, invalidos = 0, 0
        em_branco_qtd = 0
        exemplos_em_branco = []
        exemplos_outros_invalidos = []
        exemplos_zerados = []
        exemplos_nao_numericos = []
        is_numeric = tipo.lower() == 'numérico' or campo in [
            'custo_medio', 'custo_medio_contabil', 'custo_ultima_compra',
            'base_media_icms_st', 'valor_medio_icms_st', 'saldo', 'custo_contabil_ultima_compra'
        ]

        for idx, v in enumerate(serie):
            vazio = is_vazio(v)
            if tipo.lower() == 'texto':
                maxlen = [x[3] for x in layout if x[0] == campo][0]
                if maxlen and isinstance(v, str) and v.strip() != "" and len(str(v)) > int(maxlen):
                    texto_ultrapassa.setdefault(campo, set()).add(v)
            if is_numeric:
                if vazio:
                    em_branco_qtd += 1
                    if len(exemplos_em_branco) < 8:
                        exemplos_em_branco.append(v)
                    continue
                if not is_numero_valido(v):
                    invalidos += 1
                    nao_numericos.setdefault(campo, []).append(v)
                    exemplos_nao_numericos.append(v)
                    if obrigatorio:
                        linha_valida[idx] = False
                    continue
                try:
                    num = float(str(v).replace(',', '.'))
                    if num == 0:
                        zerados.setdefault(campo, []).append(v)
                        if len(exemplos_zerados) < 8:
                            exemplos_zerados.append(v)
                        validos += 1
                        continue
                    if campo not in ['custo_contabil_ultima_compra']:
                        if num < 0:
                            negativos.setdefault(campo, []).append(v)
                    validos += 1
                except Exception:
                    invalidos += 1
                    nao_numericos.setdefault(campo, []).append(v)
                    exemplos_nao_numericos.append(v)
                    if obrigatorio:
                        linha_valida[idx] = False
                continue

            valido = True
            if tipo.lower() == 'texto':
                maxlen = [x[3] for x in layout if x[0] == campo][0]
                if maxlen and len(str(v)) > int(maxlen):
                    valido = False

            if not valido:
                invalidos += 1
                if vazio:
                    em_branco_qtd += 1
                    if len(exemplos_em_branco) < 8:
                        exemplos_em_branco.append(v)
                else:
                    if len(exemplos_outros_invalidos) < 8 and not is_vazio(v):
                        exemplos_outros_invalidos.append(v)
                if obrigatorio:
                    linha_valida[idx] = False
            else:
                validos += 1

        stats.append({'campo': label, 'validos': validos, 'invalidos': invalidos})

        if is_numeric and campo in nao_numericos and nao_numericos[campo]:
            inconsistencias[f'{campo}_nao_numerico'] = {
                "label": label,
                "tipo": "invalido",
                "mensagem": f"Valor não numérico: {len(nao_numericos[campo])} registro(s)",
                "amostra": nao_numericos[campo][:8]
            }

        if is_numeric and campo in negativos and negativos[campo]:
            exemplos_negativos_ordenados = sorted(
                set([v for v in negativos[campo] if not is_vazio(v)]),
                key=lambda x: float(str(x).replace(',', '.')) if str(x).replace(',', '.').replace('.', '', 1).isdigit() else str(x)
            )
            inconsistencias[f'{campo}_negativo'] = {
                "label": label,
                "tipo": "negativo",
                "mensagem": f"Valor negativo: {len(negativos[campo])} registro(s)",
                "amostra": exemplos_negativos_ordenados[:8]
            }

        if campo in texto_ultrapassa and texto_ultrapassa[campo]:
            label_ = [x[1] for x in layout if x[0] == campo][0]
            inconsistencias[f'{campo}_ultrapassa'] = {
                "label": label_,
                "tipo": "ultrapassa_tamanho",
                "mensagem": f"Excede o limite de caracteres: {len(texto_ultrapassa[campo])} registro(s)",
                "amostra": sorted(
                    [v for v in texto_ultrapassa[campo] if not is_vazio(v)],
                    key=lambda x: (str(x).lower(), str(x))
                )[:8]
            }

        if em_branco_qtd > 0:
            inconsistencias[f'{campo}_em_branco'] = {
                "label": label,
                "tipo": "em_branco",
                "mensagem": f"Em branco: {em_branco_qtd} registro(s)",
                "amostra": []
            }

        if is_numeric and campo in zerados and zerados[campo]:
            exemplos_zerados_visiveis = [
                v for v in zerados[campo][:8]
                if str(v).replace('.', '').replace(',', '').strip('0') != ''
            ]
            inconsistencias[f'{campo}_zerado'] = {
                "label": label,
                "tipo": "zerado",
                "mensagem": f"Valor zerado: {len(zerados[campo])} registro(s)",
                "amostra": exemplos_zerados_visiveis
            }

    inconsistencias_ordenadas = dict(sorted(inconsistencias.items(), key=lambda x: x[1]['label'].lower()))
    total_validos_geral = sum(linha_valida)
    total_invalidos_geral = total_linhas - total_validos_geral

    return inconsistencias_ordenadas, stats, total_linhas, total_validos_geral, total_invalidos_geral