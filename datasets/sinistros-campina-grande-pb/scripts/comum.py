"""Funções e configurações usadas por todas as etapas do ETL de sinistros."""

from pathlib import Path
from datetime import datetime, date, time, timedelta
import hashlib
import re
import unicodedata

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw"
COPIA_DIR = BASE_DIR / "data" / "raw_sem_dados_pessoais"
INTERMEDIATE_DIR = BASE_DIR / "data" / "intermediate"
EXTRAIDO_DIR = INTERMEDIATE_DIR / "extraido"
PROCESSED_DIR = BASE_DIR / "data" / "processed"
VALIDATED_DIR = BASE_DIR / "data" / "validated"
DOCS_DIR = BASE_DIR / "docs"

A21 = "BCO_STTP_2021_2022_RETIRADOS_DADOS_SENSIVEL.xlsx"
A23 = "BCO_STTP_2023_RETIRADOS_DADOS_SENSIVEL.xlsx"
A24 = "BCO_STTP_2024_RETIRADO_DADOS_SENSIVEL.xlsx"
A25 = "BCO_STTP_2025_RETIRADOS_DADOS_SENSIVEL.xlsx"

# Hash dos arquivos como foram entregues pela STTP. A extração para se um
# original tiver sido alterado.
SHA256_ORIGINAIS = {
    A21: "ba1046467d21a56cdb31b4a1df493783ee560b761881f1f8b07a2f3cbd325ae5",
    A23: "4bf563478ea15f9611412268310b066137e6194d66d857013c312e094ddcae12",
    A24: "12cf684672016cff1311f916920701814f613916d268a6797ce3af89d3ecf1df",
    A25: "24d912bf48c642af79ba283b1f564d880a50da47ac3dbc8da6da6ac697677561",
}

# (identificador, arquivo, aba). A ordem define o sinistro_id: não reordenar.
# Novas fontes entram sempre no fim.
FONTES = [
    ("2021_2022", A21, "Planilha1"),
    ("2023", A23, "Planilha2"),
    ("2024_jan_jul", A24, "BCO_JAN_JUL"),
    ("2024_jul_dez", A24, "BCO_JUL_DEZ"),
    ("2025_jan_fev", A25, "BCO_JAN_03_FEV_2025"),
    ("2025_fev_out", A25, "BCO_FEV_27OUT_2025"),
    ("2023_veiculos", A23, "VEICULO_2023"),
]

COLUNA_LINHA = "_linha_origem"
REMOVIDO = "[REMOVIDO]"
COLUNAS_PESSOAIS = {"Matrícula do Agente"}
# Placa antiga (AAA-9999) ou Mercosul (AAA9A99) ocupando a célula inteira.
# "GOL 1000" tem a mesma forma, mas é modelo: por isso só vale com hífen, sem
# espaço ou no padrão Mercosul.
PLACA = re.compile(r"^\s*[A-Za-z]{3}-?\d[A-Za-z0-9]\d{2}\s*$")

# Informação de saúde ligada a data e local.
SENSIVEL = re.compile(r"SUIC[IÍ]DIO", re.IGNORECASE)
# Células com relato sensível, identificadas só pelo hash para não repetir o texto.
SHA256_CELULAS_SENSIVEIS = {
    "ba1e7d8e422b64f2b2d9847ff2a3df734f7d51e430ed1eaf2f7fdfe27c5c7f62",
}


def sha256(caminho: Path) -> str:
    return hashlib.sha256(Path(caminho).read_bytes()).hexdigest()


def remover_pessoal(coluna, valor):
    """Oculta placas, matrículas e dado sensível de saúde. Os demais valores voltam sem mudança."""
    if valor in (None, "", "N/A", "0000") or valor == coluna:
        return valor
    if coluna in COLUNAS_PESSOAIS:
        return REMOVIDO
    if isinstance(valor, str) and (
            PLACA.match(valor) or SENSIVEL.search(valor)
            or hashlib.sha256(valor.encode()).hexdigest() in SHA256_CELULAS_SENSIVEIS):
        return REMOVIDO
    return valor


def sem_acento(valor) -> str:
    texto = unicodedata.normalize("NFKD", str(valor))
    return texto.encode("ascii", "ignore").decode()


NULOS = {
    "", "0", "0.0", "00", "0000", "NA", "N/A", "#N/A", "NULL", "NONE", "NAN", "-",
    "DESCONHECIDA", "DESCONHECIDO", "IGNORADO", "IGN", REMOVIDO,
}


def texto(valor):
    """Limpa espaços e o separador 'com\\.' do sistema antigo. Mantém a grafia."""
    if valor is None:
        return None
    t = re.sub(r"\s+com\\\.\s*", ", ", str(valor)).replace("\\.", ".")
    t = re.sub(r"\s+", " ", t).strip()
    return None if t.upper() in NULOS else t


def categoria(valor):
    """Maiúsculas e sem acento, como na versão 1.0 do dataset."""
    t = texto(valor)
    if t is None:
        return None
    t = sem_acento(t).upper().strip(" .,")
    return t or None


def numero(valor):
    try:
        return float(str(valor).strip())
    except ValueError:
        return None


def data(valor):
    """Aceita serial do Excel ou data ISO."""
    if valor is None:
        return None
    n = numero(valor)
    if n is not None:
        return (datetime(1899, 12, 30) + timedelta(days=n)).date() if n > 20000 else None
    try:
        return datetime.fromisoformat(str(valor).strip()).date()
    except ValueError:
        return None


def hora(valor):
    """Aceita fração de dia, HH:MM:SS ou data e hora."""
    if valor is None:
        return None
    n = numero(valor)
    if n is not None:
        if not 0 <= n < 1:
            return None
        s = round(n * 86400) % 86400
        return f"{s // 3600:02d}:{s % 3600 // 60:02d}:{s % 60:02d}"
    m = re.search(r"(\d{2}:\d{2}:\d{2})", str(valor))
    return m.group(1) if m else None


def idade(valor, minimo=1):
    """Idade inteira. Zero é tratado como não informado."""
    n = numero(valor) if valor is not None else None
    return int(n) if n is not None and minimo <= n <= 120 else None
