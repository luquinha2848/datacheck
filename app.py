from flask import Flask, render_template, request, redirect, url_for, session, jsonify, abort, g
from flask_session import Session
import psycopg2
import pandas as pd
import io
import os
import re
import secrets
import csv
from decimal import Decimal
from werkzeug.utils import secure_filename

# Importa os módulos de layout
from layouts.mercadorias import (
    LAYOUT_MERCADORIA,
    validar_campo_mercadorias,
    analisar_dados_mercadorias,
    auto_map_header_mercadorias,
    auto_map_by_data_mercadorias,
    aprender_metadados_coluna_mercadorias,
)
from layouts.mercadorias_saldos import (
    LAYOUT_MERCADORIA_SALDOS,
    validar_campo_mercadorias_saldos,
    analisar_dados_mercadorias_saldos,
    auto_map_header_mercadorias_saldos,
    auto_map_by_data_mercadorias_saldos,
    aprender_metadados_coluna_mercadorias_saldos,
)
from layouts.pessoas import (
    LAYOUT_PESSOAS,
    validar_campo_pessoas,
    analisar_dados_pessoas,
    auto_map_header_pessoas,
    auto_map_by_data_pessoas,
    aprender_metadados_coluna_pessoas,
)
from layouts.veiculos_cliente import (
    LAYOUT_VEICULO_CLIENTE,
    validar_campo_veiculos_cliente,
    analisar_dados_veiculos_cliente,
    auto_map_header_veiculos_cliente,
    auto_map_by_data_veiculos_cliente,
    aprender_metadados_coluna_veiculos_cliente,
)

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = 'uploads'
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
app.secret_key = secrets.token_hex(16)
app.config['SESSION_TYPE'] = 'filesystem'
app.config['SESSION_FILE_DIR'] = os.path.join(app.root_path, 'flask_session')
app.config['SESSION_PERMANENT'] = False
Session(app)

# Configuração do Banco de Dados
app.config['DB_HOST'] = os.environ.get('DB_HOST', 'localhost')
app.config['DB_NAME'] = os.environ.get('DB_NAME', 'datacheck')
app.config['DB_USER'] = os.environ.get('DB_USER', 'postgres')
app.config['DB_PASS'] = os.environ.get('DB_PASS', 'xbala')

def get_db():
    if 'db' not in g:
        try:
            g.db = psycopg2.connect(
                host=app.config['DB_HOST'],
                database=app.config['DB_NAME'],
                user=app.config['DB_USER'],
                password=app.config['DB_PASS']
            )
        except psycopg2.OperationalError:
            g.db = None
    return g.db

@app.teardown_appcontext
def close_db(e=None):
    db = g.pop('db', None)
    if db is not None:
        db.close()

LAYOUTS = {
    "mercadorias": {
        "nome": "Cadastro de Mercadorias",
        "layout": LAYOUT_MERCADORIA,
        "js": "mercadorias.js",
        "keywords": {
            'codigo': ['codigo', 'código', 'sku', 'product_code', 'ean', 'cod', 'código_mercadoria', 'código mercadoria'],
            'nome': ['nome', 'descricao', 'descrição', 'nome_produto', 'item'],
            'unidade': ['unidade', 'unid', 'unit', 'und', 'u.m', 'um'],
            'marca': ['marca', 'brand', 'fabricante'],
            'tipo': ['tipo', 'categoria', 'grupo', 'tipomercadoria', 'tipo_mercadoria', 'segmento'],
            'ncm': ['ncm', 'codncm'],
            'tributacao': ['tributacao', 'cst', 'trib', 'tributação', 'trib_estadual', 'tributação_estadual', 'trib_est', 'situacao_tributaria', 'sit_trib'],
            'preco_venda': ['preco_venda', 'valorvenda', 'venda', 'pvenda', 'preço', 'preco'],
            'preco_custo_aquisicao': ['preco_custo', 'custo', 'aquisicao', 'pcusto', 'preco_compra', 'custoaquisicao'],
            'original': ['original', 'genuino', 'oem'],
            'aplicacao': ['aplicacao', 'aplicação', 'uso'],
            'origem': ['origem', 'procedencia'],
            'anp': ['anp'],
            'coeficiente': ['coeficiente', 'fator'],
            'qtd_embalagem': ['qtd_embalagem', 'quantidade_embalagem', 'qtdembalagem', 'caixa'],
            'curva_abc': ['curva_abc', 'abc'],
            'curva_xyz': ['curva_xyz', 'xyz'],
            'cod_original': ['cod_original', 'codigooriginal'],
            'cest': ['cest', 'codcest'],
            'preco_venda_sugerido': ['preco_venda_sugerido', 'sugerido', 'pv_sugerido'],
            'preco_garantia': ['preco_garantia', 'garantia'],
            'preco_custo_fabrica': ['preco_custo_fabrica', 'custo_fabrica', 'pcf'],
        }
    },
    "mercadorias_saldos": {
        "nome": "Saldo de Mercadorias",
        "layout": LAYOUT_MERCADORIA_SALDOS,
        "js": "mercadorias_saldos.js",
        "keywords": {
            'codigo': ['codigo', 'código', 'sku', 'ean', 'product_code', 'código mercadoria', 'código_mercadoria', 'cod_merc'],
            'tipo_localizacao': ['tipo_localizacao', 'tipolocalizacao', 'tipo localizacao', 'tipo loc', 'tipo'],
            'localizacao': ['localizacao', 'localização', 'local', 'prateleira', 'deposito'],
            'custo_medio': ['custo_medio', 'custo medio', 'medcost', 'costavg'],
            'custo_medio_contabil': ['custo_medio_contabil', 'custo medio contabil', 'contabil avg cost'],
            'custo_ultima_compra': ['custo_ultima_compra', 'custo ultima compra', 'last_cost'],
            'base_media_icms_st': ['base_media_icms_st', 'base media icms st', 'icms st base'],
            'valor_medio_icms_st': ['valor_medio_icms_st', 'valor medio icms st', 'icms st valor'],
            'saldo': ['saldo', 'saldo_atual', 'quantidade', 'qty', 'estoque'],
            'custo_contabil_ultima_compra': ['custo_contabil_ultima_compra', 'custo contabil ultima compra', 'last_cost_contabil'],
        }
    },
    "pessoas": {
        "nome": "Cadastro de Pessoas",
        "layout": LAYOUT_PESSOAS,
        "js": "pessoas.js",
        "keywords": {
            "cpf_cnpj": ["cpf", "cnpj", "documento", "cpf/cnpj", "cpf_cnpj"],
            "nome_razao": ["nome", "razão", "razao", "nome_razao", "nome/razao", "razao_social", "nome social"],
            "apelido_fantasia": ["apelido", "fantasia", "nome fantasia", "nome_fantasia"],
            "rg": ["rg", "registro geral"],
            "uf_rg": ["uf rg", "uf_rg"],
            "inscricao_municipal": ["inscricao_municipal", "inscrição municipal", "im"],
            "tipo_pessoa": ["tipo pessoa", "tipo_pessoa", "tpessoa", "tipo"],
            "tipo_contribuinte": ["tipo contribuinte", "tipo_contribuinte", "tcontribuinte","contribuinte","tipocontribuinte"],
            "sexo": ["sexo", "genero"],
            "estado_civil": ["estado civil", "estado_civil"],
            "nacionalidade": ["nacionalidade", "pais", "nacao"],
            "data_nascimento": ["data nascimento", "nascimento", "dt_nasc", "data_nascimento"],
            "data_emancipacao": ["data emancipacao", "emancipacao", "data_emancipacao"],
            "tipo_endereco": ["tipo endereco", "tipo_endereco"],
            "cep": ["cep", "codigo postal"],
            "logradouro": ["logradouro", "rua", "endereço"],
            "numero_endereco": ["numero endereco", "numero", "número", "num_endereco"],
            "bairro": ["bairro"],
            "municipio": ["municipio", "cidade", "municipality", "município"],
            "uf": ["uf", "estado"],
            "complemento_endereco": ["complemento", "complemento endereco"],
            "tipo_telefone": ["tipo telefone", "tipo_telefone"],
            "ddi_telefone": ["ddi", "DDI  TELEFONE"],
            "ddd_telefone": ["ddd", "DDD TELEFONE"],
            "telefone": ["TELEFONE", "celular", "fone celular"],
            "ramal": ["ramal", "ramal"],
            "contato": ["contato", "contato"],
            "email": ["email", "email", "e-mail"],
            "numero_produtor_rural": ["nº produtor rural", "numero produtor rural", "rural", "prod_rural"],
            "data_limite_credito": ["data limite credito", "data_limite_credito"],
            "valor_limite_credito": ["valor limite credito", "valor_limite_credito"],
            "finalidade_contato": ["finalidade contato", "finalidade", "motivo contato"],
            "ie": ["ie", "inscricao estadual"],
            "uf_ie": ["uf ie"],
            "produtor_rural": ["produtor rural", "produtor_rural"],
        }
    },
    "veiculos_cliente": {
        "nome": "Cadastro de Veículos do Cliente",
        "layout": LAYOUT_VEICULO_CLIENTE,
        "js": "veiculos_cliente.js",
        "keywords": {
            'cpf_cnpj': ['cpf', 'cnpj', 'cpf_cnpj', 'cpf/cnpj', 'documento'],
            'placa': ['placa', 'placa_veiculo'],
            'modelo': ['modelo', 'modelo_veiculo'],
            'cor': ['cor'],
            'ano_fabricacao': ['ano_fabricacao', 'ano de fabricacao', 'ano fabr', 'ano_fabricação'],
            'ano_modelo': ['ano_modelo', 'ano do modelo'],
            'chassi': ['chassi'],
            'motor': ['motor'],
            'renavam': ['renavam'],
            'crlv': ['crlv'],
            'bateria': ['bateria'],
            'valor_bem': ['valor_bem', 'valor do bem', 'valor_bem_veiculo'],
            'revendedora': ['revendedora', 'concessionaria', 'loja'],
            'codigo_revendedora': ['codigo_revendedora', 'cod_revendedora'],
            'ultima_concessionaria_exec': ['ultima_concessionaria_exec', 'última concessionária exec', 'ultima concessionaria', 'ult_concessionaria'],
            'data_venda': ['data_venda', 'data da venda', 'dt_venda'],
            'data_inicial_garantia': ['data_inicial_garantia', 'data inicial garantia', 'dt_ini_garantia'],
            'data_final_garantia': ['data_final_garantia', 'data final garantia', 'dt_fim_garantia'],
            'rg': ['rg', 'registro geral'],
            'uf_rg': ['uf_rg', 'uf rg'],
            'numero_produtor_rural': ['numero_produtor_rural', 'número produtor rural'],
            'id_estrangeiro': ['id_estrangeiro', 'id estrangeiro'],
            'data_hora_ultima_alteracao': ['data_hora_ultima_alteracao', 'data hora ultima alteracao'],
            'inscricao_estadual': ['inscricao_estadual', 'inscrição estadual'],
            'uf_inscricao_estadual': ['uf_inscricao_estadual', 'uf inscricao estadual'],
        }
    },
}

# Mapeamento explícito de tipos para funções
FUNC_MAP = {
    "mercadorias": {
        "analisar": analisar_dados_mercadorias,
        "validar": validar_campo_mercadorias,
        "auto_map_header": auto_map_header_mercadorias,
        "auto_map_data": auto_map_by_data_mercadorias,
    },
    "mercadorias_saldos": {
        "analisar": analisar_dados_mercadorias_saldos,
        "validar": validar_campo_mercadorias_saldos,
        "auto_map_header": auto_map_header_mercadorias_saldos,
        "auto_map_data": auto_map_by_data_mercadorias_saldos,
    },
    "pessoas": {
        "analisar": analisar_dados_pessoas,
        "validar": validar_campo_pessoas,
        "auto_map_header": auto_map_header_pessoas,
        "auto_map_data": auto_map_by_data_pessoas,
    },
    "veiculos_cliente": {
        "analisar": analisar_dados_veiculos_cliente,
        "validar": validar_campo_veiculos_cliente,
        "auto_map_header": auto_map_header_veiculos_cliente,
        "auto_map_data": auto_map_by_data_veiculos_cliente,
    },
}

def init_db():
    conn = get_db()
    if conn is None:
        print("ERRO: Não foi possível conectar ao banco de dados PostgreSQL.")
        return
    try:
        with conn.cursor() as cur:
            cur.execute("DROP TABLE IF EXISTS learned_samples;")
            for layout_name in LAYOUTS.keys():
                cur.execute(f"DROP TABLE IF EXISTS history_{layout_name};")
            cur.execute("DROP TABLE IF EXISTS mapping_history;")
            for layout_name in LAYOUTS.keys():
                table_name = layout_name
                cur.execute(f"""
                    CREATE TABLE IF NOT EXISTS {table_name} (
                        id SERIAL PRIMARY KEY,
                        field_name VARCHAR(255) NOT NULL,
                        sample_value TEXT NOT NULL,
                        CONSTRAINT unique_sample_in_{table_name} UNIQUE (field_name, sample_value)
                    );
                """)
        conn.commit()
    except Exception as e:
        print(f"Erro ao inicializar o banco de dados: {e}")
        conn.rollback()

with app.app_context():
    init_db()

def convert_decimals(obj):
    if isinstance(obj, list):
        return [convert_decimals(i) for i in obj]
    if isinstance(obj, dict):
        return {k: convert_decimals(v) for k, v in obj.items()}
    if isinstance(obj, Decimal):
        return str(obj)
    return obj

def load_mapping_history(tipo_layout):
    conn = get_db()
    if conn is None:
        return {}
    table_name = tipo_layout
    history_data = {}
    query = f"""
        SELECT field_name, array_agg(sample_value)
        FROM {table_name}
        GROUP BY field_name;
    """
    try:
        with conn.cursor() as cur:
            cur.execute(query)
            results = cur.fetchall()
            for row in results:
                field_name, samples = row
                history_data[field_name] = {"amostras_validas": samples or []}
        return history_data
    except psycopg2.errors.UndefinedTable:
        conn.rollback()
        return {}
    except Exception as e:
        print(f"Erro ao carregar histórico de '{table_name}': {e}")
        return {}

def save_mapping_history(tipo_layout, novas_amostras_data):
    conn = get_db()
    if conn is None or not novas_amostras_data:
        return
    table_name = tipo_layout
    query = f"""
        INSERT INTO {table_name} (field_name, sample_value)
        VALUES (%s, %s)
        ON CONFLICT (field_name, sample_value) DO NOTHING;
    """
    try:
        with conn.cursor() as cur:
            for field, data in novas_amostras_data.items():
                for sample in data.get("amostras_validas", []):
                    cur.execute(query, (field, sample))
        conn.commit()
    except Exception as e:
        print(f"Erro ao salvar amostra em '{table_name}': {e}")
        conn.rollback()

def limpar_uploads():
    pasta = app.config['UPLOAD_FOLDER']
    for f in os.listdir(pasta):
        caminho_f = os.path.join(pasta, f)
        try:
            if os.path.isfile(caminho_f):
                os.remove(caminho_f)
        except Exception:
            pass

def detectar_encoding_e_linhas_validas(file_bytes, extensao='.csv', filename='arquivo'):
    if extensao == '.xlsx':
        try:
            df = pd.read_excel(io.BytesIO(file_bytes), engine='openpyxl')
            df = normalizar_colunas_vazias(df)
            return df, None, None, []
        except Exception:
            return None, None, None, []

    encodings = ['utf-8', 'latin1', 'cp1252', 'iso-8859-1', 'windows-1252']
    delimiters = [',', ';', '|', '\t']
    melhor_df, melhor_sep, melhor_enc, maior_colunas = None, None, None, 0
    linhas_ignoradas_indices = []

    for enc in encodings:
        try:
            texto = file_bytes.decode(enc)
        except Exception:
            continue

        try:
            sniffer = csv.Sniffer()
            sample = texto[:2048]
            dialect = sniffer.sniff(sample, delimiters=delimiters)
            sep_heur = dialect.delimiter
        except Exception:
            first_lines = "\n".join(texto.splitlines()[:10])
            sep_counts = {sep: first_lines.count(sep) for sep in delimiters}
            sep_heur = max(sep_counts, key=sep_counts.get)
        seps_to_try = [sep_heur] + [s for s in delimiters if s != sep_heur]

        for sep in seps_to_try:
            try:
                multiline_lines = []
                in_quotes = False
                line_num = 0
                with io.StringIO(texto) as f:
                    for raw_line in f:
                        line_num += 1
                        quote_count = len(re.findall(r'(?<!")"(?!")', raw_line))
                        if quote_count % 2 == 1:
                            in_quotes = not in_quotes
                            multiline_lines.append(line_num)
                        elif in_quotes:
                            multiline_lines.append(line_num)
                multiline_lines = sorted(set(multiline_lines))

                reader = csv.reader(io.StringIO(texto), delimiter=sep, quotechar='"')
                all_lines = texto.splitlines(keepends=True)
                rows = []
                linhas_ignoradas = set()
                header = None
                n_cols = None
                idx_linha_arq = 0
                for row in csv.reader(io.StringIO(texto), delimiter=sep, quotechar='"'):
                    idx_linha_arq += 1
                    if header is None and any(str(f).strip() != '' for f in row):
                        header = row
                        n_cols = len(header)
                        rows.append(row)
                    elif not row or all([str(f).strip() == '' for f in row]):
                        continue
                    elif len(row) != n_cols:
                        linhas_ignoradas.add(idx_linha_arq)
                    else:
                        rows.append(row)

                linhas_validas = []
                current_line = 0
                for row in csv.reader(io.StringIO(texto), delimiter=sep, quotechar='"'):
                    current_line += 1
                    if current_line in linhas_ignoradas:
                        continue
                    linhas_validas.append(row)
                output = io.StringIO()
                writer = csv.writer(output, delimiter=sep, quotechar='"', quoting=csv.QUOTE_MINIMAL)
                for row in linhas_validas:
                    writer.writerow(row)
                texto_validado = output.getvalue()

                df = pd.read_csv(
                    io.StringIO(texto_validado),
                    sep=sep,
                    quotechar='"',
                    engine='python',
                    keep_default_na=False,
                    dtype=str,
                    on_bad_lines='skip'
                )
                df = normalizar_colunas_vazias(df)

                if df.shape[1] > maior_colunas and df.shape[1] > 1 and len(df) > 0:
                    melhor_df = df
                    melhor_sep = sep
                    melhor_enc = enc
                    maior_colunas = df.shape[1]
                    alertas = []
                    if multiline_lines:
                        exemplo = ', '.join(str(x) for x in multiline_lines[:8])
                        alertas.append(
                            f'Atenção: O arquivo "{filename}" contém {len(multiline_lines)} linha(s) com quebra de linha. '
                            f'Essas linhas foram ignoradas na análise para evitar inconsistências. Linhas: {exemplo}.'
                        )
                    if linhas_ignoradas:
                        exemplo = ', '.join(str(x) for x in list(linhas_ignoradas)[:8])
                        alertas.append(
                            f'Atenção: O arquivo "{filename}" contém {len(linhas_ignoradas)} linha(s) com quebra de linha. '
                            f'Essas linhas foram ignoradas na análise para evitar inconsistências. Linhas: {exemplo}.'
                        )
                    linhas_ignoradas_indices = alertas
            except Exception:
                continue
        if melhor_df is not None:
            break

    return melhor_df, melhor_sep, melhor_enc, linhas_ignoradas_indices

def normalizar_colunas_vazias(df):
    new_cols = []
    empty_count = 1
    for i, col in enumerate(df.columns):
        nome = str(col)
        if nome.strip() == '' or nome.lower().startswith('unnamed:'):
            new_cols.append(f'(sem nome {empty_count})')
            empty_count += 1
        else:
            new_cols.append(nome)
    df.columns = new_cols
    return df

@app.route('/')
def index():
    return redirect(url_for('principal'))

@app.route('/principal')
def principal():
    return render_template("principal.html")

@app.route('/validador/<tipo>', methods=['GET'])
def validador(tipo):
    if tipo not in LAYOUTS:
        abort(404)
    contexto = LAYOUTS[tipo]
    mapear = session.get('mapear', None)
    inconsistencias = session.get('inconsistencias', None)
    stats = session.get('stats', None)
    total_registros = session.get('total_registros', 0)
    return render_template(
        "validador.html",
        tipo=tipo,
        nome_rotina=contexto["nome"],
        layout=contexto["layout"],
        js_file=contexto["js"],
        mapear=mapear,
        inconsistencias=inconsistencias,
        stats=stats,
        total_registros=total_registros
    )

@app.route('/validador/<tipo>/upload', methods=['POST'])
def validador_upload(tipo):
    if tipo not in LAYOUTS or tipo not in FUNC_MAP:
        abort(404)

    contexto = LAYOUTS[tipo]
    layout_funcs = FUNC_MAP[tipo]
    layout = contexto["layout"]
    keywords = contexto["keywords"]
    session['dataframes'] = {}
    arquivos_para_mapear = []
    mapping_history = load_mapping_history(tipo)
    total_registros = 0
    alerta_quebra = []

    arquivos = request.files.getlist('files')
    auto_map_header_func = layout_funcs["auto_map_header"]
    auto_map_by_data_func = layout_funcs["auto_map_data"]

    for file in arquivos:
        if not file:
            continue
        filename = secure_filename(file.filename)
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)
        ext = os.path.splitext(filename)[1].lower()
        df = None
        try:
            if ext in ['.csv', '.txt']:
                with open(filepath, 'rb') as f_bytes:
                    raw = f_bytes.read()
                df, sep, encoding, linhas_ignoradas_indices = detectar_encoding_e_linhas_validas(raw, extensao=ext, filename=filename)
                if linhas_ignoradas_indices:
                    alerta_quebra.extend(linhas_ignoradas_indices)
            elif ext == '.xlsx':
                with open(filepath, 'rb') as f_bytes:
                    raw = f_bytes.read()
                df, sep, encoding, linhas_ignoradas_indices = detectar_encoding_e_linhas_validas(raw, extensao=ext, filename=filename)
                if linhas_ignoradas_indices:
                    alerta_quebra.extend(linhas_ignoradas_indices)
            else:
                arquivos_para_mapear.append({'nome': filename, 'erro': 'Formato não suportado.'})
                continue

            num_registros = len(df)
            total_registros += num_registros
            auto_map = auto_map_header_func(df, layout, keywords)
            obrigatorios = [c for c, _, _, _, o in layout if o]

            if not all(auto_map.get(c) for c in obrigatorios):
                auto_map_data = auto_map_by_data_func(df, layout, mapping_history)
                for campo, col in auto_map_data.items():
                    if campo not in auto_map:
                        auto_map[campo] = col

            pedir_manual = not all(auto_map.get(c) for c in obrigatorios)
            session['dataframes'][filename] = df.to_json(orient='split')
            arquivos_para_mapear.append({
                'nome': filename,
                'colunas': df.columns.tolist(),
                'amostra': df.head(20).where(pd.notnull(df.head(20)), '').to_dict('records'),
                'auto_map': auto_map,
                'has_header': True,
                'pedir_manual': pedir_manual,
                'num_registros': num_registros,
            })
        except Exception as e:
            arquivos_para_mapear.append({'nome': filename, 'erro': f'Erro: {str(e)}'})
            if os.path.exists(filepath):
                os.remove(filepath)

    session['mapear'] = arquivos_para_mapear
    session['tipo_layout'] = tipo
    session['total_registros'] = total_registros
    if alerta_quebra:
        session['alerta_quebra'] = "\n".join(alerta_quebra)
    else:
        session.pop('alerta_quebra', None)
    return redirect(url_for('validador', tipo=tipo))

@app.route('/validador/<tipo>/mapear', methods=['POST'])
def validador_mapear(tipo):
    if tipo not in LAYOUTS or tipo not in FUNC_MAP:
        abort(404)

    layout_funcs = FUNC_MAP[tipo]
    layout = LAYOUTS[tipo]["layout"]
    analyzer = layout_funcs["analisar"]
    validator = layout_funcs["validar"]
    mapear = session.get('mapear', [])
    dataframes = session.get('dataframes', {})

    mapping_history = load_mapping_history(tipo)
    history_para_salvar = {}

    novos_arquivos = []
    stats_totais = []

    for item_data in mapear:
        nome_arquivo = item_data['nome']
        if nome_arquivo not in dataframes:
            continue

        df = pd.read_json(io.StringIO(dataframes[nome_arquivo]), orient='split')
        df = normalizar_colunas_vazias(df)

        mapeamento_do_usuario = {campo[0]: request.form.get(f"{nome_arquivo}_{campo[0]}") for campo in layout}
        mapeamento_do_usuario = {k: v for k, v in mapeamento_do_usuario.items() if v}

        for campo, col_name in mapeamento_do_usuario.items():
            if col_name in df.columns:
                serie = df[col_name]
                old_samples_set = set(mapping_history.get(campo, {}).get("amostras_validas", []))
                all_valid_from_serie = {str(v) for v in serie.dropna().unique() if validator(campo, v) and str(v)}
                novas_amostras = list(all_valid_from_serie - old_samples_set)
                if novas_amostras:
                    history_para_salvar[campo] = {"amostras_validas": novas_amostras}

        inconsistencias, stats, total_linhas, total_validos_geral, total_invalidos_geral = analyzer(df, layout, mapeamento_do_usuario)

        novos_arquivos.append({
            'nome': nome_arquivo, 'mapeamento': mapeamento_do_usuario, 'inconsistencias': inconsistencias
        })
        stats_totais.append({
            'nome': nome_arquivo, 'stats': stats, 'total_registros': total_linhas,
            'total_validos_geral': total_validos_geral, 'total_invalidos_geral': total_invalidos_geral
        })

    if history_para_salvar:
        save_mapping_history(tipo, history_para_salvar)

    session['inconsistencias'] = novos_arquivos
    session['stats'] = stats_totais
    session.pop('dataframes', None)
    session.pop('mapear', None)
    session.pop('tipo_layout', None)
    return redirect(url_for('validador', tipo=tipo))

@app.template_filter('reais')
def reais_format(valor):
    try:
        valor = float(valor)
        return f"R$ {valor:,.2f}".replace(',', 'v').replace('.', ',').replace('v', '.')
    except Exception:
        return f"R$ {valor}"

@app.route('/validador/<tipo>/reset', methods=['POST'])
def validador_reset(tipo):
    session.clear()
    limpar_uploads()
    return redirect(url_for('principal'))

@app.route('/get_amostra', methods=['POST'])
def get_amostra():
    nome_arquivo = request.form.get('nome_arquivo')
    offset = int(request.form.get('offset', 0))
    limit = int(request.form.get('limit', 20))
    if 'dataframes' not in session or nome_arquivo not in session['dataframes']:
        return jsonify({'ok': False, 'erro': 'Arquivo não encontrado na sessão.'})
    df = pd.read_json(io.StringIO(session['dataframes'][nome_arquivo]), orient='split')
    df = normalizar_colunas_vazias(df)
    df_amostra = df.iloc[offset:offset+limit]
    amostra = df_amostra.where(pd.notnull(df_amostra), '').to_dict('records')
    return jsonify({'ok': True, 'amostra': amostra, 'colunas': list(df.columns)})

@app.route('/history_ia', methods=['GET'])
def mapping_history_ia():
    token = request.args.get('token', '')
    if token != 'ia-secrect':
        return "Acesso restrito.", 403

    amostras_limit = 50
    mensagem = session.pop('mensagem', None)
    history_por_layout = {name: {"nome": config["nome"], "campos": {}} for name, config in LAYOUTS.items()}
    conn = get_db()

    if conn:
        try:
            with conn.cursor() as cur:
                for layout_name in LAYOUTS.keys():
                    table_name = layout_name
                    query = f"""
                        SELECT field_name, COUNT(id) as total,
                               (array_agg(sample_value))[1:%s] as amostras
                        FROM {table_name}
                        GROUP BY field_name
                        ORDER BY field_name;
                    """
                    cur.execute(query, (amostras_limit,))
                    results = cur.fetchall()
                    for row in results:
                        field_name, total, amostras = row
                        history_por_layout[layout_name]["campos"][field_name] = {
                            "nome": field_name,
                            "amostras": amostras or [],
                            "total": total
                        }
        except Exception as e:
            print(f"Erro ao carregar histórico: {e}")

    return render_template(
        "history_ia.html",
        history_por_layout=history_por_layout,
        mensagem=mensagem,
        amostras_limit=amostras_limit
    )

@app.route('/history_ia/busca_amostras', methods=['POST'])
def history_ia_busca_amostras():
    token = request.form.get('token', '')
    if token != 'ia-secrect':
        return jsonify({"error": "Acesso restrito."}), 403

    layout = request.form.get('layout')
    campo = request.form.get('campo')
    termo = request.form.get('termo', '').lower()
    limit = int(request.form.get('limit', 100))
    table_name = layout
    resultados = []
    total = 0
    conn = get_db()

    if conn:
        try:
            with conn.cursor() as cur:
                query = f"""
                    SELECT sample_value FROM {table_name}
                    WHERE field_name = %s AND sample_value ILIKE %s
                    LIMIT %s;
                """
                cur.execute(query, (campo, f'%{termo}%', limit))
                resultados = [row[0] for row in cur.fetchall()]

                count_query = f"SELECT COUNT(id) FROM {table_name} WHERE field_name = %s AND sample_value ILIKE %s;"
                cur.execute(count_query, (campo, f'%{termo}%'))
                total = cur.fetchone()[0]
        except Exception as e:
            print(f"Erro na busca em '{table_name}': {e}")

    return jsonify(amostras=resultados, total=total)

@app.route('/history_ia/delete', methods=['POST'])
def history_ia_delete():
    token = request.form.get('token', '')
    if token != 'ia-secrect':
        return jsonify({"success": False, "mensagem": "Acesso restrito."}), 403

    layout = request.form.get('layout')
    campo = request.form.get('campo')
    valor = request.form.get('valor')
    acao = request.form.get('acao')
    table_name = layout
    success = False
    mensagem = ""
    conn = get_db()

    if conn:
        try:
            with conn.cursor() as cur:
                if acao == 'delcampo':
                    query = f"DELETE FROM {table_name} WHERE field_name = %s;"
                    cur.execute(query, (campo,))
                    mensagem = f"Todas as amostras do campo '{campo}' foram removidas."
                    success = True
                elif acao == 'delvalor' and valor is not None:
                    query = f"DELETE FROM {table_name} WHERE field_name = %s AND sample_value = %s;"
                    cur.execute(query, (campo, valor))
                    if cur.rowcount > 0:
                        mensagem = f'Valor "{valor}" removido do campo "{campo}".'
                        success = True
                    else:
                        mensagem = f'Valor "{valor}" não encontrado.'
            conn.commit()
        except Exception as e:
            conn.rollback()
            mensagem = f"Erro ao excluir de '{table_name}': {e}"
    else:
        mensagem = "Não foi possível conectar ao banco de dados."

    return jsonify({"success": success, "mensagem": mensagem})

if __name__ == '__main__':
    app.run(debug=True)