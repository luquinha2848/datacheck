import re
import pandas as pd
from layouts.utils import normalizar_nome, similaridade, is_vazio

LAYOUT_MERCADORIA = [
    ('codigo', 'Código *', 'Texto', 20, True),
    ('nome', 'Descrição *', 'Texto', 50, True),
    ('unidade', 'Unidade *', 'Texto', 2, True),
    ('marca', 'Marca *', 'Texto', 30, True),
    ('tipo', 'Tipo de Mercadoria *', 'Texto', 20, True),
    ('ncm', 'NCM *', 'Texto', 10, True),
    ('tributacao', 'Tributação *', 'Texto', 50, True),
    ('preco_venda', 'Preço Venda *', 'Numérico', '', True),
    ('preco_custo_aquisicao', 'Preço Custo Aquisição *', 'Numérico', '', True),
    ('original', 'Original', 'Booleano', '', False),
    ('aplicacao', 'Aplicação', 'Texto', 50, False),
    ('origem', 'Origem', 'Numérico', '', False),
    ('anp', 'ANP', 'Numérico', '', False),
    ('coeficiente', 'Coeficiente', 'Texto', 30, False),
    ('qtd_embalagem', 'Quantidade Embalagem', 'Numérico', '', False),
    ('curva_abc', 'Curva ABC', 'Texto', 1, False),
    ('curva_xyz', 'Curva XYZ', 'Texto', 1, False),
    ('cod_original', 'Código Original', 'Texto', 20, False),
    ('cest', 'CEST', 'Texto', 7, False),
    ('preco_venda_sugerido', 'Preço Venda Sugerido', 'Numérico', '', False),
    ('preco_garantia', 'Preço Garantia', 'Numérico', '', False),
    ('preco_custo_fabrica', 'Preço Custo Fábrica', 'Numérico', '', False),
]

CAMPOS_IGNORAR_HISTORY_IA = [
    'preco_venda', 'preco_custo_aquisicao', 'preco_venda_sugerido', 'preco_garantia',
    'preco_custo_fabrica', 'origem', 'qtd_embalagem', 'custo_medio', 'custo_medio_contabil','custo_ultima_compra',
    'base_media_icms_st', 'valor_medio_icms_st', 'saldo', 'custo_contabil_ultima_compra'
]

def validar_campo_mercadorias(campo, valor):
    if isinstance(valor, str):
        valor_limpo = valor.strip()
    else:
        valor_limpo = valor
    layout_info = next((item for item in LAYOUT_MERCADORIA if item[0] == campo), None)
    if layout_info and layout_info[4] and (pd.isna(valor_limpo) or str(valor_limpo).strip() == ''):
        return False
    if not layout_info[4] and (pd.isna(valor_limpo) or str(valor_limpo).strip() == ''):
        return True
    max_len = layout_info[3] if layout_info and isinstance(layout_info[3], int) else float('inf')
    if campo == 'codigo':
        try:
            s = str(valor_limpo)
            if not (4 <= len(s) <= max_len and re.match(r'^[A-Z0-9\s\-\/\.]+$', s, re.I)):
                return False
            common_words = ['de', 'da', 'do', 'com', 'para', 'em', 'um', 'uma']
            if any(word in s.lower().split() for word in common_words):
                return False
            return True
        except Exception:
            return False
    if campo == 'nome':
        return isinstance(valor_limpo, str) and 5 <= len(str(valor_limpo)) <= 150
    if campo == 'unidade':
        return isinstance(valor_limpo, str) and 1 <= len(str(valor_limpo)) <= max_len
    if campo == 'marca':
        return isinstance(valor_limpo, str) and 1 <= len(str(valor_limpo)) <= max_len
    if campo == 'tipo':
        return isinstance(valor_limpo, str) and 1 <= len(str(valor_limpo)) <= max_len
    if campo == 'ncm':
        if isinstance(valor_limpo, (int, float)):
            valor_limpo = str(int(valor_limpo))
        return (isinstance(valor_limpo, str)
            and (len(str(valor_limpo)) == 8 or (len(str(valor_limpo)) == 10 and '.' in str(valor_limpo)))
            and re.match(r'^[0-9\.]+$', str(valor_limpo)))
    if campo == 'tributacao':
        return isinstance(valor_limpo, str) and 1 <= len(str(valor_limpo)) <= max_len
    if campo in ['preco_venda', 'preco_custo_aquisicao', 'preco_venda_sugerido', 'preco_garantia', 'preco_custo_fabrica']:
        try:
            num = float(str(valor_limpo).replace(',', '.'))
            return num >= 0
        except ValueError:
            return False
    if campo == 'original':
        return str(valor_limpo).strip().lower() in ['1', '0', 'true', 'false', 'sim', 'não', 'nao', 'yes', 'no']
    if campo in ['curva_abc', 'curva_xyz']:
        return str(valor_limpo).strip().upper() in ['A', 'B', 'C', 'D', 'X', 'Y', 'Z']
    if campo == 'aplicacao':
        return isinstance(valor_limpo, str) and len(str(valor_limpo)) <= max_len
    if campo in ['origem', 'anp', 'qtd_embalagem']:
        if campo == 'anp':
            v = str(valor_limpo).strip()
            if v == "":
                return True
            if v.isdigit() and len(v) == 9:
                return True
            try:
                v_int = int(float(v))
                return len(str(v_int)) == 9
            except Exception:
                return False
        else:
            try:
                return str(valor_limpo).strip() == "" or float(str(valor_limpo).replace(',', '.')) >= 0
            except ValueError:
                return False
    if campo == 'coeficiente':
        return isinstance(valor_limpo, str) and len(str(valor_limpo)) <= max_len
    if campo == 'cod_original':
        return isinstance(valor_limpo, str) and len(str(valor_limpo)) <= max_len
    if campo == 'cest':
        if isinstance(valor_limpo, (int, float)):
            valor_limpo = str(int(valor_limpo))
        return (isinstance(valor_limpo, str)
            and (len(str(valor_limpo)) == 7 or (len(str(valor_limpo)) == 9 and '.' in str(valor_limpo)))
            and re.match(r'^[0-9\.]+$', str(valor_limpo)))
    return True

def auto_map_header_mercadorias(df, layout, keywords):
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

def auto_map_by_data_mercadorias(df, layout, mapping_history):
    auto_map = {}
    for campo, *_ in layout:
        if campo in mapping_history and mapping_history[campo].get("amostras_validas"):
            campo_amostras = set(mapping_history[campo]["amostras_validas"])
            melhor_col, melhor_score = None, 0
            for col in df.columns:
                serie = df[col].dropna().astype(str)
                serie_validas = set([v for v in serie if validar_campo_mercadorias(campo, v)])
                if not serie_validas:
                    continue
                intersecao = campo_amostras.intersection(serie_validas)
                score = len(intersecao) / max(len(serie_validas), 1)
                if score > melhor_score and score >= 0.5:
                    melhor_col, melhor_score = col, score
            if melhor_col:
                auto_map[campo] = melhor_col
    return auto_map

def aprender_metadados_coluna_mercadorias(serie, campo_layout, old_samples=None):
    if campo_layout in CAMPOS_IGNORAR_HISTORY_IA:
        return old_samples or []
    valid_samples = set(s for s in (old_samples or []) if s != "")
    for val in pd.Series(serie.dropna().astype(str).unique()):
        if validar_campo_mercadorias(campo_layout, val) and val != "":
            valid_samples.add(val)
    return list(valid_samples)

def analisar_dados_mercadorias(df, layout, mapeamento):
    inconsistencias = {}
    stats = []
    total_linhas = len(df)
    linha_valida = [True] * total_linhas

    codigos_em_branco = []
    exemplos_codigo_em_branco = []
    codigos_duplicados = set()
    codigos_com_espaco = set()
    codigos_ultrapassa_tamanho = set()
    codigos_vistos = set()
    exemplos_codigo_duplicados = []
    exemplos_codigo_espaco = []
    exemplos_codigo_ultrapassa = []

    codigo_col = mapeamento.get('codigo')
    if codigo_col and codigo_col in df.columns:
        maxlen_codigo = [x[3] for x in layout if x[0] == 'codigo'][0] if [x[3] for x in layout if x[0] == 'codigo'] else 20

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

    texto_ultrapassa = {}
    texto_nao_texto = {}
    negativos = {}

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
        is_numeric = campo in ['preco_venda', 'preco_custo_aquisicao', 'preco_venda_sugerido',
                              'preco_garantia', 'preco_custo_fabrica']

        for idx, v in enumerate(serie):
            vazio = is_vazio(v)
            if tipo.lower() == 'texto':
                maxlen = [x[3] for x in layout if x[0] == campo][0]
                if not isinstance(v, str):
                    texto_nao_texto.setdefault(campo, set()).add(v)
                if maxlen and isinstance(v, str) and v.strip() != "" and len(str(v)) > int(maxlen):
                    texto_ultrapassa.setdefault(campo, set()).add(v)

            valido = validar_campo_mercadorias(campo, v)
            if is_numeric:
                try:
                    num = float(str(v).replace(',', '.'))
                    if num < 0:
                        if campo not in negativos:
                            negativos[campo] = []
                        negativos[campo].append(v)
                except Exception:
                    pass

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

        if is_numeric and campo in negativos:
            exemplos_negativos_ordenados = sorted(
                set([v for v in negativos[campo] if not is_vazio(v)]),
                key=lambda x: float(str(x).replace(',', '.'))
            )
            inconsistencias[campo] = {
                "label": label,
                "tipo": "negativo",
                "mensagem": f"Valor negativo: {len(negativos[campo])} registro(s)",
                "amostra": exemplos_negativos_ordenados
            }
        elif invalidos - em_branco_qtd > 0:
            exemplos_distintos_ordenados = sorted(
                set([v for v in exemplos_outros_invalidos if not is_vazio(v)]),
                key=lambda x: (str(x).lower(), str(x))
            )
            inconsistencias[campo] = {
                "label": label,
                "tipo": "invalido",
                "mensagem": f"Valor inválido: {invalidos - em_branco_qtd} registro(s)",
                "amostra": exemplos_distintos_ordenados
            }

        if em_branco_qtd > 0:
            inconsistencias[f'{campo}_em_branco'] = {
                "label": label,
                "tipo": "em_branco",
                "mensagem": f"Em branco: {em_branco_qtd} registro(s)",
                "amostra": []
            }

    for campo, valores in texto_ultrapassa.items():
        label = [x[1] for x in layout if x[0] == campo][0]
        inconsistencias[f'{campo}_ultrapassa'] = {
            "label": label,
            "tipo": "ultrapassa_tamanho",
            "mensagem": f"Excede o limite de caracteres: {len(valores)} registro(s)",
            "amostra": sorted(
                [v for v in valores if not is_vazio(v)],
                key=lambda x: (str(x).lower(), str(x))
            )
        }

    for campo, valores in texto_nao_texto.items():
        label = [x[1] for x in layout if x[0] == campo][0]
        inconsistencias[f'{campo}_nao_texto'] = {
            "label": label,
            "tipo": "nao_texto",
            "mensagem": f"Valor não é texto: {len(valores)} registro(s)",
            "amostra": sorted(
                [v for v in valores if not is_vazio(v)],
                key=lambda x: (str(x).lower(), str(x))
            )
        }

    inconsistencias_ordenadas = dict(sorted(inconsistencias.items(), key=lambda x: x[1]['label'].lower()))
    total_validos_geral = sum(linha_valida)
    total_invalidos_geral = total_linhas - total_validos_geral

    return inconsistencias_ordenadas, stats, total_linhas, total_validos_geral, total_invalidos_geral