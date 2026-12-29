#!/usr/bin/env python3
"""
ETL, etapa 1: extração.

Converte cada aba dos XLSX em um CSV, sem interpretar os valores. Acrescenta o
número da linha no Excel e oculta placas e matrículas. Os originais só são lidos.

Entrada: data/raw (ou data/raw_sem_dados_pessoais, se o original não estiver lá)
Saída:   data/intermediate/extraido/<fonte>.csv e metadata_extract.json
"""

import csv
import json
from datetime import UTC, date, datetime, time

import openpyxl

from comum import (COLUNA_LINHA, COPIA_DIR, EXTRAIDO_DIR, FONTES,
                   INTERMEDIATE_DIR, RAW_DIR, REMOVIDO, SHA256_ORIGINAIS,
                   remover_pessoal, sha256)


def localizar(nome):
    original = RAW_DIR / nome
    if original.exists():
        if sha256(original) != SHA256_ORIGINAIS[nome]:
            raise SystemExit(f"{nome} difere do arquivo entregue pela STTP.")
        return original
    copia = COPIA_DIR / nome.replace(".xlsx", "_COPIA.xlsx")
    if copia.exists():
        return copia
    raise FileNotFoundError(nome)


def como_texto(v):
    if v is None:
        return ""
    if isinstance(v, (datetime, date, time)):
        return v.isoformat()
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return str(v)


def main():
    EXTRAIDO_DIR.mkdir(parents=True, exist_ok=True)
    livros, fontes = {}, []
    for ident, arquivo, aba in FONTES:
        if arquivo not in livros:
            caminho = localizar(arquivo)
            livros[arquivo] = openpyxl.load_workbook(caminho, data_only=True)
        linhas = list(livros[arquivo][aba].iter_rows(values_only=True))
        cab, n, ocultadas = linhas[0], 0, 0
        with open(EXTRAIDO_DIR / f"{ident}.csv", "w", encoding="utf-8", newline="") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow([COLUNA_LINHA, *cab])
            for num, linha in enumerate(linhas[1:], start=2):
                if all(v is None for v in linha):
                    continue
                limpa = [remover_pessoal(c, v) for c, v in zip(cab, linha)]
                ocultadas += sum(v == REMOVIDO for v in limpa)
                w.writerow([num, *map(como_texto, limpa)])
                n += 1
        fontes.append({
            "fonte": ident, "arquivo_original": arquivo, "aba": aba,
            "sha256_arquivo_original": SHA256_ORIGINAIS[arquivo],
            "linhas": n, "colunas": len(cab),
            "celulas_ocultadas": ocultadas, "nomes_colunas": list(cab),
        })
        print(f"{ident}: {n} linhas, {len(cab)} colunas")
    with open(INTERMEDIATE_DIR / "metadata_extract.json", "w", encoding="utf-8") as f:
        json.dump({"dataset": "sinistros-campina-grande-pb", "fontes": fontes,
                   "gerado_em": datetime.now(UTC).isoformat()},
                  f, ensure_ascii=False, indent=4)


if __name__ == "__main__":
    main()
