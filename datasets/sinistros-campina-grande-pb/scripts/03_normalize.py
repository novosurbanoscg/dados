#!/usr/bin/env python3
"""
03_normalize.py

ETL — Etapa 3: Normalização Relacional
Dataset: Sinistros de Trânsito — Campina Grande/PB

Responsabilidades:
- carregar dataset limpo
- separar entidades relacionais
- criar tabelas normalizadas
- exportar CSVs processados

Entrada:
    ├───data/
        └───intermediate/
            ├───sinistros_limpo.csv


Saída:
    ├───data/
        └───processed/
            ├───sinistros.csv
            ├───veiculos.csv
            ├───vitimas.csv
            ├───condutores.csv
            ├───atendimentos.csv
            └───metadata_normalize.json
"""

from pathlib import Path
from datetime import datetime, UTC
import json
import re

import pandas as pd
import numpy as np


# =========================================================
# CONFIGURAÇÕES
# =========================================================

BASE_DIR = Path(__file__).resolve().parent.parent

INTERMEDIATE_DIR = BASE_DIR / "data" / "intermediate"

PROCESSED_DIR = BASE_DIR / "data" / "processed"

INPUT_FILE = INTERMEDIATE_DIR / "sinistros_limpo.csv"


# =========================================================
# FUNÇÕES AUXILIARES
# =========================================================

def ensure_directories():

    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)


def load_dataset(filepath: Path) -> pd.DataFrame:

    print(f"📥 Carregando dataset limpo: {filepath.name}")

    df = pd.read_csv(
        filepath,
        encoding="utf-8"
    )

    return df


def normalize_null(value):

    if pd.isna(value):
        return np.nan

    value = str(value).strip()

    if value in ["", "0", "nan", "None"]:
        return np.nan

    return value


# =========================================================
# TABELA PRINCIPAL
# =========================================================

def build_sinistros_table(df: pd.DataFrame) -> pd.DataFrame:

    print("🚗 Construindo tabela sinistros")

    preferred_columns = [
        "sinistro_id",
        "data_sinistro",
        "hora_sinistro",
        "dia",
        "mes",
        "ano",
        "dia_semana",
        "tipo_acidente",
        "causa_provavel",
        "pavimento",
        "corredor",
        "localizacao",
        "referencia_local",
        "bairro",
        "cruzamento",
        "primeiro_atendimento_local",
        "sinais_embriaguez",
        "houve_obito"
    ]

    available_columns = [
        c for c in preferred_columns
        if c in df.columns
    ]

    sinistros = df[available_columns].copy()

    return sinistros


# =========================================================
# VEÍCULOS
# =========================================================

def build_veiculos_table(df: pd.DataFrame) -> pd.DataFrame:

    print("🚙 Construindo tabela veiculos")

    vehicle_patterns = [
        col for col in df.columns
        if "veiculos_envolvidos" in col
    ]

    rows = []

    veiculo_id = 1

    for _, row in df.iterrows():

        sinistro_id = row["sinistro_id"]

        for idx, col in enumerate(vehicle_patterns, start=1):

            value = normalize_null(row[col])

            if pd.isna(value):
                continue

            rows.append({
                "veiculo_id": veiculo_id,
                "sinistro_id": sinistro_id,
                "ordem_veiculo": idx,
                "tipo_veiculo": value
            })

            veiculo_id += 1

    veiculos = pd.DataFrame(rows)

    return veiculos


# =========================================================
# VÍTIMAS
# =========================================================

def build_vitimas_table(df: pd.DataFrame) -> pd.DataFrame:

    print("🧍 Construindo tabela vitimas")

    rows = []

    vitima_id = 1

    for _, row in df.iterrows():

        sinistro_id = row["sinistro_id"]

        for idx in range(1, 4):

            idade_col = f"idade_vitima_{idx}"
            sexo_col = f"sexo_vitima_{idx}"
            cond_col = f"condicoes_da_vitima_{idx}"
            atendimento_col = f"atendimento_a_vitima_{idx}"

            idade = row.get(idade_col)
            sexo = row.get(sexo_col)
            condicao = row.get(cond_col)
            atendimento = row.get(atendimento_col)

            values = [
                idade,
                sexo,
                condicao,
                atendimento
            ]

            if all(pd.isna(v) for v in values):
                continue

            rows.append({
                "vitima_id": vitima_id,
                "sinistro_id": sinistro_id,
                "ordem_vitima": idx,
                "idade": idade,
                "sexo": sexo,
                "condicao": condicao,
                "atendimento": atendimento
            })

            vitima_id += 1

    vitimas = pd.DataFrame(rows)

    return vitimas


# =========================================================
# CONDUTORES
# =========================================================

def build_condutores_table(df: pd.DataFrame) -> pd.DataFrame:

    print("👨‍✈️ Construindo tabela condutores")

    rows = []

    condutor_id = 1

    for _, row in df.iterrows():

        sinistro_id = row["sinistro_id"]

        for idx in range(1, 4):

            idade_col = f"idade_condutor_{idx}"
            sexo_col = f"sexo_condutor_{idx}"

            idade = row.get(idade_col)
            sexo = row.get(sexo_col)

            values = [idade, sexo]

            if all(pd.isna(v) for v in values):
                continue

            rows.append({
                "condutor_id": condutor_id,
                "sinistro_id": sinistro_id,
                "ordem_condutor": idx,
                "idade": idade,
                "sexo": sexo
            })

            condutor_id += 1

    condutores = pd.DataFrame(rows)

    return condutores


# =========================================================
# ATENDIMENTOS
# =========================================================

def build_atendimentos_table(df: pd.DataFrame) -> pd.DataFrame:

    print("🚑 Construindo tabela atendimentos")

    rows = []

    atendimento_id = 1

    for _, row in df.iterrows():

        sinistro_id = row["sinistro_id"]

        for idx in range(1, 4):

            atendimento_col = f"atendimento_a_vitima_{idx}"

            atendimento = row.get(atendimento_col)

            if pd.isna(atendimento):
                continue

            rows.append({
                "atendimento_id": atendimento_id,
                "sinistro_id": sinistro_id,
                "ordem_vitima": idx,
                "tipo_atendimento": atendimento,
                "primeiro_atendimento_local":
                    row.get("primeiro_atendimento_local")
            })

            atendimento_id += 1

    atendimentos = pd.DataFrame(rows)

    return atendimentos


# =========================================================
# EXPORTAÇÃO
# =========================================================

def export_table(df: pd.DataFrame, filename: str):

    output_path = PROCESSED_DIR / filename

    print(f"💾 Exportando: {filename}")

    df.to_csv(
        output_path,
        index=False,
        encoding="utf-8"
    )


def generate_metadata(tables: dict) -> dict:

    metadata = {
        "dataset": "sinistros-campina-grande-pb",
        "gerado_em": datetime.now(UTC).isoformat(),
        "tabelas": {}
    }

    for name, table in tables.items():

        metadata["tabelas"][name] = {
            "linhas": int(table.shape[0]),
            "colunas": int(table.shape[1]),
            "campos": list(table.columns)
        }

    return metadata


def save_metadata(metadata: dict):

    output_path = PROCESSED_DIR / "metadata_normalize.json"

    print("📝 Salvando metadados")

    with open(output_path, "w", encoding="utf-8") as f:

        json.dump(
            metadata,
            f,
            ensure_ascii=False,
            indent=4
        )


# =========================================================
# VALIDAÇÕES
# =========================================================

def validate_tables(tables: dict):

    print("🔍 Validando tabelas")

    for name, table in tables.items():

        print(
            f"→ {name}: "
            f"{table.shape[0]} linhas / "
            f"{table.shape[1]} colunas"
        )

        duplicated = table.duplicated().sum()

        if duplicated > 0:
            print(f"⚠ Duplicados em {name}: {duplicated}")


# =========================================================
# PIPELINE PRINCIPAL
# =========================================================

def main():

    print("\n==============================")
    print("ETL — ETAPA 3: NORMALIZAÇÃO")
    print("==============================\n")

    ensure_directories()

    # carregar
    df = load_dataset(INPUT_FILE)

    print(f"✅ Dataset carregado: {df.shape[0]} linhas")

    # construir tabelas
    sinistros = build_sinistros_table(df)

    veiculos = build_veiculos_table(df)

    vitimas = build_vitimas_table(df)

    condutores = build_condutores_table(df)

    atendimentos = build_atendimentos_table(df)

    tables = {
        "sinistros": sinistros,
        "veiculos": veiculos,
        "vitimas": vitimas,
        "condutores": condutores,
        "atendimentos": atendimentos
    }

    # validações
    validate_tables(tables)

    # exportação
    export_table(sinistros, "sinistros.csv")

    export_table(veiculos, "veiculos.csv")

    export_table(vitimas, "vitimas.csv")

    export_table(condutores, "condutores.csv")

    export_table(atendimentos, "atendimentos.csv")

    # metadata
    metadata = generate_metadata(tables)

    save_metadata(metadata)

    print("\n==============================")
    print("NORMALIZAÇÃO FINALIZADA")
    print("==============================\n")

    print(f"📁 Arquivos exportados em:")
    print(f"→ {PROCESSED_DIR}")

    print("\n✔ Processo concluído com sucesso.\n")


# =========================================================
# EXECUÇÃO
# =========================================================

if __name__ == "__main__":
    main()