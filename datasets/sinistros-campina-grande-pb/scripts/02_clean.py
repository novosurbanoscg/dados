#!/usr/bin/env python3
"""
02_clean.py

ETL — Etapa 2: Limpeza e Padronização
Dataset: Sinistros de Trânsito — Campina Grande/PB

Responsabilidades:
- carregar CSV extraído
- limpar textos
- padronizar nomes de colunas
- converter datas Excel
- tratar valores nulos
- normalizar categorias
- gerar IDs únicos
- validar tipos básicos
- exportar dataset limpo

Entrada:
    ├───data/
        └───intermediate/
            ├───sinistros_extraido.csv

Saída:
    ├───data/
        └───intermediate/
            ├───sinistros_limpo.csv
            ├───metadata_clean.json
"""

from pathlib import Path
from datetime import datetime, UTC
import json
import re
import unicodedata

import pandas as pd
import numpy as np


# =========================================================
# CONFIGURAÇÕES
# =========================================================

BASE_DIR = Path(__file__).resolve().parent.parent

INTERMEDIATE_DIR = BASE_DIR / "data" / "intermediate"

INPUT_FILE = INTERMEDIATE_DIR / "sinistros_extraido.csv"

OUTPUT_FILE = INTERMEDIATE_DIR / "sinistros_limpo.csv"

OUTPUT_METADATA = INTERMEDIATE_DIR / "metadata_clean.json"


# =========================================================
# MAPEAMENTO DE COLUNAS
# =========================================================

COLUMN_MAPPING = {
    "CORREDOR": "corredor",
    "LOCALIZACAO": "localizacao",
    "CRUZAMENTO": "cruzamento",
    "REFERENCIA": "referencia_local",
    "BAIRRO": "bairro",
    "DATA DO ACIDENTE": "data_sinistro",
    "DIA": "dia",
    "MES": "mes",
    "ANO": "ano",
    "DIASEMANA": "dia_semana",
    "HORARIO DO SINISTRO": "hora_sinistro",
    "TIPO DE ACIDENTE": "tipo_acidente",
    "PROVAVEIS CAUSAS": "causa_provavel",
    "PAVIMENTO": "pavimento",
    "ESTIVERAM NO LOCAL": "estiveram_no_local",
    "PRIMEIRO ATENDIMENTO NO LOCAL DA OCORRENCIA": "primeiro_atendimento_local",
    "SINAIS_EMBRIAGUES": "sinais_embriaguez",
    "OBITO": "houve_obito",
}


# =========================================================
# FUNÇÕES AUXILIARES
# =========================================================

def ensure_directories():
    INTERMEDIATE_DIR.mkdir(parents=True, exist_ok=True)


def load_dataset(filepath: Path) -> pd.DataFrame:

    print(f"📥 Carregando dataset: {filepath.name}")

    df = pd.read_csv(
        filepath,
        encoding="utf-8"
    )

    return df


def normalize_column_names(df: pd.DataFrame) -> pd.DataFrame:

    print("🧹 Padronizando nomes das colunas")

    new_columns = []

    for col in df.columns:

        col = col.strip()

        col = unicodedata.normalize("NFKD", col)
        col = col.encode("ASCII", "ignore").decode("utf-8")

        col = col.lower()

        col = re.sub(r"[^\w\s]", "", col)

        col = re.sub(r"\s+", "_", col)

        new_columns.append(col)

    df.columns = new_columns

    return df


def rename_known_columns(df: pd.DataFrame) -> pd.DataFrame:

    normalized_mapping = {}

    for k, v in COLUMN_MAPPING.items():

        key = unicodedata.normalize("NFKD", k)
        key = key.encode("ASCII", "ignore").decode("utf-8")
        key = key.lower()

        key = re.sub(r"[^\w\s]", "", key)
        key = re.sub(r"\s+", "_", key)

        normalized_mapping[key] = v

    df = df.rename(columns=normalized_mapping)

    return df


def clean_text(value):

    if pd.isna(value):
        return np.nan

    value = str(value)

    value = value.strip()

    value = value.replace("\\.", ".")

    value = re.sub(r"\s+", " ", value)

    if value in ["0", "", "NA", "N/A", "NULL", "None"]:
        return np.nan
    
    if value.upper() in [
        "DESCONHECIDA",
        "DESCONHECIDO",
        "IGNORADO",
        "IGN",
        "-"
    ]:
        return np.nan

    return value


def clean_text_columns(df: pd.DataFrame) -> pd.DataFrame:

    print("🧼 Limpando colunas textuais")

    object_columns = df.select_dtypes(
        include=["object", "string"]
    ).columns

    for col in object_columns:
        df[col] = df[col].apply(clean_text)

    return df


def convert_excel_dates(df: pd.DataFrame) -> pd.DataFrame:

    if "data_sinistro" not in df.columns:
        return df

    print("📅 Convertendo datas")

    def parse_mixed_date(value):

        if pd.isna(value):
            return pd.NaT

        # já datetime
        if isinstance(value, pd.Timestamp):
            return value

        value_str = str(value).strip()

        # tenta serial Excel
        try:

            numeric_value = float(value_str)

            # datas Excel normalmente > 20000
            if numeric_value > 20000:

                return pd.to_datetime(
                    numeric_value,
                    origin="1899-12-30",
                    unit="D",
                    errors="coerce"
                )

        except:
            pass

        # tenta parse normal
        return pd.to_datetime(
            value_str,
            errors="coerce"
        )

    df["data_sinistro"] = df["data_sinistro"].apply(parse_mixed_date)

    return df


def normalize_weekdays(df: pd.DataFrame) -> pd.DataFrame:

    if "dia_semana" not in df.columns:
        return df

    print("🗓️ Padronizando dias da semana")

    mapping = {
        "SEGUNDA": "segunda",
        "TERCA": "terça",
        "TERÇA": "terça",
        "QUARTA": "quarta",
        "QUINTA": "quinta",
        "SEXTA": "sexta",
        "SABADO": "sábado",
        "SÁBADO": "sábado",
        "DOMINGO": "domingo",
    }

    df["dia_semana"] = (
        df["dia_semana"]
        .astype(str)
        .str.upper()
        .map(mapping)
    )

    return df


def normalize_boolean_columns(df: pd.DataFrame) -> pd.DataFrame:

    print("🔄 Normalizando colunas booleanas")

    boolean_candidates = [
        "cruzamento",
        "sinais_embriaguez",
        "houve_obito"
    ]

    for col in boolean_candidates:

        if col not in df.columns:
            continue

        # normaliza string
        values = (
            df[col]
            .astype(str)
            .str.upper()
            .str.strip()
        )

        # regra específica:
        # 1 => True
        # qualquer outra coisa => False
        df[col] = values.apply(
            lambda x: True if x == "1" else False
        )

    return df

def normalize_numeric_columns(df: pd.DataFrame) -> pd.DataFrame:

    print("🔢 Normalizando colunas numéricas")

    numeric_columns = [
        "primeiro_atendimento_local"
    ]

    for col in numeric_columns:

        if col not in df.columns:
            continue

        df[col] = pd.to_numeric(
            df[col],
            errors="coerce"
        )

    return df

def normalize_categories(df: pd.DataFrame) -> pd.DataFrame:

    print("🏷️ Padronizando categorias")

    if "pavimento" in df.columns:

        pavement_mapping = {
            "SECO": "seco",
            "MOLHADO": "molhado",
            "IRREGULAR": "irregular",
        }

        df["pavimento"] = (
            df["pavimento"]
            .astype(str)
            .str.upper()
            .map(pavement_mapping)
            .fillna("nao_informado")
        )

    return df


def create_unique_id(df: pd.DataFrame) -> pd.DataFrame:

    print("🆔 Criando identificador único")

    df.insert(0, "sinistro_id", range(1, len(df) + 1))

    return df


def validate_basic_integrity(df: pd.DataFrame):

    print("🔍 Executando validações básicas")

    if "data_sinistro" in df.columns:

        invalid_dates = df["data_sinistro"].isna().sum()

        print(f"⚠ Datas inválidas: {invalid_dates}")

    duplicated = df.duplicated().sum()

    print(f"⚠ Linhas duplicadas: {duplicated}")


def export_clean_dataset(df: pd.DataFrame, output_path: Path):

    print(f"💾 Exportando dataset limpo: {output_path.name}")

    df.to_csv(
        output_path,
        index=False,
        encoding="utf-8"
    )


def generate_metadata(df: pd.DataFrame) -> dict:

    metadata = {
        "dataset": "sinistros-campina-grande-pb",
        "arquivo_saida": OUTPUT_FILE.name,
        "linhas": int(df.shape[0]),
        "colunas": int(df.shape[1]),
        "campos": list(df.columns),
        "gerado_em": datetime.now(UTC).isoformat()
    }

    return metadata


def save_metadata(metadata: dict, output_path: Path):

    print(f"📝 Salvando metadados: {output_path.name}")

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(
            metadata,
            f,
            ensure_ascii=False,
            indent=4
        )


# =========================================================
# PIPELINE PRINCIPAL
# =========================================================

def main():

    print("\n==============================")
    print("ETL — ETAPA 2: LIMPEZA")
    print("==============================\n")

    ensure_directories()

    # Carregar
    df = load_dataset(INPUT_FILE)

    print(f"✅ Dataset carregado: {df.shape[0]} linhas")

    # Limpeza
    df = normalize_column_names(df)

    df = rename_known_columns(df)

    df = clean_text_columns(df)

    df = convert_excel_dates(df)

    df = normalize_weekdays(df)

    df = normalize_boolean_columns(df)
    
    df = normalize_numeric_columns(df)

    df = normalize_categories(df)

    df = create_unique_id(df)

    # Validação
    validate_basic_integrity(df)

    # Exportação
    export_clean_dataset(df, OUTPUT_FILE)

    # Metadata
    metadata = generate_metadata(df)

    save_metadata(metadata, OUTPUT_METADATA)

    print("\n==============================")
    print("LIMPEZA FINALIZADA")
    print("==============================\n")

    print(f"📄 CSV limpo:")
    print(f"→ {OUTPUT_FILE}")

    print(f"\n📝 Metadata:")
    print(f"→ {OUTPUT_METADATA}")

    print("\n✔ Processo concluído com sucesso.\n")


# =========================================================
# EXECUÇÃO
# =========================================================

if __name__ == "__main__":
    main()