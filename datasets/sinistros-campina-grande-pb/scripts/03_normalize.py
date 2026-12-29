#!/usr/bin/env python3
"""
ETL, etapa 3: normalização relacional e padronização de ruas e bairros.

Entrada: data/intermediate/sinistros_limpo.jsonl e veiculos_2023_limpo.json
Saída:   data/processed/*.csv e docs/correspondencia_ruas.csv
"""

import csv
import json
from collections import Counter
from datetime import UTC, datetime

from comum import DOCS_DIR, INTERMEDIATE_DIR, PROCESSED_DIR
from ruas import BAIRROS, padronizar

COLUNAS_SINISTROS = [
    "sinistro_id", "data_sinistro", "hora_sinistro", "dia", "mes", "ano",
    "dia_semana", "tipo_acidente", "causa_provavel", "fatores_contribuintes",
    "pavimento", "sinalizacao", "corredor", "corredor_padronizado", "via_2",
    "via_2_padronizada", "localizacao", "referencia_local", "bairro",
    "bairro_padronizado", "latitude", "longitude", "situacao_coordenada",
    "cruzamento", "primeiro_atendimento_local", "sinais_embriaguez",
    "houve_obito", "linha_repetida", "fonte_arquivo", "fonte_aba", "fonte_linha",
]
VEICULO = ["tipo_veiculo", "marca", "modelo", "cor"]


def valor(v):
    if v is None:
        return ""
    return int(v) if isinstance(v, float) and v.is_integer() else v


def gravar(caminho, colunas, linhas):
    with open(caminho, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(colunas)
        w.writerows([valor(x.get(c)) for c in colunas] for x in linhas)
    return {"linhas": len(linhas), "colunas": len(colunas), "campos": colunas}


def filhos(regs, campo, pk, ordem):
    linhas = []
    for r in regs:
        for x in r[campo]:
            linhas.append({**x, pk: len(linhas) + 1, "sinistro_id": r["sinistro_id"],
                           ordem: x["ordem"]})
    return linhas


def main():
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    with open(INTERMEDIATE_DIR / "sinistros_limpo.jsonl", encoding="utf-8") as f:
        regs = [json.loads(l) for l in f]

    nomes = [r[c] for r in regs for c in ("corredor", "via_2") if r[c]]
    mapa = padronizar(nomes)
    for r in regs:
        r["corredor_padronizado"] = mapa.get(r["corredor"], (None,))[0]
        r["via_2_padronizada"] = mapa.get(r["via_2"], (None,))[0]
        r["bairro_padronizado"] = BAIRROS.get(r["bairro"], r["bairro"])

    vitimas = filhos(regs, "vitimas", "vitima_id", "ordem_vitima")
    primeiro = {r["sinistro_id"]: r["primeiro_atendimento_local"] for r in regs}
    atendimentos = [
        {"atendimento_id": i, "sinistro_id": v["sinistro_id"],
         "ordem_vitima": v["ordem_vitima"], "tipo_atendimento": v["atendimento"],
         "primeiro_atendimento_local": primeiro[v["sinistro_id"]]}
        for i, v in enumerate((v for v in vitimas if v["atendimento"]), 1)]
    with open(INTERMEDIATE_DIR / "veiculos_2023_limpo.json", encoding="utf-8") as f:
        v2023 = json.load(f)

    P = PROCESSED_DIR
    tabelas = {
        "sinistros": gravar(P / "sinistros.csv", COLUNAS_SINISTROS, regs),
        "veiculos": gravar(P / "veiculos.csv",
                           ["veiculo_id", "sinistro_id", "ordem_veiculo", *VEICULO],
                           filhos(regs, "veiculos", "veiculo_id", "ordem_veiculo")),
        "vitimas": gravar(P / "vitimas.csv",
                          ["vitima_id", "sinistro_id", "ordem_vitima", "idade", "sexo",
                           "condicao", "atendimento", "codigo_atendimento"], vitimas),
        "condutores": gravar(P / "condutores.csv",
                             ["condutor_id", "sinistro_id", "ordem_condutor", "idade", "sexo"],
                             filhos(regs, "condutores", "condutor_id", "ordem_condutor")),
        "atendimentos": gravar(P / "atendimentos.csv",
                               ["atendimento_id", "sinistro_id", "ordem_vitima",
                                "tipo_atendimento", "primeiro_atendimento_local"], atendimentos),
        "veiculos_2023_sem_vinculo": gravar(
            P / "veiculos_2023_sem_vinculo.csv",
            ["id_acidente_origem", "data_sinistro", *VEICULO, "fonte_linha"], v2023),
    }
    freq = Counter(nomes)
    gravar(DOCS_DIR / "correspondencia_ruas.csv",
           ["nome_original", "nome_padronizado", "metodo", "ocorrencias"],
           [{"nome_original": o, "nome_padronizado": p, "metodo": m, "ocorrencias": freq[o]}
            for o, (p, m) in sorted(mapa.items(), key=lambda x: (x[1][0], x[0]))])
    with open(P / "metadata_normalize.json", "w", encoding="utf-8") as f:
        json.dump({"dataset": "sinistros-campina-grande-pb", "tabelas": tabelas,
                   "gerado_em": datetime.now(UTC).isoformat()},
                  f, ensure_ascii=False, indent=4)
    for n, t in tabelas.items():
        print(f"{n}: {t['linhas']} linhas")
    print("nomes de rua:", len(mapa), "->", len({p for p, _ in mapa.values()}))


if __name__ == "__main__":
    main()
