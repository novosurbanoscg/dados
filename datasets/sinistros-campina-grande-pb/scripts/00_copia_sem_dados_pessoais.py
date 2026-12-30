#!/usr/bin/env python3
"""
ETL, etapa 0 (opcional): cópias dos originais sem placas, matrículas e dado sensível de saúde.

Só lê data/raw e pula os originais que não estiverem lá. Troca os textos direto no
XML do XLSX, para que todo o resto do arquivo fique igual, e confere o resultado
célula a célula.
"""

import re
import zipfile

import openpyxl

from comum import (A21, A23, A25, COPIA_DIR, RAW_DIR, REMOVIDO, SHA256_ORIGINAIS,
                   remover_pessoal, sha256)

TEXTOS = "xl/sharedStrings.xml"


def ler(caminho):
    livro = openpyxl.load_workbook(caminho)
    return {a.title: [list(l) for l in a.iter_rows(values_only=True)]
            for a in livro.worksheets}


def main():
    COPIA_DIR.mkdir(parents=True, exist_ok=True)
    for nome in (A21, A23, A25):
        origem = RAW_DIR / nome
        if not origem.exists():
            print(f"{nome}: original ausente em data/raw, cópia mantida")
            continue
        if sha256(origem) != SHA256_ORIGINAIS[nome]:
            raise SystemExit(f"O original {nome} foi alterado.")
        antes = ler(origem)
        pessoais, esperado = set(), 0
        for linhas in antes.values():
            for linha in linhas[1:]:
                for coluna, v in zip(linhas[0], linha):
                    if remover_pessoal(coluna, v) != v:
                        pessoais.add(v)
                        esperado += 1

        destino = COPIA_DIR / nome.replace(".xlsx", "_COPIA.xlsx")
        with zipfile.ZipFile(origem) as a, zipfile.ZipFile(
                destino, "w", zipfile.ZIP_DEFLATED) as b:
            for item in a.infolist():
                conteudo = a.read(item.filename)
                if item.filename == TEXTOS:
                    conteudo = re.sub(
                        r"(<t[^>]*>)([^<]*)(</t>)",
                        lambda m: m[1] + REMOVIDO + m[3] if m[2] in pessoais else m[0],
                        conteudo.decode("utf-8")).encode("utf-8")
                b.writestr(item, conteudo)

        depois = ler(destino)
        trocas = 0
        for aba, linhas in antes.items():
            for x, y in zip(linhas, depois[aba], strict=True):
                for coluna, v, w in zip(linhas[0], x, y, strict=True):
                    if v != w:
                        assert w == REMOVIDO == remover_pessoal(coluna, v), (aba, coluna)
                        trocas += 1
        assert trocas == esperado, (trocas, esperado)
        assert sha256(origem) == SHA256_ORIGINAIS[nome]
        print(f"{destino.name}: {trocas} células ocultadas, demais iguais")


if __name__ == "__main__":
    main()
