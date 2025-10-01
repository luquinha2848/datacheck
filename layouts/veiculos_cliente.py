import re
import datetime
import pandas as pd
from layouts.utils import normalizar_nome, similaridade, is_vazio

LAYOUT_VEICULO_CLIENTE = [
    ('cpf_cnpj', 'CPF/CNPJ *', 'Numérico', 14, True),
    ('placa', 'Placa', 'Texto', 8, False),
    ('modelo', 'Modelo *', 'Texto', 50, True),
    ('cor', 'Cor *', 'Texto', 50, True),
    ('ano_fabricacao', 'Ano Fabricação *', 'Numérico', 4, True),
    ('ano_modelo', 'Ano Modelo *', 'Numérico', 4, True),
    ('chassi', 'Chassi *', 'Texto', 20, True),
    ('motor', 'Motor', 'Texto', 25, False),
    ('renavam', 'Renavam', 'Texto', 11, False),
    ('crlv', 'CRLV', 'Texto', 15, False),
    ('bateria', 'Bateria', 'Texto', 49, False),
    ('valor_bem', 'Valor do Bem', 'Texto', 17, False),
    ('revendedora', 'Revendedora', 'Texto', 100, False),
    ('codigo_revendedora', 'Código da Revendedora', 'Texto', 10, False),
    ('ultima_concessionaria_exec', 'Última Concessionária Exec.', 'Texto', 100, False),
    ('data_venda', 'Data da Venda', 'Data', 10, False),
    ('data_inicial_garantia', 'Data Inicial Garantia', 'Data', 10, False),
    ('data_final_garantia', 'Data Final Garantia', 'Data', 10, False),
    ('rg', 'RG', 'Texto', 17, False),
    ('uf_rg', 'UF RG', 'Numérico', 2, False),
    ('numero_produtor_rural', 'Número do Produtor Rural', 'Texto', 20, False),
    ('id_estrangeiro', 'ID Estrangeiro', 'Texto', 20, False),
    ('data_hora_ultima_alteracao', 'Data/Hora última alteração', 'Timestamp', 19, False),
    ('inscricao_estadual', 'Inscrição Estadual', 'Texto', 17, False),
    ('uf_inscricao_estadual', 'UF Inscrição estadual', 'Numérico', 2, False),
]

def validar_campo_veiculos_cliente(campo, valor):
    if isinstance(valor, str):
        valor_limpo = valor.strip()
    else:
        valor_limpo = valor

    layout_info = next((item for item in LAYOUT_VEICULO_CLIENTE if item[0] == campo), None)
    if layout_info and layout_info[4] and (pd.isna(valor_limpo) or str(valor_limpo).strip() == ''):
        return False
    if layout_info and not layout_info[4] and (pd.isna(valor_limpo) or str(valor_limpo).strip() == ''):
        return True
    max_len = layout_info[3] if layout_info and isinstance(layout_info[3], int) else float('inf')

    if campo == 'cpf_cnpj':
        s = str(valor_limpo).strip()
        return s.isdigit() and len(s) == 11 or len(s) == 14

    if campo == 'placa':
        s = str(valor_limpo).strip().upper().replace("-", "")
        return len(s) == 7 or len(s) == 8

    if campo == 'modelo':
        return isinstance(valor_limpo, str) and 1 <= len(str(valor_limpo)) <= max_len

    if campo == 'cor':
        return isinstance(valor_limpo, str) and 1 <= len(str(valor_limpo)) <= max_len

    if campo in ['ano_fabricacao', 'ano_modelo']:
        s = str(valor_limpo).strip()
        return s.isdigit() and len(s) == 4 and 1900 <= int(s) <= 2100

    if campo == 'chassi':
        s = str(valor_limpo).strip().upper()
        return 1 <= len(s) <= max_len

    if campo in ['motor', 'renavam', 'crlv', 'bateria', 'valor_bem', 'revendedora', 'codigo_revendedora', 'ultima_concessionaria_exec',
                 'numero_produtor_rural', 'id_estrangeiro', 'inscricao_estadual']:
        return isinstance(valor_limpo, str) and len(str(valor_limpo).strip()) <= max_len

    if campo in ['rg']:
        return isinstance(valor_limpo, str) and len(str(valor_limpo).strip()) <= max_len

    if campo in ['uf_rg', 'uf_inscricao_estadual']:
        s = str(valor_limpo).strip()
        return s.isdigit() and len(s) == 2

    if campo in ['data_venda', 'data_inicial_garantia', 'data_final_garantia']:
        s = str(valor_limpo).strip()
        if not s:
            return True
        for fmt in ('%d/%m/%Y', '%Y-%m-%d', '%d-%m-%Y'):
            try:
                datetime.datetime.strptime(s, fmt)
                return True
            except Exception:
                continue
        return False

    if campo == 'data_hora_ultima_alteracao':
        s = str(valor_limpo).strip()
        if not s:
            return True
        for fmt in ('%Y-%m-%d %H:%M:%S', '%d/%m/%Y %H:%M:%S'):
            try:
                datetime.datetime.strptime(s, fmt)
                return True
            except Exception:
                continue
        return False

    return True

def analisar_dados_veiculos_cliente(df, layout, mapeamento):
    inconsistencias = {}
    stats = []
    total_linhas = len(df)
    linha_valida = [True] * total_linhas

    chassi_col = mapeamento.get('chassi')
    chassi_vistos = set()
    chassi_duplicados = set()
    exemplos_chassi_duplicados = []

    placa_col = mapeamento.get('placa')
    placa_vistos = set()
    placa_duplicados = set()
    exemplos_placa_duplicados = []

    if chassi_col and chassi_col in df.columns:
        for idx, v in enumerate(df[chassi_col]):
            if is_vazio(v):
                continue
            valor = str(v).strip().upper()
            if valor in chassi_vistos:
                chassi_duplicados.add(valor)
                if len(exemplos_chassi_duplicados) < 8:
                    exemplos_chassi_duplicados.append(valor)
                linha_valida[idx] = False
            else:
                chassi_vistos.add(valor)

    if placa_col and placa_col in df.columns:
        for idx, v in enumerate(df[placa_col]):
            if is_vazio(v):
                continue
            valor = str(v).strip().upper()
            if valor in placa_vistos:
                placa_duplicados.add(valor)
                if len(exemplos_placa_duplicados) < 8:
                    exemplos_placa_duplicados.append(valor)
                linha_valida[idx] = False
            else:
                placa_vistos.add(valor)

    if chassi_duplicados:
        inconsistencias['chassi_duplicado'] = {
            "label": "Chassi",
            "tipo": "duplicado",
            "mensagem": f"Duplicados: {len(chassi_duplicados)} registro(s)",
            "amostra": exemplos_chassi_duplicados
        }
    if placa_duplicados:
        inconsistencias['placa_duplicado'] = {
            "label": "Placa",
            "tipo": "duplicado",
            "mensagem": f"Duplicados: {len(placa_duplicados)} registro(s)",
            "amostra": exemplos_placa_duplicados
        }

    texto_ultrapassa = {}
    texto_nao_texto = {}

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

        for idx, v in enumerate(serie):
            vazio = is_vazio(v)
            if tipo.lower() == 'texto':
                maxlen = [x[3] for x in layout if x[0] == campo][0]
                if not isinstance(v, str):
                    texto_nao_texto.setdefault(campo, set()).add(v)
                if maxlen and isinstance(v, str) and v.strip() != "" and len(str(v)) > int(maxlen):
                    texto_ultrapassa.setdefault(campo, set()).add(v)
            valido = validar_campo_veiculos_cliente(campo, v)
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

        if invalidos - em_branco_qtd > 0:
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

def auto_map_header_veiculos_cliente(df, layout, keywords):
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


def auto_map_by_data_veiculos_cliente(df, layout, mapping_history):
    auto_map = {}
    for campo, *_ in layout:
        if campo in mapping_history and mapping_history[campo].get("amostras_validas"):
            campo_amostras = set(mapping_history[campo]["amostras_validas"])
            melhor_col, melhor_score = None, 0
            for col in df.columns:
                serie = df[col].dropna().astype(str)
                serie_validas = set([v for v in serie if validar_campo_veiculos_cliente(campo, v)])
                if not serie_validas:
                    continue
                intersecao = campo_amostras.intersection(serie_validas)
                score = len(intersecao) / max(len(serie_validas), 1)
                if score > melhor_score and score >= 0.5:
                    melhor_col, melhor_score = col, score
            if melhor_col:
                auto_map[campo] = melhor_col
    return auto_map


def aprender_metadados_coluna_veiculos_cliente(serie, campo_layout, old_samples=None):
    valid_samples = set(s for s in (old_samples or []) if s != "")
    for val in pd.Series(serie.dropna().astype(str).unique()):
        if validar_campo_veiculos_cliente(campo_layout, val) and val != "":
            valid_samples.add(val)
    return list(valid_samples)