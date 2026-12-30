#!/usr/bin/env python3
"""
Etapa 3: compara uma edição com as notas que o site publicou em março de 2026.

    python scripts/03_comparar.py 2021-2025

As diferenças são registradas, não corrigidas: a nota oficial é a da edição.

Saída: data/comparacao/<edição>/
"""

import argparse
from collections import Counter

from isve import (AUXILIARES, COMPARACAO, EDICOES, SINISTROS_CSV, edicoes, escolas_do_site,
                  faixa, gravar, gravar_json, ler)

# As contagens por rua do site só batem com o dataset sem estas duas planilhas
# da STTP. É uma dedução pelos números, sem confirmação de quem fez o cálculo.
FORA_DO_SITE = {"BCO_JUL_DEZ", "BCO_FEV_27OUT_2025"}


def main():
    p = argparse.ArgumentParser(description="Compara uma edição com o site")
    p.add_argument("edicao", choices=edicoes())
    a = p.parse_args()
    cfg, pasta, saida = edicoes()[a.edicao], EDICOES / a.edicao, COMPARACAO / a.edicao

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
    for v in ler(AUXILIARES / "vias.csv"):
        nomes[v["rua_id"]] = v["nome_da_rua"]
        if v["site_nome_ligado"]:  # sem nome ligado, o site não somou a rua
            site[v["rua_id"]] += int(v["site_sinistros"])
            ligado.setdefault(v["rua_id"], []).append(v["site_nome_ligado"])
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
    publicado = {str(e["ORDEM"]): e for e in escolas_do_site()}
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
