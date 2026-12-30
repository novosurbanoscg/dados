#!/usr/bin/env python3
"""
Etapa 3: conferências de uma edição. Termina com erro se alguma falhar.

    python scripts/03_validar.py 2021-2025

Saída: data/validated/<edição>.log
"""

import argparse
import csv
import json
import math
import sys

from isve import (AUXILIARES, BASE, DECISOES, EDICOES, ESCOLAS_CSV, PESOS, SINISTROS_CSV,
                  VIAS, VIAS_CORRIGIDAS, edicoes, faixa, ler, vias_do_mapa)


def main():
    p = argparse.ArgumentParser(description="Confere uma edição do ISVE")
    p.add_argument("edicao", choices=edicoes())
    a = p.parse_args()
    cfg, pasta = edicoes()[a.edicao], EDICOES / a.edicao
    itens = []

    def conferir(nome, obtido, esperado):
        itens.append((obtido == esperado, f"{nome}: {obtido} (esperado {esperado})"))

    E, R = ler(pasta / "isve_escolas.csv"), ler(pasta / "escolas_ruas.csv")
    L, S = ler(pasta / "ligacao_ruas.csv"), ler(pasta / "sinistros_por_rua.csv")
    V = ler(AUXILIARES / "vias.csv")
    ficha = json.loads((pasta / "edicao.json").read_text(encoding="utf-8"))
    fonte = [s for s in ler(SINISTROS_CSV) if cfg["inicio"] <= s["data_sinistro"] <= cfg["fim"]]

    conferir("escolas na edição", len(E), len(ler(ESCOLAS_CSV)))
    conferir("escolas repetidas", len(E) - len({e["ordem"] for e in E}), 0)
    conferir("sinistros nas ligações", sum(int(x["sinistros"]) for x in L), len(fonte))
    conferir("sinistros ligados", sum(int(x["sinistros"]) for x in S),
             sum(int(x["sinistros"]) for x in L if x["rua_id"]))
    conferir("soma por ano igual ao total", sum(
        sum(int(v) for c, v in x.items() if c.startswith("sinistros_")) != int(x["sinistros"]) for x in S), 0)
    ruas = {v["rua_id"] for v in V}
    conferir("ligações para rua inexistente", sum(bool(x["rua_id"]) and x["rua_id"] not in ruas for x in L), 0)
    # As correções do mapa só redistribuem trechos: nenhuma via some e nenhum metro muda.
    originais, atuais = vias_do_mapa((VIAS,)), vias_do_mapa()
    conferir("vias do mapa original que sumiram", len({v["via_id"] for v in originais} - {v["via_id"] for v in atuais}), 0)
    conferir("metros de rua do mapa corrigido", round(sum(v["geom"].length for v in atuais)),
             round(sum(v["geom"].length for v in originais)))
    conferir("vias na tabela", len(V), len(atuais))
    decididos = {d["nome_de_origem"] for d in ler(DECISOES) if d["tipo"] == "sinistro"}
    conferir("decisões com nome que não existe nos sinistros",
             len(decididos - {s["corredor_padronizado"] for s in ler(SINISTROS_CSV)}), 0)

    com = [e for e in E if e["situacao"] == "com_nota"]
    conferir("escolas sem nota com ISVE preenchido", sum(e["isve"] != "" for e in E if e not in com), 0)
    conferir("notas fora de 0 a 100", sum(not 0 <= float(e["isve"]) <= 100 for e in com), 0)
    conferir("prioridades fora de 0 a 100", sum(not 0 <= float(e["prioridade"]) <= 100 for e in com), 0)
    conferir("faixa diferente da nota", sum(e["faixa"] != faixa(float(e["isve"])) for e in com), 0)

    # Refaz a nota só com as colunas publicadas, sem usar a função de cálculo.
    soma, classe = {}, {}
    for r in R:
        soma[r["ordem"]] = soma.get(r["ordem"], 0) + int(r["sinistros"])
        classe[r["ordem"]] = max(classe.get(r["ordem"], 0), int(r["classe"]))
    conferir("sinistros da escola diferentes da soma das ruas",
             sum(soma[e["ordem"]] != int(e["sinistros"]) for e in com), 0)
    conferir("classe máxima diferente das ruas", sum(classe[e["ordem"]] != int(e["classe_maxima"]) for e in com), 0)
    m = ficha["maiores_valores"]
    erros = 0
    for e in com:
        log = lambda c: math.log(1 + float(e[c])) / math.log(1 + m[c])
        risco = (PESOS["sinistros"] * log("sinistros") + PESOS["hierarquia"] * int(e["classe_maxima"]) / 6
                 + PESOS["extensao"] * log("metros_de_rua"))
        erros += abs(100 * (1 - risco) - float(e["isve"])) > 0.051
        erros += abs(100 * risco * (0.5 + 0.5 * log("alunos")) - float(e["prioridade"])) > 0.051
    conferir("notas ou prioridades que não fecham com as colunas", erros, 0)

    # Dicionário e metadados descrevem exatamente as colunas publicadas.
    dic = {}
    for d in ler(BASE / "docs" / "data_dictionary.csv"):
        dic.setdefault(d["Tabela"], []).append(d["Campo"])
    meta = json.loads((BASE / "metadata.json").read_text(encoding="utf-8"))
    for f in meta["data_files"]:
        if f["format"] != "CSV":
            continue
        with open(BASE / f["path"], encoding="utf-8", newline="") as arq:
            linhas = list(csv.reader(arq))
        nome = f["path"].split("/")[-1][:-4]
        conferir(f"metadados de {nome}", [c["name"] for c in f["schema"]] == linhas[0], True)
        conferir(f"dicionário de {nome}", dic.get(nome) == linhas[0], True)
        conferir(f"registros de {nome}", len(linhas) - 1, f["records"])

    falhas = sum(not ok for ok, _ in itens)
    texto = "\n".join(f"{'OK   ' if ok else 'FALHA'} {t}" for ok, t in itens)
    texto += f"\n{len(itens)} conferências, {falhas} falhas\n"
    destino = BASE / "data" / "validated" / f"{a.edicao}.log"
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(texto, encoding="utf-8", newline="\n")
    print(texto)
    sys.exit(1 if falhas else 0)


if __name__ == "__main__":
    main()
