#!/usr/bin/env python3
"""
Etapa 1: dados auxiliares e controle.

Confere os arquivos copiados do site, refaz com eles as 147 notas publicadas e
exporta as ruas em formato aberto. Se uma nota não bater, para com erro: a
fórmula ou a leitura estaria errada.

Saída: data/auxiliares/vias.csv e vias.geojson, data/comparacao/controle.json
"""

import json
import re
import sys

from shapely import set_precision, transform
from shapely.geometry import mapping

from isve import (AUXILIARES, COMPARACAO, DECISOES, PARA_GRAUS, RAW, SHA256_SITE, calcular,
                   entorno, escolas_do_site, gravar, gravar_json, ler, sha256, vias_do_site)


def lista(valor):
    """No mapa, '[a,b]' ou '{a,b}' reúne os valores dos trechos da mesma rua."""
    itens = re.sub(r"[\[\]{}'\"]", "", str(valor or "")).split(",")
    return "; ".join(sorted({x.strip() for x in itens if x.strip()}))


def main():
    for nome, esperado in SHA256_SITE.items():
        if sha256(RAW / nome) != esperado:
            sys.exit(f"ERRO: {nome} mudou desde a cópia do site")

    vias, site = vias_do_site(), escolas_do_site()

    # Controle: mesma conta, só com os dados do site. O site somou os sinistros
    # apenas das ruas com nome ligado (nome_canonico), o que deixou de fora a
    # segunda grafia da Avenida Assis Chateaubriand.
    contas = []
    for e in site:
        perto, metros = entorno(e["ponto"], vias)
        contas.append({"ordem": e["ORDEM"], "sinistros": sum(v["n_sinistros"] for v in perto if v["nome_canonico"]),
                       "classe_maxima": max((v["rank"] for v in perto), default=0),
                       "metros_de_rua": metros, "alunos": e["alunos"], "ruas": len(perto)})
    calcular(contas)
    iguais = {"isve": 0, "prioridade": 0, "sinistros": 0, "ruas": 0}
    for c, e in zip(contas, site):
        iguais["isve"] += abs(c["isve"] - e["isve_0_100"]) <= 0.0501
        iguais["prioridade"] += abs(c["prioridade"] - e["prioridade_0_100"]) <= 0.0501
        iguais["sinistros"] += c["sinistros"] == e["sinistros_150m"]
        iguais["ruas"] += c["ruas"] == e["vias_150m"]
    gravar_json(COMPARACAO / "controle.json", {
        "descricao": "Conta refeita só com os dados do site. Todos os valores devem ser iguais ao total.",
        "escolas_no_site": len(site), "iguais_ao_site": iguais})
    if any(n != len(site) for n in iguais.values()):
        sys.exit(f"ERRO: o controle não reproduz o site: {iguais} de {len(site)}")

    # Ruas em formato aberto. rua_id junta as grafias da mesma rua.
    from ruas import CONFERIDAS, chave, nome_limpo
    por_nome = {v["name"]: v["via_id"] for v in vias}
    dono, por_chave = {}, {}
    for v in vias:
        limpo = nome_limpo(v["name"]) or v["name"]
        k = chave(CONFERIDAS.get(limpo, limpo))
        v["chave"] = k
        # "Rua Projetada" é nome provisório: cada uma é uma rua diferente.
        dono[v["via_id"]] = v["via_id"] if k == "PROJETADA" else por_chave.setdefault(k, v["via_id"])
    juncoes = {por_nome[d["nome_de_origem"]]: por_nome[d["via_do_mapa"]]
               for d in ler(DECISOES) if d["tipo"] == "mapa" and d["decisao"] != "rejeitada"}
    # Quem tinha a mesma chave da grafia juntada vai com ela.
    for de, para in juncoes.items():
        velho, novo = dono[de], dono[para]
        dono = {i: novo if r == velho else r for i, r in dono.items()}
    nome_da_via = {v["via_id"]: v["name"] for v in vias}
    linhas, feicoes = [], []
    for v in vias:
        linha = {"via_id": v["via_id"], "nome": v["name"], "rua_id": dono[v["via_id"]],
                 "nome_da_rua": nome_da_via[dono[v["via_id"]]], "chave": v["chave"],
                 "classe": v["rank"], "tipo_osm": v["highway_max"], "tipos_osm": lista(v["highway"]),
                 "velocidade_maxima": lista(v["maxspeed"]), "superficie": lista(v["surface"]),
                 "referencia": lista(v["ref"]), "metros": round(v["geom"].length, 1),
                 "site_nome_ligado": v["nome_canonico"] or "", "site_sinistros": v["n_sinistros"]}
        linhas.append(linha)
        graus = set_precision(transform(v["geom"], PARA_GRAUS.transform, interleaved=False), 1e-7, mode="pointwise")
        feicoes.append({"type": "Feature",
                        "properties": {c: linha[c] for c in ("via_id", "nome", "rua_id", "classe", "tipo_osm")},
                        "geometry": mapping(graus)})
    gravar(AUXILIARES / "vias.csv", linhas)
    with open(AUXILIARES / "vias.geojson", "w", encoding="utf-8", newline="\n") as f:
        f.write('{"type":"FeatureCollection","name":"vias","features":[\n')
        f.write(",\n".join(json.dumps(x, ensure_ascii=False, separators=(",", ":")) for x in feicoes))
        f.write("\n]}\n")
    print(f"controle: {iguais} de {len(site)}; {len(linhas)} vias, {len(set(dono.values()))} ruas")


if __name__ == "__main__":
    main()
