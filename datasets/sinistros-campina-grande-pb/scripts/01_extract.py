#!/usr/bin/env python3
"""
01_extract.py

ETL — Etapa 1: Extração
Dataset: Sinistros de Trânsito — Campina Grande/PB

Responsabilidades:
- preservar arquivo bruto
- converter XLSX para CSV UTF-8
- gerar metadados
- registrar integridade do arquivo original


Entrada:
    ├───data/
        ├───raw/
        │   └───BCO_STTP_2021_2022_RETIRADOS_DADOS_SENSIVEL.xlsx
Saída
    ├───data/
        └───intermediate/
            ├───sinistros_extraido.csv
            └───metadata_extract.json

"""

from pathlib import Path
from datetime import datetime, UTC
import hashlib
import json
import pandas as pd


# =========================================================
# CONFIGURAÇÕES
# =========================================================

BASE_DIR = Path(__file__).resolve().parent.parent

RAW_DIR = BASE_DIR / "data" / "raw"
INTERMEDIATE_DIR = BASE_DIR / "data" / "intermediate"

INPUT_FILE = (
    RAW_DIR / "BCO_STTP_2021_2022_RETIRADOS_DADOS_SENSIVEL.xlsx"
)

OUTPUT_CSV = INTERMEDIATE_DIR / "sinistros_extraido.csv"
OUTPUT_METADATA = INTERMEDIATE_DIR / "metadata_extract.json"


# =========================================================
# FUNÇÕES AUXILIARES
# =========================================================

def ensure_directories():
    """
    Garante existência dos diretórios necessários.
    """
    INTERMEDIATE_DIR.mkdir(parents=True, exist_ok=True)


def calculate_sha256(filepath: Path) -> str:
    """
    Calcula hash SHA256 do arquivo original.
    """
    sha256 = hashlib.sha256()

    with open(filepath, "rb") as f:
        for block in iter(lambda: f.read(4096), b""):
            sha256.update(block)

    return sha256.hexdigest()


def read_excel_file(filepath: Path) -> pd.DataFrame:
    """
    Lê o arquivo XLSX original.
    """
    print(f"📥 Lendo arquivo: {filepath.name}")

    df = pd.read_excel(
        filepath,
        engine="openpyxl"
    )

    return df


def export_csv(df: pd.DataFrame, output_path: Path):
    """
    Exporta CSV em UTF-8.
    """
    print(f"💾 Exportando CSV: {output_path.name}")

    df.to_csv(
        output_path,
        index=False,
        encoding="utf-8"
    )


def generate_metadata(
    df: pd.DataFrame,
    source_file: Path
) -> dict:
    """
    Gera metadados da extração.
    """

    metadata = {
        "dataset": "sinistros-campina-grande-pb",
        "arquivo_original": source_file.name,
        "arquivo_csv": OUTPUT_CSV.name,
        "sha256_arquivo_original": calculate_sha256(source_file),
        "quantidade_linhas": int(df.shape[0]),
        "quantidade_colunas": int(df.shape[1]),
        "colunas": list(df.columns),
        "encoding_saida": "utf-8",
        "formato_origem": source_file.suffix,
        "gerado_em": datetime.now(UTC).isoformat()
    }

    return metadata


def save_metadata(metadata: dict, output_path: Path):
    """
    Salva metadados em JSON.
    """
    print(f"📝 Salvando metadados: {output_path.name}")

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(
            metadata,
            f,
            ensure_ascii=False,
            indent=4
        )


def validate_input_file(filepath: Path):
    """
    Valida existência do arquivo original.
    """
    if not filepath.exists():
        raise FileNotFoundError(
            f"""
Arquivo não encontrado:

{filepath}

Verifique se o XLSX foi colocado em:
data/raw/
"""
        )


# =========================================================
# PIPELINE PRINCIPAL
# =========================================================

def main():

    print("\n==============================")
    print("ETL — ETAPA 1: EXTRAÇÃO")
    print("==============================\n")

    ensure_directories()

    validate_input_file(INPUT_FILE)

    # Extração
    df = read_excel_file(INPUT_FILE)

    print(f"✅ Linhas encontradas: {df.shape[0]}")
    print(f"✅ Colunas encontradas: {df.shape[1]}")

    # Exportação
    export_csv(df, OUTPUT_CSV)

    # Metadados
    metadata = generate_metadata(df, INPUT_FILE)

    save_metadata(metadata, OUTPUT_METADATA)

    print("\n==============================")
    print("EXTRAÇÃO FINALIZADA")
    print("==============================\n")

    print(f"CSV gerado em:")
    print(f"→ {OUTPUT_CSV}")

    print(f"\nMetadados gerados em:")
    print(f"→ {OUTPUT_METADATA}")

    print("\n✔ Processo concluído com sucesso.\n")


# =========================================================
# EXECUÇÃO
# =========================================================

if __name__ == "__main__":
    main()