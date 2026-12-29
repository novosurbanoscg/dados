#!/usr/bin/env python3
"""
ETL, etapa 2: limpeza.

Cada formato entregue pela STTP tem um leitor próprio, e todos devolvem os
mesmos campos. Um leitor que não encontra a coluna esperada interrompe o
processo, em vez de gravar valores falsos.

Entrada: data/intermediate/extraido/<fonte>.csv
Saída:   data/intermediate/sinistros_limpo.jsonl e metadata_clean.json
"""

import csv
import json
import re
from collections import Counter
from datetime import UTC, datetime

from comum import (COLUNA_LINHA, EXTRAIDO_DIR, FONTES, INTERMEDIATE_DIR,
                   categoria, data, hora, idade, numero, texto)

DIAS = ["segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo"]

TIPO_VEICULO = {
    "MOTO": "MOTOCICLETA", "CARRO": "AUTOMOVEL", "BIKE": "BICICLETA",
    "CAMINHONETE/NETA": "CAMINHONETE", "CAMIONETA": "CAMINHONETE",
    "AUTOMVEL": "AUTOMOVEL", "UTILITARIO(EX: AMBULANCIA": "UTILITARIO",
    "UTILITARIO (EX. AMBULANCIA)": "UTILITARIO",
}
PAVIMENTO = {
    "ASFALTO": "asfalto", "PARALELEPIPEDO": "paralelepipedo",
    "PARALELEPIPADO": "paralelepipedo", "NAO PAVIMENTADO": "nao_pavimentado",
    "AREIA": "nao_pavimentado",
}
TIPO_ACIDENTE = {"COLISAO OBJETO": "COLISAO OBJETO FIXO"}
CONDICAO = {
    "CICISTA": "CICLISTA", "CILCISTA": "CICLISTA",
    "PILITO BICICLETA": "CICLISTA", "CONDUTOR DA BIKE": "CICLISTA",
}
SEXO = {"M": "MASCULINO", "F": "FEMININO", "MASCULINO": "MASCULINO",
        "FEMININO": "FEMININO"}
CAUSA = {
    "FALTA DE DISTANCIA ENTRE OS VEICULOS": "FALTA DE DISTANCIA ENTRE VEICULOS",
    "FALTA DE DISTANCIA DE SEGURANCA": "FALTA DE DISTANCIA ENTRE VEICULOS",
    "ALCOOL": "INGESTAO DE ALCOOL",
}


def mapear(valor, mapa):
    c = categoria(valor)
    return mapa.get(c, c)


def causas(*valores):
    vistas = []
    for v in valores:
        for parte in (texto(v) or "").split(","):
            c = mapear(parte, CAUSA)
            if c and c not in vistas:
                vistas.append(c)
    return ", ".join(vistas) or None


def veiculo(tipo, marca=None, modelo=None, cor=None):
    v = {"tipo_veiculo": mapear(tipo, TIPO_VEICULO), "marca": categoria(marca),
         "modelo": categoria(modelo), "cor": categoria(cor)}
    return v if any(v.values()) else None


def condicao_vitima(valor):
    """Reduz a categorias; textos livres sobre a vítima não são publicados."""
    c = mapear(valor, CONDICAO)
    if c is None:
        return None
    if re.search(r"\b(BIKE|BICICLETA|CICLISTA)\b", c):
        return "CICLISTA"
    achadas = [x for x in ("CONDUTOR", "PASSAGEIRO", "PEDESTRE")
               if re.search(rf"\b{x}\b", c)]
    return ", ".join(achadas) or None


def pessoa_vitima(idade_, sexo, condicao, atendimento, codigo=None):
    v = {"idade": idade(idade_), "sexo": SEXO.get(categoria(sexo)),
         "condicao": condicao_vitima(condicao),
         "atendimento": categoria(atendimento), "codigo_atendimento": codigo}
    return v if any(v.values()) else None


def pessoa_condutor(idade_, sexo):
    # Condutores com 1 ano na origem são preenchimento de formulário.
    v = {"idade": idade(idade_, minimo=5), "sexo": SEXO.get(categoria(sexo))}
    return v if any(v.values()) else None


def numerar(itens):
    """Mantém a posição do registro na origem e descarta posições vazias."""
    return [{"ordem": i, **x} for i, x in enumerate(itens, 1) if x]


def lista(valor, n):
    """Separa 'A, B' por posição. Posições vazias são preservadas."""
    partes = [p.strip() for p in str(valor or "").split(",")]
    return (partes + [None] * n)[:max(n, len(partes))]


def coordenada(lat, lon):
    """
    Recoloca a vírgula decimal perdida (-72206233 -> -7.2206233) e só aceita
    pontos na região de Campina Grande. Devolve (lat, lon, situação).
    """
    a, b = numero(lat), numero(lon)
    if not a and not b:
        return None, None, "ausente"
    if not a or not b:
        return None, None, "invalida"

    def ajustar(n, inteiros, minimo, maximo):
        if minimo <= n <= maximo:
            return n, False
        d = f"{abs(n):.0f}"
        r = -float(f"{d[:inteiros]}.{d[inteiros:] or 0}")
        return (r, True) if n < 0 and minimo <= r <= maximo else (None, False)

    x, fx = ajustar(a, 1, -7.45, -7.05)
    y, fy = ajustar(b, 2, -36.2, -35.7)
    if x is None or y is None:
        return None, None, "invalida"
    if round(x, 5) == -7.23072 and round(y, 4) == -35.8817:
        return None, None, "ponto_padrao"
    return round(x, 7), round(y, 7), "recuperada" if fx or fy else "original"


def ler_2021_2022(r):
    cruz = numero(r["CRUZAMENTO"])
    vitimas = [pessoa_vitima(r[f"IDADE VITIMA {i}"], r[f"SEXO VITIMA {i}"],
                             r[f"CONDICOES DA VITIMA {i}"],
                             r[f"ATENDIMENTO A VITIMA {i}"]) for i in (1, 2, 3)]
    return {
        "data": r["DATA DO ACIDENTE"], "hora": r["HORARIO DO SINISTRO"],
        "tipo": r["TIPO DE ACIDENTE"], "causa": causas(r["PROVAVEIS CAUSAS"]),
        "pavimento": r["PAVIMENTO"], "corredor": r["CORREDOR"],
        "localizacao": r["LOCALIZACAO"], "referencia": r["REFERENCIA"],
        "bairro": r["BAIRRO"],
        # 1 = sim, vazio = não (ver docs/limitations.md). Outros números: nulo.
        "cruzamento": True if cruz == 1 else False if cruz is None else None,
        "primeiro_atendimento": numero(r["PRIMEIRO ATENDIMENTO NO LOCAL DA OCORRENCIA"]),
        "embriaguez": numero(r["SINAIS_EMBRIAGUES"]) == 1,
        "obito": numero(r["OBITO"]) == 1,
        "veiculos": [veiculo(r[f"VEICULOS ENVOLVIDOS [V {i}]"]) for i in (1, 2, 3, 4)],
        "vitimas": vitimas,
        "condutores": [pessoa_condutor(r[f"IDADE CONDUTOR {i}"], r[f"SEXO CONDUTOR {i}"])
                       for i in (1, 2, 3)],
    }


def ler_2023(r):
    return {
        "data": r["data"], "hora": r["hora"], "tipo": r["tipo_acidente"],
        "causa": causas(r["PROVAVEL_CAUSA"]), "pavimento": r["pavimento"],
        "corredor": r["rua1"], "via_2": r["rua 2"], "referencia": r["referencia"],
        "bairro": r["bairro"], "lat": r["lat"], "lon": r["longi"],
        "cruzamento": {1: True, 0: False}.get(numero(r["CRUZAMENTO"])),
        "obito": {"SIM": True, "NAO": False}.get(categoria(r["Obito"])),
    }


def ler_2024_jan_jul(r):
    vitimas = []
    for i, ci in ((1, "Idade"), (2, "Idade V2"), (3, "Idade V3")):
        s = "" if i == 1 else f" V{i}"
        grav, cond, codigo = r["Gravidade" + s], r["Condição da vítima" + s], None
        if grav in ("1", "2", "3"):  # códigos sem legenda da STTP
            grav, codigo = None, int(grav)
        elif grav in ("PEDESTRE", "PASSAGEIRO"):  # condição na coluna errada
            grav, cond = None, cond or grav
        vitimas.append(pessoa_vitima(r[ci], r[f"Gênero V{i}"], cond, grav, codigo))
    return {
        "data": r["Data"], "hora": r["Hora"], "tipo": r["TIPO DE ACIDENTE"],
        "causa": causas(r["Possivel causador"]), "pavimento": r["Pavimento"],
        "corredor": r["RUA 1"], "via_2": r["RUA 2"], "referencia": r["Referência"],
        "bairro": r["BAIRRO"],
        # A coluna de longitude repete a latitude: não há ponto utilizável.
        "lat": r["lat"], "lon": r["longi"],
        "veiculos": [veiculo(r[f"V{i} Marca/Modelo"]) for i in (1, 2, 3)],
        "vitimas": vitimas,
        "condutores": [pessoa_condutor(r[f"Idade C{i}"], r[f"Gênero C{i}"])
                       for i in (1, 2, 3)],
    }


def ler_2024_jul_dez(r):
    def colunas(*nomes):
        n = max(len(lista(r[c], 0)) for c in nomes)
        return zip(*(lista(r[c], n) for c in nomes))

    return {
        "data": r["Data Ocorrência"], "hora": r["Hora"], "tipo": r["Tipo de Acidente"],
        "causa": causas(r["Causas"]), "pavimento": r["Pavimento"],
        "sinalizacao": r["Sinalizações"], "corredor": r["LOCAL_1"],
        "via_2": r["LOCAL_2"], "referencia": r["Referência"], "bairro": r["Bairro"],
        "lat": r["Latitude"], "lon": r["Longitude"],
        "veiculos": [veiculo(*x) for x in colunas(
            "Tipo de Veículo", "Marca de Veículo", "Modelo de Veículo", "Cor de Veículo")],
        "vitimas": [pessoa_vitima(*x) for x in colunas(
            "Vítima Idade", "Vítima Sexo", "Condição Vítima", "Atendimento Vítima")],
        "condutores": [pessoa_condutor(*x) for x in colunas("Condutor Idade", "Condutor Sexo")],
    }


def ler_2025(r):
    def serie(nome):
        return [r[c] for c in r if c.startswith(nome + " ")]

    nv = sum(c.startswith("Tipo Veiculo ") for c in r)
    np = sum(c.startswith("Idade Vitima ") for c in r)
    return {
        "data": r["Data"], "hora": r["Hora"], "tipo": r["Tipo de sinistro"],
        "causa": causas(*serie("Fator Determinante")),
        "contribuintes": causas(*serie("Fator Contribuinte")),
        "pavimento": r["Pavimento Rua 1"], "sinalizacao": r["Sinalizacao Rua 1"],
        "corredor": r["Rua 1"], "via_2": r["Rua 2"], "bairro": r["Bairro"],
        "lat": r["Latitude"], "lon": r["Longitude"],
        "veiculos": [veiculo(r[f"Tipo Veiculo {i}"], r[f"Marca do Veiculo {i}"],
                             r[f"Modelo do Veiculo {i}"], r[f"Cor do Veiculo {i}"])
                     for i in range(1, nv + 1)],
        "vitimas": [pessoa_vitima(r[f"Idade Vitima {i}"], r[f"Sexo da Vitima {i}"],
                                  r[f"Condição Vitima {i}"], r[f"Atendimento da Vitima {i}"])
                    for i in range(1, np + 1)],
    }


LEITORES = {
    "2021_2022": ler_2021_2022, "2023": ler_2023,
    "2024_jan_jul": ler_2024_jan_jul, "2024_jul_dez": ler_2024_jul_dez,
    "2025_jan_fev": ler_2025, "2025_fev_out": ler_2025,
}


def montar(bruto, ident, arquivo, aba, linha):
    d = data(bruto["data"])
    if d is None:
        raise ValueError(f"{ident}, linha {linha}: data inválida {bruto['data']!r}")
    lat, lon, situacao = coordenada(bruto.get("lat"), bruto.get("lon"))
    vitimas = numerar(bruto.get("vitimas", []))
    obito = bruto.get("obito")
    if any("OBITO" in (v["atendimento"] or "") for v in vitimas):
        obito = True
    return {
        "data_sinistro": d.isoformat(), "hora_sinistro": hora(bruto["hora"]),
        "dia": d.day, "mes": d.month, "ano": d.year, "dia_semana": DIAS[d.weekday()],
        "tipo_acidente": mapear(bruto["tipo"], TIPO_ACIDENTE),
        "causa_provavel": bruto["causa"],
        "fatores_contribuintes": bruto.get("contribuintes"),
        "pavimento": PAVIMENTO.get(categoria(bruto["pavimento"]), "nao_informado"),
        "sinalizacao": ", ".join(sorted(set(filter(None, map(
            categoria, (bruto.get("sinalizacao") or "").split(",")))))) or None,
        "corredor": texto(bruto["corredor"]), "via_2": texto(bruto.get("via_2")),
        "localizacao": texto(bruto.get("localizacao")),
        "referencia_local": texto(bruto.get("referencia")),
        "bairro": categoria(bruto["bairro"]),
        "latitude": lat, "longitude": lon, "situacao_coordenada": situacao,
        "cruzamento": bruto.get("cruzamento"),
        "primeiro_atendimento_local": bruto.get("primeiro_atendimento"),
        "sinais_embriaguez": bruto.get("embriaguez"), "houve_obito": obito,
        "fonte_arquivo": arquivo, "fonte_aba": aba, "fonte_linha": linha,
        "veiculos": numerar(bruto.get("veiculos", [])), "vitimas": vitimas,
        "condutores": numerar(bruto.get("condutores", [])),
    }


def ler_csv(ident):
    with open(EXTRAIDO_DIR / f"{ident}.csv", encoding="utf-8", newline="") as f:
        leitor = csv.reader(f)
        cab = next(leitor)
        for linha in leitor:
            if linha[1:] == cab[1:]:  # cabeçalho repetido no meio da aba
                continue
            yield {c: v or None for c, v in zip(cab, linha, strict=True)}


def main():
    registros, resumo = [], Counter()
    for ident, arquivo, aba in FONTES:
        if ident not in LEITORES:
            continue
        vistos = set()
        for r in ler_csv(ident):
            linha = int(r.pop(COLUNA_LINHA))
            reg = montar(LEITORES[ident](r), ident, arquivo, aba, linha)
            chave = tuple(r.values())
            reg["linha_repetida"] = chave in vistos
            vistos.add(chave)
            registros.append({"sinistro_id": len(registros) + 1, **reg})
            resumo[ident] += 1
    with open(INTERMEDIATE_DIR / "sinistros_limpo.jsonl", "w", encoding="utf-8",
              newline="\n") as f:
        for reg in registros:
            f.write(json.dumps(reg, ensure_ascii=False) + "\n")

    veiculos = []
    for r in ler_csv("2023_veiculos"):
        v = veiculo(r["tipo"], r["marca"], r["modelo"], r["cor"])
        if v:
            veiculos.append({"id_acidente_origem": int(r["id_acidente"]),
                             "data_sinistro": data(r["data_ocorrido"]).isoformat(),
                             **v, "fonte_linha": int(r[COLUNA_LINHA])})
    with open(INTERMEDIATE_DIR / "veiculos_2023_limpo.json", "w", encoding="utf-8",
              newline="\n") as f:
        json.dump(veiculos, f, ensure_ascii=False, indent=0)

    with open(INTERMEDIATE_DIR / "metadata_clean.json", "w", encoding="utf-8") as f:
        json.dump({"dataset": "sinistros-campina-grande-pb", "linhas": len(registros),
                   "linhas_por_fonte": resumo, "veiculos_2023": len(veiculos),
                   "gerado_em": datetime.now(UTC).isoformat()},
                  f, ensure_ascii=False, indent=4)
    print(dict(resumo), "total", len(registros), "| veículos de 2023:", len(veiculos))


if __name__ == "__main__":
    main()
