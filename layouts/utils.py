import re
import math
import unicodedata
import pandas as pd
from thefuzz import fuzz

def remover_acentos(txt):
    """Remove acentos de uma string."""
    return ''.join(
        c for c in unicodedata.normalize('NFD', str(txt))
        if unicodedata.category(c) != 'Mn'
    )

def normalizar_nome(nome):
    """Normaliza um nome para comparação, removendo caracteres não alfanuméricos e convertendo para minúsculas."""
    return re.sub(r'[^a-z0-9]', '', str(nome).lower())

def normalizar(txt):
    """Normaliza um texto, removendo acentos, espaços extras e convertendo para minúsculas."""
    return remover_acentos(str(txt)).strip().lower()

def similaridade(a, b):
    """Calcula a similaridade entre duas strings usando a biblioteca thefuzz."""
    return fuzz.ratio(a, b) / 100.0

def is_vazio(v):
    """Verifica se um valor é considerado vazio (None, NaN, string vazia)."""
    if v is None:
        return True
    if isinstance(v, float) and math.isnan(v):
        return True
    if isinstance(v, str) and (v.strip() == "" or v.strip().lower() == "nan"):
        return True
    if pd.isna(v):
        return True
    return False