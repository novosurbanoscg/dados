#!/usr/bin/env python3
"""
ETL, etapa 4: validação.

Confere a estrutura das tabelas e compara os totais com os valores contados
direto nos CSVs extraídos. Termina com erro se alguma conferência falhar.

Saída: data/validated/quality_report.json, quality_summary.csv, validation.log
"""

import csv
import json
import sys
from collections import Counter
from datetime import UTC, date, datetime

from comum import (EXTRAIDO_DIR, FONTES, PROCESSED_DIR, RAW_DIR,
                   SHA256_ORIGINAIS, VALIDATED_DIR, sha256)

TABELAS = {"sinistros": "sinistro_id", "veiculos": "veiculo_id", "vitimas": "vitima_id",
           "condutores": "condutor_id", "atendimentos": "atendimento_id",
           "veiculos_2023_sem_vinculo": None}


def ler(caminho):
    with open(caminho, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def main():
    VALIDATED_DIR.mkdir(parents=True, exist_ok=True)
    T = {n: ler(PROCESSED_DIR / f"{n}.csv") for n in TABELAS}
    B = {i: ler(EXTRAIDO_DIR / f"{i}.csv") for i, _, _ in FONTES}
    S = T["sinistros"]
    fonte = {(a, b): i for i, a, b in FONTES}
    por_id = {s["sinistro_id"]: s for s in S}
    itens = []

    def conferir(nome, obtido, esperado):
        itens.append({"conferencia": nome, "obtido": obtido, "esperado": esperado,
                      "ok": obtido == esperado})

    for nome, h in SHA256_ORIGINAIS.items():
        if (RAW_DIR / nome).exists():
            conferir(f"original intacto: {nome}", sha256(RAW_DIR / nome), h)

    # Estrutura
    for n, pk in TABELAS.items():
        if pk:
            conferir(f"{n}: chaves repetidas", len(T[n]) - len({r[pk] for r in T[n]}), 0)
        if pk and n != "sinistros":
            conferir(f"{n}: sem sinistro correspondente",
                     sum(r["sinistro_id"] not in por_id for r in T[n]), 0)
    for n in ("vitimas", "condutores", "veiculos"):
        pular = {TABELAS[n], "sinistro_id", "ordem_vitima", "ordem_condutor", "ordem_veiculo"}
        conferir(f"{n}: linhas vazias",
                 sum(not any(v for c, v in r.items() if c not in pular) for r in T[n]), 0)
    conferir("datas fora de 21/06/2021 a 27/10/2025",
             sum(not date(2021, 6, 21) <= date.fromisoformat(s["data_sinistro"])
                 <= date(2025, 10, 27) for s in S), 0)
    conferir("latitude sem longitude", sum(bool(s["latitude"]) != bool(s["longitude"])
                                           for s in S), 0)

    # Contagens refeitas a partir dos dados extraídos
    linhas = Counter(fonte[s["fonte_arquivo"], s["fonte_aba"]] for s in S)
    for i in linhas:
        cab = list(B[i][0])[1:]
        conferir(f"{i}: linhas", linhas[i],
                 sum([r[c] for c in cab] != cab for r in B[i]))

    def conta(i, coluna, valor):
        return sum(s[coluna] == valor for s in S
                   if fonte[s["fonte_arquivo"], s["fonte_aba"]] == i)

    b = B["2021_2022"]
    um = lambda r, c: r[c] == "1"
    conferir("2021_2022: óbitos", conta("2021_2022", "houve_obito", "True"),
             sum(um(r, "OBITO") or any("OBITO" in r[f"ATENDIMENTO A VITIMA {i}"]
                                       for i in (1, 2, 3)) for r in b))
    conferir("2021_2022: cruzamentos", conta("2021_2022", "cruzamento", "True"),
             sum(um(r, "CRUZAMENTO") for r in b))
    conferir("2021_2022: embriaguez", conta("2021_2022", "sinais_embriaguez", "True"),
             sum(um(r, "SINAIS_EMBRIAGUES") for r in b))
    conferir("2021_2022: asfalto", conta("2021_2022", "pavimento", "asfalto"),
             sum(r["PAVIMENTO"].strip() == "ASFALTO" for r in b))
    conferir("2023: óbitos", conta("2023", "houve_obito", "True"),
             sum(r["Obito"] == "SIM" for r in B["2023"]))
    conferir("2023: cruzamentos", conta("2023", "cruzamento", "True"),
             sum(um(r, "CRUZAMENTO") for r in B["2023"]))

    def filhos(tabela, i):
        return sum(fonte[por_id[r["sinistro_id"]]["fonte_arquivo"],
                         por_id[r["sinistro_id"]]["fonte_aba"]] == i for r in T[tabela])

    vazio = ("", "0", "N/A")
    vit = lambda r, i: any(r[c] not in vazio for c in (
        f"IDADE VITIMA {i}", f"SEXO VITIMA {i}", f"CONDICOES DA VITIMA {i}",
        f"ATENDIMENTO A VITIMA {i}"))
    conferir("2021_2022: vítimas", filhos("vitimas", "2021_2022"),
             sum(vit(r, i) for r in b for i in (1, 2, 3)))
    conferir("2021_2022: veículos", filhos("veiculos", "2021_2022"),
             sum(r[f"VEICULOS ENVOLVIDOS [V {i}]"] not in vazio for r in b for i in (1, 2, 3, 4)))
    b = B["2024_jul_dez"]
    conferir("2024_jul_dez: veículos", filhos("veiculos", "2024_jul_dez"),
             sum(len(r["Tipo de Veículo"].split(",")) for r in b if r["Tipo de Veículo"]))
    conferir("2024_jul_dez: vítimas", filhos("vitimas", "2024_jul_dez"),
             sum(len(r["Vítima Sexo"].split(",")) for r in b if r["Vítima Sexo"]))
    for i in ("2025_jan_fev", "2025_fev_out"):
        b = [r for r in B[i] if r["Data"] != "Data"]
        for tabela, col in (("veiculos", "Tipo Veiculo "), ("vitimas", "Sexo da Vitima ")):
            conferir(f"{i}: {tabela}", filhos(tabela, i),
                     sum(v not in vazio for r in b for c, v in r.items() if c.startswith(col)))

    falhas = [x for x in itens if not x["ok"]]
    relatorio = {
        "dataset": "sinistros-campina-grande-pb", "gerado_em": datetime.now(UTC).isoformat(),
        "conferencias": itens, "falhas": len(falhas),
        "sinistros_por_ano": Counter(s["ano"] for s in S),
        "linhas_repetidas_na_origem": sum(s["linha_repetida"] == "True" for s in S),
        "situacao_coordenada_por_ano": {
            a: Counter(s["situacao_coordenada"] for s in S if s["ano"] == a)
            for a in sorted({s["ano"] for s in S})},
        "vazios": {n: {c: sum(not r[c] for r in t) for c in t[0]} for n, t in T.items()},
    }
    with open(VALIDATED_DIR / "quality_report.json", "w", encoding="utf-8") as f:
        json.dump(relatorio, f, ensure_ascii=False, indent=4)
    with open(VALIDATED_DIR / "quality_summary.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["table", "rows", "columns"])
        w.writerows([n, len(t), len(t[0])] for n, t in T.items())
    log = [f"{'OK   ' if x['ok'] else 'FALHA'} {x['conferencia']}: "
           f"{x['obtido']} (esperado {x['esperado']})" for x in itens]
    log.append(f"{len(itens)} conferências, {len(falhas)} falhas")
    (VALIDATED_DIR / "validation.log").write_text("\n".join(log) + "\n", encoding="utf-8")
    print("\n".join(log))
    return 1 if falhas else 0


if __name__ == "__main__":
    sys.exit(main())
