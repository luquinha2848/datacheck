import re
import unicodedata
import datetime
import pandas as pd
from layouts.utils import normalizar_nome, similaridade, is_vazio, remover_acentos, normalizar

LAYOUT_PESSOAS = [
    # (campo, label, tipo, tamanho, obrigatorio)
    ('cpf_cnpj', 'CPF / CNPJ *', 'Texto', 14, True), # PF=11, PJ=14 / (ambos alfanuméricos)
    ('nome_razao', 'NOME / RAZÃO *', 'Texto', 100, True),
    ('apelido_fantasia', 'APELIDO / FANTASIA', 'Texto', 100, False),
    ('rg', 'RG', 'Texto', 17, False),
    ('uf_rg', 'UF RG', 'Numérico', 2, False),
    ('inscricao_municipal', 'INSCRIÇÃO MUNICIPAL', 'Numérico', 50, False),
    ('tipo_pessoa', 'TIPO PESSOA *', 'Numérico', 1, True), #1, 2 (Física / Jurídica)
    ('tipo_contribuinte', 'TIPO CONTRIBUINTE *', 'Numérico', 1, True), # 1, 2 ou 9 (Contribuinte Icms/Contribuinte Isento de IE/Não Contribuinte)
    ('sexo', 'SEXO', 'Numérico', 1, False), #1, 2 (Feminino / Masculino)
    ('estado_civil', 'ESTADO CIVIL', 'Numérico', 1, False), #1 a 7 (Casado(a), Solteiro(a), Separado(a), Viúvo(a), Desquitado(a), Divorciado(a), Outros)
    ('nacionalidade', 'NACIONALIDADE *', 'Numérico', 2, False),
    ('data_nascimento', 'DATA DE NASCIMENTO', 'Data', 10, False),
    ('data_emancipacao', 'DATA EMANCIPAÇÃO', 'Data', 10, False),
    ('tipo_endereco', 'TIPO DE ENDEREÇO *', 'Numérico', 1, True),  # 1 a 6 (Residencial, Comercial, Cobrança, Secundário, Entrega, Coleta)
    ('cep', 'CEP *', 'Texto', 10, True),
    ('logradouro', 'LOGRADOURO *', 'Texto', 50, True),
    ('numero_endereco', 'NÚMERO ENDEREÇO *', 'Texto', 10, True),
    ('bairro', 'BAIRRO *', 'Texto', 50, True),
    ('municipio', 'MUNICÍPIO *', 'Texto', 50, True),
    ('uf', 'UF *', 'Texto', 2, True),
    ('complemento_endereco', 'COMPLEMENTO ENDEREÇO', 'Texto', 20, False),
    ('tipo_telefone', 'TIPO DE TELEFONE *', 'Numérico', 1, True),  # 1 a 6 (Celular Comercial, Residencial, Fax Comercial, Fax Residencial, Nextel)
    ('ddi_telefone', 'DDI  TELEFONE *', 'Texto', 3, False),
    ('ddd_telefone', 'DDD TELEFONE *', 'Texto', 2, True),
    ('telefone', 'TELEFONE *', 'Texto', 20, True),
    ('ramal', 'RAMAL ', 'Texto', 10, False),
    ('contato', 'CONTATO *', 'Texto', 20, False), #1 a 9 (E-mail, Blog, Site, Facebook, Twitter, Skype, Linkedin, Pinterest, Instagram)
    ('email', 'E-MAIL ', 'Texto', 100, False),
    ('numero_produtor_rural', 'Nº PRODUTOR RURAL', 'Texto', 20, False),
    ('data_limite_credito', 'DATA LIMITE DE CRÉDITO', 'Data', 10, False),
    ('valor_limite_credito', 'VALOR LIMITE DE CRÉDITO', 'Numérico', 17, False),
    ('finalidade_contato', 'FINALIDADE DO CONTATO', 'Texto', 50, False),
    ('ie', 'IE', 'Texto', 17, False),
    ('uf_ie', 'UF IE', 'Numérico', 2, False),
    ('produtor_rural', 'PRODUTOR RURAL', 'Booleano', 1, False),
]

def normalizar_tipo_pessoa(valor):
    s = remover_acentos(str(valor)).strip().upper()
    if s in ["1", "PF", "F", "FISICA"]:
        return "1"
    if s in ["2", "PJ", "J", "JURIDICA"]:
        return "2"
    return s

def validar_opcoes(valor, opcoes):
    s = normalizar(valor)
    todas_opcoes = set()
    for nomes in opcoes.values():
        for n in nomes:
            todas_opcoes.add(normalizar(n))
    return s in todas_opcoes

def validar_campo_pessoas(campo, valor):
    if isinstance(valor, str):
        valor_limpo = valor.strip()
    else:
        valor_limpo = valor
    layout_info = next((item for item in LAYOUT_PESSOAS if item[0] == campo), None)
    if layout_info is None:
        return True
    tipo = layout_info[2].lower()
    tamanho = layout_info[3]
    obrigatorio = layout_info[4]

    if obrigatorio and (pd.isna(valor_limpo) or str(valor_limpo).strip() == ''):
        return False
    if not obrigatorio and (pd.isna(valor_limpo) or str(valor_limpo).strip() == ''):
        return True

    if campo == "cpf_cnpj":
        s = str(valor_limpo).replace('.', '').replace('-', '').replace('/', '')
        return len(s) == 11 or len(s) == 14

    if campo in ["tipo_pessoa", "tipo_contribuinte", "sexo", "estado_civil", "tipo_endereco", "tipo_telefone", "produtor_rural"]:
        return str(valor_limpo).strip() in [str(i) for i in range(1, 8)] + ['0', '9']

    if tipo == 'numérico':
        try:
            float(str(valor_limpo).replace(',', '.'))
            return True
        except:
            return False

    if tipo == 'booleano':
        return normalizar(valor_limpo) in ['1', '0', 'true', 'false', 'sim', 'nao', 'não', 'yes', 'no']

    if tipo == 'data':
        try:
            if not valor_limpo or valor_limpo == '':
                return True
            for fmt in ('%d/%m/%Y', '%Y-%m-%d', '%d-%m-%Y'):
                try:
                    datetime.datetime.strptime(str(valor_limpo).strip(), fmt)
                    return True
                except:
                    continue
            return False
        except:
            return False

    if tipo == 'texto':
        if tamanho and isinstance(tamanho, int) and len(str(valor_limpo)) > int(tamanho):
            return False
        return True
    return True

def analisar_dados_pessoas(df, layout, mapeamento):
    inconsistencias = {}
    stats = []
    total_linhas = len(df)
    linha_valida = [True] * total_linhas

    estado_civil_map = {
        'casado': '1', 'casado(a)': '1', '1': '1',
        'solteiro': '2', 'solteiro(a)': '2', '2': '2',
        'separado': '3', 'separado(a)': '3', '3': '3',
        'viuvo': '4', 'viúvo': '4', 'viuvo(a)': '4', 'viúvo(a)': '4', '4': '4',
        'desquitado': '5', 'desquitado(a)': '5', '5': '5',
        'divorciado': '6', 'divorciado(a)': '6', '6': '6',
        'outros': '7', 'outro': '7', 'outra': '7', '7': '7'
    }
    sexo_map = {
        'f': '1', 'feminino': '1', '1': '1',
        'm': '2', 'masculino': '2', '2': '2'
    }
    tipo_contribuinte_map = {
        'icms': '1', 'contribuinte': '1', '1': '1',
        'isento': '2', 'não contribuinte': '2', 'nao contribuinte': '2', '2': '2',
        '9': '9'
    }
    tipo_telefone_map = {
        'celular': '1', 'cel': '1', 'celular comercial': '1', '1': '1',
        'fixo': '2', 'residencial': '2', 'telefone fixo': '2', 'comercial': '2', '2': '2',
        'fax comercial': '3', '3': '3',
        'fax residencial': '4', '4': '4',
        'nextel': '5', '5': '5'
    }
    tipo_endereco_map = {
        'residencial': '1', '1': '1',
        'comercial': '2', '2': '2',
        'cobranca': '3', 'cobrança': '3', '3': '3',
        'secundario': '4', 'secundário': '4', '4': '4',
        'entrega': '5', '5': '5',
        'coleta': '6', '6': '6'
    }
    tipo_pessoa_map = {
        'pf': '1', 'f': '1', 'fisica': '1', 'física': '1', '1': '1',
        'pj': '2', 'j': '2', 'juridica': '2', 'jurídica': '2', '2': '2'
    }
    produtor_rural_map = {
        '1': '1', 'true': '1', 'sim': '1', 'yes': '1',
        '0': '0', 'false': '0', 'nao': '0', 'não': '0', 'no': '0'
    }

    for campo, label, tipo, tamanho, obrigatorio in layout:
        col = mapeamento.get(campo)
        if not col or col not in df.columns:
            continue
        if campo == "tipo_telefone":
            df[col] = df[col].astype(str).apply(normalizar).replace(tipo_telefone_map)
        elif campo == "tipo_endereco":
            df[col] = df[col].astype(str).apply(normalizar).replace(tipo_endereco_map)
        elif campo == "tipo_pessoa":
            df[col] = df[col].astype(str).apply(normalizar).replace(tipo_pessoa_map)
        elif campo == "estado_civil":
            df[col] = df[col].astype(str).apply(normalizar).replace(estado_civil_map)
        elif campo == "sexo":
            df[col] = df[col].astype(str).apply(normalizar).replace(sexo_map)
        elif campo == "tipo_contribuinte":
            df[col] = df[col].astype(str).apply(normalizar).replace(tipo_contribuinte_map)
        elif campo == "produtor_rural":
            df[col] = df[col].astype(str).apply(normalizar).replace(produtor_rural_map)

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
        em_branco_count = 0
        duplicados = set()
        fora_padrao = set()
        tamanho_maior = set()
        tamanho_menor = set()
        valor_invalido = set()

        if campo == "cpf_cnpj":
            valores_vistos = set()
            duplicados_cpf = set()
            caracteres_invalidos = set()
            em_branco_count = 0
            for idx, v in enumerate(serie):
                s_original = str(v).strip()
                if is_vazio(s_original):
                    invalidos += 1
                    em_branco_count += 1
                    linha_valida[idx] = False
                    continue
                if not re.fullmatch(r"[0-9.\-\/]+", s_original):
                    invalidos += 1
                    caracteres_invalidos.add(v)
                    linha_valida[idx] = False
                    continue
                s = s_original.replace('.', '').replace('-', '').replace('/', '')
                if not (len(s) == 11 or len(s) == 14):
                    invalidos += 1
                    fora_padrao.add(v)
                    linha_valida[idx] = False
                    continue
                if s in valores_vistos:
                    invalidos += 1
                    duplicados_cpf.add(v)
                    linha_valida[idx] = False
                    continue
                valores_vistos.add(s)
                validos += 1
            if em_branco_count:
                inconsistencias[f"{campo}_em_branco"] = {
                    "label": label,
                    "tipo": "em_branco",
                    "mensagem": f"Em branco: {em_branco_count} registro(s)",
                    "amostra": []
                }
            if caracteres_invalidos:
                inconsistencias[f"{campo}_caracteres_invalidos"] = {
                    "label": label,
                    "tipo": "caracteres_invalidos",
                    "mensagem": f"Caracteres inválidos: {len(caracteres_invalidos)} registro(s)",
                    "amostra": sorted(caracteres_invalidos)
                }
            if duplicados_cpf:
                inconsistencias[f"{campo}_duplicado"] = {
                    "label": label,
                    "tipo": "duplicado",
                    "mensagem": f"Duplicados: {len(duplicados_cpf)} registro(s)",
                    "amostra": sorted(duplicados_cpf)
                }
            if fora_padrao:
                inconsistencias[campo] = {
                    "label": label,
                    "tipo": "invalido",
                    "mensagem": f"Fora do padrão (deve ter 11 ou 14 dígitos): {len(fora_padrao)} registro(s)",
                    "amostra": sorted(fora_padrao)
                }
            stats.append({'campo': label, 'validos': validos, 'invalidos': invalidos})
            continue

        if campo == "email":
            em_branco_count = 0
            for idx, v in enumerate(serie):
                s = str(v).strip()
                if is_vazio(s):
                    if obrigatorio:
                        invalidos += 1
                        em_branco_count += 1
                        linha_valida[idx] = False
                    continue
                if re.search(r"\s", s) or re.search(r"[çãõáéíóúâêîôûàèìòùäëïöü]", s, re.IGNORECASE):
                    invalidos += 1
                    valor_invalido.add(v)
                    linha_valida[idx] = False
                    continue
                if not re.match(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$", s):
                    invalidos += 1
                    fora_padrao.add(v)
                    linha_valida[idx] = False
                    continue
                validos += 1
            if em_branco_count:
                inconsistencias[f"{campo}_em_branco"] = {
                    "label": label,
                    "tipo": "em_branco",
                    "mensagem": f"Em branco: {em_branco_count} registro(s)",
                    "amostra": []
                }
            if valor_invalido:
                inconsistencias[f"{campo}_caractere_invalido"] = {
                    "label": label,
                    "tipo": "caractere_invalido",
                    "mensagem": "Contém espaço ou caractere especial inválido",
                    "amostra": sorted(valor_invalido)
                }
            if fora_padrao:
                inconsistencias[campo] = {
                    "label": label,
                    "tipo": "invalido",
                    "mensagem": "Fora do padrão de e-mail",
                    "amostra": sorted(fora_padrao)
                }
            stats.append({'campo': label, 'validos': validos, 'invalidos': invalidos})
            continue

        if campo == "cep":
            em_branco_count = 0
            for idx, v in enumerate(serie):
                s = str(v).strip()
                if is_vazio(s):
                    if obrigatorio:
                        invalidos += 1
                        em_branco_count += 1
                        linha_valida[idx] = False
                    continue
                s_limpo = s.replace("-", "")
                if len(s) < 8 or len(s) > 9:
                    invalidos += 1
                    fora_padrao.add(v)
                    linha_valida[idx] = False
                    continue
                if not re.match(r"^\d{5}-?\d{3}$", s):
                    invalidos += 1
                    valor_invalido.add(v)
                    linha_valida[idx] = False
                    continue
                validos += 1
            if em_branco_count:
                inconsistencias[f"{campo}_em_branco"] = {
                    "label": label,
                    "tipo": "em_branco",
                    "mensagem": f"Em branco: {em_branco_count} registro(s)",
                    "amostra": []
                }
            if fora_padrao:
                inconsistencias[f"{campo}_tamanho_invalido"] = {
                    "label": label,
                    "tipo": "tamanho_invalido",
                    "mensagem": f"Tamanho de caracteres inválido.  Total: {len(fora_padrao)} registro(s).",
                    "amostra": sorted(fora_padrao)
                }
            if valor_invalido:
                inconsistencias[campo] = {
                    "label": label,
                    "tipo": "invalido",
                    "mensagem": f"Contém caracteres não numéricos ou hífen fora do lugar. Total: {len(valor_invalido)} registro(s).",
                    "amostra": sorted(valor_invalido)
                }
            stats.append({'campo': label, 'validos': validos, 'invalidos': invalidos})
            continue

        if tipo.lower() == "texto":
            em_branco_count = 0
            for idx, v in enumerate(serie):
                s = str(v)
                if is_vazio(s):
                    if obrigatorio:
                        invalidos += 1
                        em_branco_count += 1
                        linha_valida[idx] = False
                    continue
                if tamanho and len(s) > int(tamanho):
                    invalidos += 1
                    tamanho_maior.add(v)
                    linha_valida[idx] = False
                    continue
                if tamanho and len(s) < 1:
                    invalidos += 1
                    tamanho_menor.add(v)
                    linha_valida[idx] = False
                    continue
                validos += 1
            if em_branco_count:
                inconsistencias[f"{campo}_em_branco"] = {
                    "label": label,
                    "tipo": "em_branco",
                    "mensagem": f"Em branco: {em_branco_count} registro(s)",
                    "amostra": []
                }
            if tamanho_maior or tamanho_menor:
                desc = []
                if tamanho_maior: desc.append("Excede o limite de caracteres")
                if tamanho_menor: desc.append("Abaixo do limite de caracteres")
                inconsistencias[campo] = {
                    "label": label,
                    "tipo": "invalido",
                    "mensagem": "; ".join(desc) + f". Total: {len(tamanho_maior | tamanho_menor)} registro(s).",
                    "amostra": sorted(tamanho_maior | tamanho_menor)
                }
            stats.append({'campo': label, 'validos': validos, 'invalidos': invalidos})
            continue

        if tipo.lower() == "numérico":
            em_branco_count = 0
            for idx, v in enumerate(serie):
                s = str(v).replace(',', '.')
                if is_vazio(s):
                    if obrigatorio:
                        invalidos += 1
                        em_branco_count += 1
                        linha_valida[idx] = False
                    continue
                try:
                    float(s)
                    validos += 1
                except:
                    invalidos += 1
                    valor_invalido.add(v)
                    linha_valida[idx] = False
            if em_branco_count:
                inconsistencias[f"{campo}_em_branco"] = {
                    "label": label,
                    "tipo": "em_branco",
                    "mensagem": f"Em branco: {em_branco_count} registro(s)",
                    "amostra": []
                }
            if valor_invalido:
                inconsistencias[campo] = {
                    "label": label,
                    "tipo": "invalido",
                    "mensagem": f"Valor não numérico. Total: {len(valor_invalido)} registro(s).",
                    "amostra": sorted(valor_invalido)
                }
            stats.append({'campo': label, 'validos': validos, 'invalidos': invalidos})
            continue

        if tipo.lower() == "booleano":
            em_branco_count = 0
            for idx, v in enumerate(serie):
                if is_vazio(v):
                    if obrigatorio:
                        invalidos += 1
                        em_branco_count += 1
                        linha_valida[idx] = False
                    continue
                if not normalizar(v) in ['1', '0', 'true', 'false', 'sim', 'nao', 'não', 'yes', 'no']:
                    invalidos += 1
                    valor_invalido.add(v)
                    linha_valida[idx] = False
                    continue
                validos += 1
            if em_branco_count:
                inconsistencias[f"{campo}_em_branco"] = {
                    "label": label,
                    "tipo": "em_branco",
                    "mensagem": f"Em branco: {em_branco_count} registro(s)",
                    "amostra": []
                }
            if valor_invalido:
                inconsistencias[campo] = {
                    "label": label,
                    "tipo": "invalido",
                    "mensagem": f"Valor fora do padrão booleano (1/0/Sim/Não/True/False). Total: {len(valor_invalido)} registro(s).",
                    "amostra": sorted(valor_invalido)
                }
            stats.append({'campo': label, 'validos': validos, 'invalidos': invalidos})
            continue

        if tipo.lower() == "data":
            em_branco_count = 0
            for idx, v in enumerate(serie):
                s = str(v).strip()
                if is_vazio(s):
                    if obrigatorio:
                        invalidos += 1
                        em_branco_count += 1
                        linha_valida[idx] = False
                    continue
                ok = False
                for fmt in ('%d/%m/%Y', '%Y-%m-%d', '%d-%m-%Y'):
                    try:
                        datetime.datetime.strptime(s, fmt)
                        ok = True
                        break
                    except:
                        continue
                if not ok:
                    invalidos += 1
                    valor_invalido.add(v)
                    linha_valida[idx] = False
                else:
                    validos += 1
            if em_branco_count:
                inconsistencias[f"{campo}_em_branco"] = {
                    "label": label,
                    "tipo": "em_branco",
                    "mensagem": f"Em branco: {em_branco_count} registro(s)",
                    "amostra": []
                }
            if valor_invalido:
                inconsistencias[campo] = {
                    "label": label,
                    "tipo": "invalido",
                    "mensagem": f"Valor fora do padrão de data esperado (ex: dd/mm/aaaa ou yyyy-mm-dd). Total: {len(valor_invalido)} registro(s).",
                    "amostra": sorted(valor_invalido)
                }
            stats.append({'campo': label, 'validos': validos, 'invalidos': invalidos})
            continue

    inconsistencias_ordenadas = dict(sorted(inconsistencias.items(), key=lambda x: x[1]['label'].lower()))
    total_validos_geral = sum(linha_valida)
    total_invalidos_geral = total_linhas - total_validos_geral

    return inconsistencias_ordenadas, stats, total_linhas, total_validos_geral, total_invalidos_geral

def auto_map_header_pessoas(df, layout, keywords):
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

def auto_map_by_data_pessoas(df, layout, mapping_history):
    auto_map = {}
    for campo, *_ in layout:
        if campo in mapping_history and mapping_history[campo].get("amostras_validas"):
            campo_amostras = set(mapping_history[campo]["amostras_validas"])
            melhor_col, melhor_score = None, 0
            for col in df.columns:
                serie = df[col].dropna().astype(str)
                serie_validas = set([v for v in serie if validar_campo_pessoas(campo, v)])
                if not serie_validas:
                    continue
                intersecao = campo_amostras.intersection(serie_validas)
                score = len(intersecao) / max(len(serie_validas), 1)
                if score > melhor_score and score >= 0.5:
                    melhor_col, melhor_score = col, score
            if melhor_col:
                auto_map[campo] = melhor_col
    return auto_map

def aprender_metadados_coluna_pessoas(serie, campo_layout, old_samples=None):
    valid_samples = set(s for s in (old_samples or []) if s != "")
    for val in pd.Series(serie.dropna().astype(str).unique()):
        if validar_campo_pessoas(campo_layout, val) and val != "":
            valid_samples.add(val)
    return list(valid_samples)