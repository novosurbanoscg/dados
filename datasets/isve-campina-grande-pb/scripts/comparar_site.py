#!/usr/bin/env python3
"""
Opcional: compara uma edição com as notas do site do ISVE, de março de 2026.

    python scripts/comparar_site.py 2021-2025

Conferência interna do coletivo, que não faz parte do cálculo. Baixa os arquivos
do site, refaz com eles as notas publicadas, para conferir a fórmula, e compara
com a edição. Tudo fica em data/comparacao_site/, que o Git ignora.
"""

import argparse
import json
import sqlite3
import sys
import urllib.request
from collections import Counter

from shapely import wkb
from shapely.geometry import Point

from isve import (AUXILIARES, BASE, EDICOES, SINISTROS_CSV, calcular, edicoes, entorno, faixa,
                  gravar, gravar_json, ler, sha256)

PASTA = BASE / "data" / "comparacao_site"
# Commit fixo: se o site mudar, a comparação continua sendo com as mesmas notas.
ORIGEM = "https://raw.githubusercontent.com/novosurbanoscg/isve-campina-grande/16de1d4/public/dados/"
ARQUIVOS = {
    "escolas_isve_final.geojson": "9eb149ddd25c924e35d8ab7fdeb084732b68d266e73afb6cbde5bc9789f2b527",
    "vias_isve.gpkg": "cd97f5bce461d91e47cd502bfa64b4dbfe49dcc6831d79d03ed017fb21a47798",
}

# As contagens por rua do site só batem com o dataset sem estas duas planilhas
# da STTP. É uma dedução pelos números, sem confirmação de quem fez o cálculo.
FORA_DO_SITE = {"BCO_JUL_DEZ", "BCO_FEV_27OUT_2025"}


def baixar():
    PASTA.mkdir(parents=True, exist_ok=True)
    for nome, esperado in ARQUIVOS.items():
        if not (PASTA / nome).exists():
            with urllib.request.urlopen(ORIGEM + nome) as r:
                (PASTA / nome).write_bytes(r.read())
        if sha256(PASTA / nome) != esperado:
            sys.exit(f"ERRO: {nome} não é o arquivo esperado. Apague-o e rode de novo.")


def vias_do_site():
    db = sqlite3.connect(PASTA / "vias_isve.gpkg")
    db.row_factory = sqlite3.Row
    saida = []
    for r in db.execute("select * from vias_isve order by via_id"):
        b = r["geom"]
        # Cabeçalho do GeoPackage: 8 bytes mais o envelope, cujo tamanho vem nas flags.
        inicio = 8 + [0, 32, 48, 48, 64][(b[3] >> 1) & 7]
        saida.append({**dict(r), "geom": wkb.loads(bytes(b[inicio:]))})
    db.close()
    return saida


def escolas_do_site():
    dados = json.loads((PASTA / "escolas_isve_final.geojson").read_text(encoding="utf-8"))
    return [{**f["properties"], "ponto": Point(f["geometry"]["coordinates"])} for f in dados["features"]]


def controle(vias, site):
    """Refaz as notas só com os dados do site. Para com erro se alguma não bater."""
    contas = []
    for e in site:
        perto, metros = entorno(e["ponto"], vias)
        # O site somou só as ruas com nome ligado (nome_canonico).
        contas.append({"sinistros": sum(v["n_sinistros"] for v in perto if v["nome_canonico"]),
                       "classe_maxima": max((v["rank"] for v in perto), default=0),
                       "metros_de_rua": metros, "alunos": e["alunos"], "ruas": len(perto)})
    calcular(contas)
    pares = list(zip(contas, site))
    iguais = {"isve": sum(abs(c["isve"] - e["isve_0_100"]) <= 0.0501 for c, e in pares),
              "prioridade": sum(abs(c["prioridade"] - e["prioridade_0_100"]) <= 0.0501 for c, e in pares),
              "sinistros": sum(c["sinistros"] == e["sinistros_150m"] for c, e in pares),
              "ruas": sum(c["ruas"] == e["vias_150m"] for c, e in pares)}
    gravar_json(PASTA / "controle.json", {"escolas_no_site": len(site), "iguais_ao_site": iguais})
    print(f"controle: {iguais} de {len(site)}")
    if any(n != len(site) for n in iguais.values()):
        sys.exit("ERRO: a fórmula não reproduz as notas do site")


def main():
    p = argparse.ArgumentParser(description="Compara uma edição com o site")
    p.add_argument("edicao", choices=edicoes())
    a = p.parse_args()
    cfg, pasta, saida = edicoes()[a.edicao], EDICOES / a.edicao, PASTA / a.edicao
    baixar()
    vias, escolas = vias_do_site(), escolas_do_site()
    controle(vias, escolas)

    # ---------- sinistros por rua
    ligacao = {r["nome_nos_sinistros"]: r["rua_id"] for r in ler(pasta / "ligacao_ruas.csv")}
    total, novas = Counter(), Counter()
    fora = 0
    for s in ler(SINISTROS_CSV):
        if not cfg["inicio"] <= s["data_sinistro"] <= cfg["fim"]:
            continue
        r = ligacao[s["corredor_padronizado"]]
        fora += s["fonte_aba"] in FORA_DO_SITE
        if r:
            total[r] += 1
            novas[r] += s["fonte_aba"] in FORA_DO_SITE
    site, nomes, ligado = Counter(), {}, {}
    do_site = {str(v["via_id"]): v for v in vias}
    for v in ler(AUXILIARES / "vias.csv"):
        nomes[v["rua_id"]] = v["nome_da_rua"]
        s = do_site.get(v["via_id"])  # as vias acrescentadas na correção do mapa não existem no site
        if s and s["nome_canonico"]:  # sem nome ligado, o site não somou a rua
            site[v["rua_id"]] += s["n_sinistros"]
            ligado.setdefault(v["rua_id"], []).append(s["nome_canonico"])
    ruas = []
    for r in set(site) | set(total):
        resto = total[r] - novas[r] - site[r]
        ruas.append({"rua_id": r, "nome_da_rua": nomes[r], "nome_ligado_pelo_site": "; ".join(ligado.get(r, [])),
                     "sinistros_site": site[r], "sinistros_edicao": total[r], "diferenca": total[r] - site[r],
                     "das_planilhas_fora_do_site": novas[r], "de_ligacao_ou_limpeza": resto})
    ruas.sort(key=lambda x: (-abs(x["diferenca"]), int(x["rua_id"])))
    gravar(saida / "comparacao_ruas.csv", ruas)

    # ---------- escolas
    novas_escola = Counter()
    for t in ler(pasta / "escolas_ruas.csv"):
        novas_escola[t["ordem"]] += novas[t["rua_id"]]
    publicado = {str(e["ORDEM"]): e for e in escolas}
    linhas = []
    for e in ler(pasta / "isve_escolas.csv"):
        s = publicado.get(e["ordem"])
        x = {"ordem": e["ordem"], "unidade": e["unidade"], "situacao": e["situacao"],
             "isve_site": "", "isve_edicao": e["isve"], "diferenca_isve": "", "faixa_site": "",
             "faixa_edicao": e["faixa"], "mudou_de_faixa": "", "prioridade_site": "", "prioridade_edicao": e["prioridade"],
             "sinistros_site": "", "sinistros_edicao": e["sinistros"], "diferenca_sinistros": "",
             "das_planilhas_fora_do_site": "", "de_ligacao_ou_limpeza": "", "explicacao": "fora do site: sem coordenada"}
        linhas.append(x)
        if not s:
            continue
        x.update(isve_site=s["isve_0_100"], prioridade_site=s["prioridade_0_100"], sinistros_site=int(s["sinistros_150m"]))
        if e["situacao"] != "com_nota":
            x["explicacao"] = "nota 100 no site só por falta de rua mapeada"
            continue
        dif = int(e["sinistros"]) - x["sinistros_site"]
        n = novas_escola[e["ordem"]]
        x.update(diferenca_isve=round(float(e["isve"]) - s["isve_0_100"], 1), faixa_site=faixa(s["isve_0_100"]),
                 diferenca_sinistros=dif, das_planilhas_fora_do_site=n, de_ligacao_ou_limpeza=dif - n)
        x["mudou_de_faixa"] = "sim" if x["faixa_site"] != x["faixa_edicao"] else "nao"
        partes = []
        if n:
            partes.append("sinistros de planilhas que o site não incluiu")
        if dif - n:
            partes.append("ligação de ruas ou limpeza dos dados")
        x["explicacao"] = " e ".join(partes) or "mesmos sinistros; muda só o maior valor da rede"
    gravar(saida / "comparacao_escolas.csv", linhas)

    c = [x for x in linhas if x["diferenca_isve"] != ""]
    d = sorted(abs(x["diferenca_isve"]) for x in c)
    media = lambda campo: round(sum(float(x[campo]) for x in c) / len(c), 1)
    resumo = {
        "edicao": a.edicao, "escolas_comparadas": len(c),
        "isve_medio_site": media("isve_site"), "isve_medio_edicao": media("isve_edicao"),
        "diferenca_mediana": d[len(d) // 2], "diferenca_maxima": d[-1],
        "nota_a_ate_1_ponto": sum(x <= 1 for x in d), "nota_a_ate_5_pontos": sum(x <= 5 for x in d),
        "nota_menor": sum(x["diferenca_isve"] < 0 for x in c), "nota_igual": sum(x["diferenca_isve"] == 0 for x in c),
        "nota_maior": sum(x["diferenca_isve"] > 0 for x in c),
        "mudaram_de_faixa": sum(x["mudou_de_faixa"] == "sim" for x in c),
        "mesmo_numero_de_sinistros": sum(x["diferenca_sinistros"] == 0 for x in c),
        "sinistros_nas_planilhas_fora_do_site": fora,
        "por_faixa_site": dict(sorted(Counter(x["faixa_site"] for x in c).items())),
        "por_faixa_edicao": dict(sorted(Counter(x["faixa_edicao"] for x in c).items())),
    }
    gravar_json(saida / "resumo.json", resumo)
    print(resumo)


if __name__ == "__main__":
    main()
