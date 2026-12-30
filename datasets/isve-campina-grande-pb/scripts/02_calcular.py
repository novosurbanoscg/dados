#!/usr/bin/env python3
"""
Etapa 2: calcula uma edição do ISVE.

    python scripts/02_calcular.py 2021-2025

Liga cada sinistro do período a uma rua do mapa, soma os sinistros das ruas a
até 150 m de cada escola e calcula a nota. Uma edição já publicada não é
sobrescrita se os dados de entrada mudarem: crie outra em edicoes.json, ou use
--refazer antes da publicação.

Saída: data/edicoes/<edição>/
"""

import argparse
import json
import sys
from collections import Counter, defaultdict

from shapely.geometry import Point

from isve import (AUXILIARES, DECISOES, EDICOES, ESCOLAS_CSV, PARA_METROS, PESOS, RAIO,
                   SINISTROS_CSV, VIAS, VIAS_CORRIGIDAS, calcular, edicoes, entorno, faixa, gravar,
                   gravar_json, ler, sha256, vias_do_mapa)
from ruas import CONFERIDAS, chave  # do dataset de sinistros; caminho incluído em isve.py

# Erro de digitação já registrado no README do dataset de escolas.
BAIRROS = {"MONTE C1ASTELO": "MONTE CASTELO"}


def ligar(nomes, vias, decisoes):
    """nome padronizado do sinistro -> (rua_id, método, conferência, motivo)."""
    por_chave = {}
    for v in vias:
        por_chave.setdefault(v["chave"], v["rua_id"])
    por_nome = {v["nome"]: v["rua_id"] for v in vias}
    saida = {}
    for n in nomes:
        d = decisoes.get(n)
        k = chave(CONFERIDAS.get(n, n))
        if d and d["decisao"] == "rejeitada":
            saida[n] = ("", "sem_rua_no_mapa", "", d["motivo"])
        elif d:
            saida[n] = (por_nome[d["via_do_mapa"]], "decisao", d["decisao"], d["motivo"])
        elif k in por_chave:
            saida[n] = (por_chave[k], "nome_igual", "automatica", "")
        else:
            saida[n] = ("", "sem_rua_no_mapa", "", "")
    return saida


def main():
    p = argparse.ArgumentParser(description="Calcula uma edição do ISVE")
    p.add_argument("edicao", choices=edicoes())
    p.add_argument("--refazer", action="store_true", help="sobrescreve a edição mesmo com entradas novas")
    a = p.parse_args()
    cfg, pasta = edicoes()[a.edicao], EDICOES / a.edicao

    entradas = {c.name: sha256(c) for c in (ESCOLAS_CSV, SINISTROS_CSV, VIAS, VIAS_CORRIGIDAS, DECISOES)}
    if (pasta / "edicao.json").exists() and not a.refazer:
        antes = json.loads((pasta / "edicao.json").read_text(encoding="utf-8"))["entradas_sha256"]
        mudou = [n for n in entradas if antes.get(n) != entradas[n]]
        if mudou:
            sys.exit(f"ERRO: a edição {a.edicao} foi feita com outra versão de {', '.join(mudou)}. "
                     "Crie uma edição nova em edicoes.json ou use --refazer.")

    vias = ler(AUXILIARES / "vias.csv")
    geom = {str(v["via_id"]): v["geom"] for v in vias_do_mapa()}
    for v in vias:
        v["geom"], v["classe"] = geom[v["via_id"]], int(v["classe"])
    nome_da_rua = {v["rua_id"]: v["nome_da_rua"] for v in vias}

    # ---------- sinistros por rua
    sinistros = [s for s in ler(SINISTROS_CSV) if cfg["inicio"] <= s["data_sinistro"] <= cfg["fim"]]
    vezes = Counter(s["corredor_padronizado"] for s in sinistros)
    decisoes = {d["nome_de_origem"]: d for d in ler(DECISOES) if d["tipo"] == "sinistro"}
    ligacao = ligar(vezes, vias, decisoes)
    gravar(pasta / "ligacao_ruas.csv", [
        {"nome_nos_sinistros": n, "sinistros": q, "rua_id": ligacao[n][0],
         "nome_da_rua": nome_da_rua.get(ligacao[n][0], ""), "metodo": ligacao[n][1],
         "conferencia": ligacao[n][2], "motivo": ligacao[n][3]}
        for n, q in sorted(vezes.items(), key=lambda x: (-x[1], x[0]))])
    por_rua, por_ano = Counter(), defaultdict(Counter)
    for s in sinistros:
        r = ligacao[s["corredor_padronizado"]][0]
        if r:
            por_rua[r] += 1
            por_ano[r][s["ano"]] += 1
    anos = sorted({s["ano"] for s in sinistros})
    gravar(pasta / "sinistros_por_rua.csv", [
        {"rua_id": r, "nome_da_rua": nome_da_rua[r], "sinistros": q, **{f"sinistros_{y}": por_ano[r][y] for y in anos}}
        for r, q in sorted(por_rua.items(), key=lambda x: (-x[1], int(x[0])))])

    # ---------- escolas
    escolas, trechos = [], []
    for e in ler(ESCOLAS_CSV):
        x = {"ordem": int(e["ordem"]), "tipologia": e["tipologia"].strip(), "unidade": e["unidade"].strip(),
             "bairro": BAIRROS.get(e["bairro"].strip(), e["bairro"].strip()),
             "latitude": e["latitude"], "longitude": e["longitude"], "alunos": int(e["número de alunos"])}
        escolas.append(x)
        if not e["latitude"]:
            x["situacao"] = "sem_coordenada"
            continue
        perto, metros = entorno(Point(PARA_METROS.transform(float(e["longitude"]), float(e["latitude"]))), vias)
        # Cada rua conta uma vez, mesmo que apareça no mapa com duas grafias.
        ruas = {v["rua_id"] for v in perto}
        x.update(situacao="com_nota" if perto else "sem_rua_no_mapa", ruas=len(perto), metros_de_rua=metros,
                 classe_maxima=max((v["classe"] for v in perto), default=0),
                 sinistros=sum(por_rua[r] for r in ruas))
        for r in sorted(ruas, key=lambda r: (-por_rua[r], int(r))):
            trechos.append({"ordem": x["ordem"], "unidade": x["unidade"], "rua_id": r, "nome_da_rua": nome_da_rua[r],
                            "classe": max(v["classe"] for v in perto if v["rua_id"] == r), "sinistros": por_rua[r]})
    calcular([x for x in escolas if x["situacao"] == "com_nota"])
    com_nota = sorted((x for x in escolas if x["situacao"] == "com_nota"), key=lambda x: x["isve"])
    for i, x in enumerate(com_nota, 1):
        x["posicao"] = i

    def fmt(v, casas):
        return "" if v is None else round(v, casas)

    gravar(pasta / "isve_escolas.csv", [
        {"edicao": a.edicao, "ordem": x["ordem"], "tipologia": x["tipologia"], "unidade": x["unidade"],
         "bairro": x["bairro"], "latitude": x["latitude"], "longitude": x["longitude"], "alunos": x["alunos"],
         "situacao": x["situacao"], "isve": fmt(x.get("isve"), 1),
         "faixa": faixa(round(x["isve"], 1)) if "isve" in x else "",
         "posicao": x.get("posicao", ""), "prioridade": fmt(x.get("prioridade"), 1),
         "sinistros": x.get("sinistros", ""), "ruas": x.get("ruas", ""),
         "metros_de_rua": fmt(x.get("metros_de_rua"), 1), "classe_maxima": x.get("classe_maxima", ""),
         **{c: fmt(x.get(c), 6) for c in ("parcela_sinistros", "parcela_hierarquia", "parcela_extensao", "parcela_alunos")}}
        for x in escolas])
    gravar(pasta / "escolas_ruas.csv", trechos)

    ligados = sum(por_rua.values())
    gravar_json(pasta / "edicao.json", {
        "edicao": a.edicao, **cfg, "raio_m": RAIO, "pesos": PESOS,
        "maiores_valores": {c: max(x[c] for x in com_nota) for c in ("sinistros", "metros_de_rua", "alunos")},
        "sinistros_no_periodo": len(sinistros), "sinistros_ligados_a_uma_rua": ligados,
        "sinistros_sem_rua_no_mapa": len(sinistros) - ligados,
        "situacao_das_escolas": dict(Counter(x["situacao"] for x in escolas)),
        "entradas_sha256": entradas})
    print(f"{a.edicao}: {len(com_nota)} notas, {ligados} de {len(sinistros)} sinistros ligados")


if __name__ == "__main__":
    main()
