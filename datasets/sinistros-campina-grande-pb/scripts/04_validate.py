#!/usr/bin/env python3
"""
04_validate.py

ETL — Etapa 4: Validação e Qualidade de Dados
Dataset: Sinistros de Trânsito — Campina Grande/PB

Responsabilidades:
- validar integridade referencial
- detectar duplicidades
- validar ranges
- identificar dados inconsistentes
- gerar relatório de qualidade
- exportar métricas

Entrada:
    ├───data/
        └───processed/
            ├───sinistros.csv
            ├───veiculos.csv
            ├───vitimas.csv
            ├───condutores.csv
            └───atendimentos.csv

Saída:
    ├───data/
        └───validated/
            ├───quality_report.json
            ├───quality_summary.csv
            └───validation.log
"""

from pathlib import Path
from datetime import datetime, UTC
import json

import pandas as pd
import numpy as np


# =========================================================
# CONFIGURAÇÕES
# =========================================================

BASE_DIR = Path(__file__).resolve().parent.parent

PROCESSED_DIR = BASE_DIR / "data" / "processed"

VALIDATED_DIR = BASE_DIR / "data" / "validated"

SINISTROS_FILE = PROCESSED_DIR / "sinistros.csv"
VEICULOS_FILE = PROCESSED_DIR / "veiculos.csv"
VITIMAS_FILE = PROCESSED_DIR / "vitimas.csv"
CONDUTORES_FILE = PROCESSED_DIR / "condutores.csv"
ATENDIMENTOS_FILE = PROCESSED_DIR / "atendimentos.csv"


# =========================================================
# AUXILIARES
# =========================================================

def ensure_directories():

    VALIDATED_DIR.mkdir(parents=True, exist_ok=True)


def load_csv(filepath: Path) -> pd.DataFrame:

    print(f"📥 Carregando: {filepath.name}")

    return pd.read_csv(
        filepath,
        encoding="utf-8"
    )


def log(message: str):

    print(message)

    with open(
        VALIDATED_DIR / "validation.log",
        "a",
        encoding="utf-8"
    ) as f:

        f.write(message + "\n")


# =========================================================
# VALIDAÇÕES
# =========================================================

def validate_primary_keys(df, pk_name):

    duplicated = int(df[pk_name].duplicated().sum())

    return {
        "primary_key": pk_name,
        "duplicated_keys": duplicated,
        "valid": duplicated == 0
    }


def validate_foreign_keys(
    child_df,
    parent_df,
    fk_name,
    parent_pk="sinistro_id"
):

    invalid = int(
        (
            ~child_df[fk_name]
            .isin(parent_df[parent_pk])
        ).sum()
    )

    return {
        "foreign_key": fk_name,
        "invalid_references": invalid,
        "valid": invalid == 0
    }


def validate_age_range(df, column_name):

    if column_name not in df.columns:

        return {
            "column": column_name,
            "invalid_age_count": 0,
            "valid": True
        }

    # converte para número
    ages = pd.to_numeric(
        df[column_name],
        errors="coerce"
    )

    invalid = int(
        (
            (ages < 0)
            |
            (ages > 120)
        ).sum()
    )

    return {
        "column": column_name,
        "invalid_age_count": invalid,
        "valid": invalid == 0
    }


def validate_dates(df):

    if "data_sinistro" not in df.columns:

        return {
            "invalid_dates": 0,
            "future_dates": 0,
            "valid": True
        }

    dates = pd.to_datetime(
        df["data_sinistro"],
        errors="coerce"
    )

    invalid_dates = int(dates.isna().sum())

    future_dates = int(
        (dates > pd.Timestamp.now()).sum()
    )

    return {
        "invalid_dates": invalid_dates,
        "future_dates": future_dates,
        "valid": (
            invalid_dates == 0
            and future_dates == 0
        )
    }


def validate_duplicates(df, subset=None):

    duplicated = int(
        df.duplicated(subset=subset).sum()
    )

    return {
        "duplicated_rows": duplicated,
        "valid": duplicated == 0
    }


def validate_missing_values(df):

    missing = (
        df.isna()
        .sum()
        .to_dict()
    )

    return missing


def validate_boolean_columns(df):

    results = {}

    for col in df.columns:

        if (
            "obito" in col
            or "embriaguez" in col
            or "cruzamento" in col
        ):

            invalid = int(
                (
                    ~df[col]
                    .isin([True, False, np.nan])
                ).sum()
            )

            results[col] = {
                "invalid_values": invalid,
                "valid": invalid == 0
            }

    return results


# =========================================================
# RELATÓRIO
# =========================================================

def build_quality_report(
    sinistros,
    veiculos,
    vitimas,
    condutores,
    atendimentos
):

    report = {
        "dataset": "sinistros-campina-grande-pb",
        "generated_at": datetime.now(UTC).isoformat(),
        "tables": {}
    }

    tables = {
        "sinistros": sinistros,
        "veiculos": veiculos,
        "vitimas": vitimas,
        "condutores": condutores,
        "atendimentos": atendimentos
    }

    for name, table in tables.items():

        log(f"🔍 Validando tabela: {name}")

        table_report = {
            "rows": int(table.shape[0]),
            "columns": int(table.shape[1]),
            "missing_values": validate_missing_values(table),
            "duplicate_validation":
                validate_duplicates(table)
        }

        # PK
        pk_name = f"{name[:-1]}_id"

        if pk_name in table.columns:

            table_report["primary_key_validation"] = (
                validate_primary_keys(
                    table,
                    pk_name
                )
            )

        # Datas
        if name == "sinistros":

            table_report["date_validation"] = (
                validate_dates(table)
            )

            table_report["boolean_validation"] = (
                validate_boolean_columns(table)
            )

        # FKs
        if name != "sinistros":

            table_report["foreign_key_validation"] = (
                validate_foreign_keys(
                    table,
                    sinistros,
                    "sinistro_id"
                )
            )

        # Idades
        for col in table.columns:

            if "idade" in col:

                table_report[f"age_validation_{col}"] = (
                    validate_age_range(
                        table,
                        col
                    )
                )

        report["tables"][name] = table_report

    return report


# =========================================================
# EXPORTAÇÃO
# =========================================================

def save_json_report(report):

    output = VALIDATED_DIR / "quality_report.json"

    with open(output, "w", encoding="utf-8") as f:

        json.dump(
            report,
            f,
            ensure_ascii=False,
            indent=4
        )

    log(f"\n📝 Relatório salvo: {output.name}")


def save_summary_csv(report):

    rows = []

    for table_name, table_data in report["tables"].items():

        rows.append({
            "table": table_name,
            "rows": table_data["rows"],
            "columns": table_data["columns"]
        })

    summary = pd.DataFrame(rows)

    output = VALIDATED_DIR / "quality_summary.csv"

    summary.to_csv(
        output,
        index=False,
        encoding="utf-8"
    )

    log(f"📄 Sumário salvo: {output.name}")


# =========================================================
# PIPELINE PRINCIPAL
# =========================================================

def main():

    print("\n==============================")
    print("ETL — ETAPA 4: VALIDAÇÃO")
    print("==============================\n")

    ensure_directories()

    # reset log
    with open(
        VALIDATED_DIR / "validation.log",
        "w",
        encoding="utf-8"
    ) as f:

        f.write("VALIDATION LOG\n\n")

    # carregar tabelas
    sinistros = load_csv(SINISTROS_FILE)

    veiculos = load_csv(VEICULOS_FILE)

    vitimas = load_csv(VITIMAS_FILE)

    condutores = load_csv(CONDUTORES_FILE)

    atendimentos = load_csv(ATENDIMENTOS_FILE)

    # gerar relatório
    report = build_quality_report(
        sinistros,
        veiculos,
        vitimas,
        condutores,
        atendimentos
    )

    # exportar
    save_json_report(report)

    save_summary_csv(report)

    print("\n==============================")
    print("VALIDAÇÃO FINALIZADA")
    print("==============================\n")

    print(f"📁 Arquivos exportados em:")
    print(f"→ {VALIDATED_DIR}")

    print("\n✔ Processo concluído com sucesso.\n")


# =========================================================
# EXECUÇÃO
# =========================================================

if __name__ == "__main__":
    main()