"""Caminhos, leitura dos dados e a fórmula do ISVE, usados por todas as etapas."""

import csv
import hashlib
import json
import math
import sqlite3
import sys
from pathlib import Path

from pyproj import Transformer
from shapely import wkb
from shapely.geometry import Point

BASE = Path(__file__).resolve().parent.parent
DATASETS = BASE.parent
RAW = BASE / "data" / "raw"
AUXILIARES = BASE / "data" / "auxiliares"
EDICOES = BASE / "data" / "edicoes"
COMPARACAO = BASE / "data" / "comparacao"
ESCOLAS_CSV = (DATASETS / "escolas-municipais-campina-grande-pb" / "data"
               / "escolas-municipais-campina-grande.csv")
SINISTROS_CSV = (DATASETS / "sinistros-campina-grande-pb" / "data" / "processed"
                 / "sinistros.csv")
SITE_ESCOLAS = RAW / "escolas_isve_final.geojson"
SITE_VIAS = RAW / "vias_isve.gpkg"
DECISOES = AUXILIARES / "decisoes_ruas.csv"

# Arquivos copiados de novosurbanoscg/isve-campina-grande (iguais aos do commit
# 1f5f6b1, de 15/03/2026). O processamento para se eles mudarem.
SHA256_SITE = {
    "escolas_isve_final.geojson": "9eb149ddd25c924e35d8ab7fdeb084732b68d266e73afb6cbde5bc9789f2b527",
    "vias_isve.gpkg": "0efd2c59f0dd3e04a97bf94692ae8bfeb3b4156c838ae1ca331204ca9fcaa52f",
}

# A padronização dos nomes de rua é a mesma do dataset de sinistros.
sys.path.append(str(DATASETS / "sinistros-campina-grande-pb" / "scripts"))

RAIO = 150  # metros
PESOS = {"sinistros": 0.60, "hierarquia": 0.25, "extensao": 0.15}
CLASSES = 6  # a classe da rua, de 0 a 5, é dividida por 6
FAIXAS = [(20, "0 a 20"), (40, "20 a 40"), (60, "40 a 60"), (80, "60 a 80"), (101, "80 a 100")]

# SIRGAS 2000 em graus -> SIRGAS 2000 / UTM 25S em metros, a projeção do mapa.
PARA_METROS = Transformer.from_crs(4674, 31985, always_xy=True)
PARA_GRAUS = Transformer.from_crs(31985, 4674, always_xy=True)


def sha256(caminho):
    """Em arquivos de texto, ignora a quebra de linha, que o Git pode trocar no Windows."""
    dados = Path(caminho).read_bytes()
    if Path(caminho).suffix != ".gpkg":
        dados = dados.replace(b"\r\n", b"\n")
    return hashlib.sha256(dados).hexdigest()


def ler(caminho):
    with open(caminho, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def gravar(caminho, linhas):
    caminho.parent.mkdir(parents=True, exist_ok=True)
    with open(caminho, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(linhas[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(linhas)


def gravar_json(caminho, dados):
    caminho.parent.mkdir(parents=True, exist_ok=True)
    caminho.write_text(json.dumps(dados, ensure_ascii=False, indent=2) + "\n",
                       encoding="utf-8", newline="\n")


def edicoes():
    return json.loads((BASE / "edicoes.json").read_text(encoding="utf-8"))


def vias_do_site():
    """Ruas do mapa, com o traçado em metros."""
    db = sqlite3.connect(f"file:{SITE_VIAS}?mode=ro", uri=True)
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
    dados = json.loads(SITE_ESCOLAS.read_text(encoding="utf-8"))
    return [{**f["properties"], "ponto": Point(f["geometry"]["coordinates"])}
            for f in dados["features"]]


def entorno(ponto, vias):
    """Ruas que passam a até 150 m do ponto e os metros delas dentro do círculo."""
    circulo = ponto.buffer(RAIO)
    perto = [v for v in vias if v["geom"].distance(ponto) <= RAIO]
    return perto, sum(v["geom"].intersection(circulo).length for v in perto)


def calcular(escolas):
    """
    Acrescenta as parcelas, o ISVE e a prioridade a cada escola. Cada uma traz
    sinistros, classe_maxima, metros_de_rua e alunos. Sinistros, metros e alunos
    entram em log(1 + x), divididos pelo maior valor da rede nesta edição.
    """
    maior = {c: max(math.log1p(e[c]) for e in escolas)
             for c in ("sinistros", "metros_de_rua", "alunos")}
    for e in escolas:
        e["parcela_sinistros"] = math.log1p(e["sinistros"]) / maior["sinistros"]
        e["parcela_hierarquia"] = e["classe_maxima"] / CLASSES
        e["parcela_extensao"] = math.log1p(e["metros_de_rua"]) / maior["metros_de_rua"]
        e["parcela_alunos"] = math.log1p(e["alunos"]) / maior["alunos"]
        e["risco"] = (PESOS["sinistros"] * e["parcela_sinistros"]
                      + PESOS["hierarquia"] * e["parcela_hierarquia"]
                      + PESOS["extensao"] * e["parcela_extensao"])
        e["isve"] = 100 * (1 - e["risco"])
        e["prioridade"] = 100 * e["risco"] * (0.5 + 0.5 * e["parcela_alunos"])
    return escolas


def faixa(isve):
    return next(nome for limite, nome in FAIXAS if isve < limite)
