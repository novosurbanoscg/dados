#!/usr/bin/env python3
"""
Etapa 1: prepara as ruas do mapa.

Junta em rua_id as grafias diferentes da mesma rua, pelo nome e pelas decisões
do tipo "mapa" em decisoes_ruas.csv.

Saída: data/auxiliares/vias.csv
"""

from isve import AUXILIARES, DECISOES, gravar, ler, vias_do_mapa
from ruas import CONFERIDAS, chave, nome_limpo  # do dataset de sinistros; caminho incluído em isve.py


def main():
    vias = vias_do_mapa()
    por_nome = {v["nome"]: v["via_id"] for v in vias}
    dono, por_chave = {}, {}
    for v in vias:
        limpo = nome_limpo(v["nome"]) or v["nome"]
        k = chave(CONFERIDAS.get(limpo, limpo))
        v["chave"] = k
        # "Rua Projetada" é nome provisório: cada uma é uma rua diferente.
        dono[v["via_id"]] = v["via_id"] if k == "PROJETADA" else por_chave.setdefault(k, v["via_id"])
    # Quem tinha a mesma chave da grafia juntada vai com ela.
    for d in ler(DECISOES):
        if d["tipo"] == "mapa" and d["decisao"] != "rejeitada":
            velho, novo = dono[por_nome[d["nome_de_origem"]]], dono[por_nome[d["via_do_mapa"]]]
            dono = {i: novo if r == velho else r for i, r in dono.items()}
    nome_da_via = {v["via_id"]: v["nome"] for v in vias}
    gravar(AUXILIARES / "vias.csv", [
        {"via_id": v["via_id"], "nome": v["nome"], "rua_id": dono[v["via_id"]],
         "nome_da_rua": nome_da_via[dono[v["via_id"]]], "chave": v["chave"],
         **{c: v[c] for c in ("classe", "tipo_osm", "tipos_osm", "velocidade_maxima", "superficie", "referencia")},
         "metros": round(v["geom"].length, 1)} for v in vias])
    print(f"{len(vias)} vias, {len(set(dono.values()))} ruas")


if __name__ == "__main__":
    main()
