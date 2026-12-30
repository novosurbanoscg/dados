"""Caminhos, leitura dos dados e a fórmula do ISVE, usados por todas as etapas."""

import csv
import hashlib
import json
import math
import sys
from pathlib import Path

from pyproj import Transformer
from shapely import transform
from shapely.geometry import shape

BASE = Path(__file__).resolve().parent.parent
DATASETS = BASE.parent
RAW = BASE / "data" / "raw"
AUXILIARES = BASE / "data" / "auxiliares"
EDICOES = BASE / "data" / "edicoes"
ESCOLAS_CSV = (DATASETS / "escolas-municipais-campina-grande-pb" / "data"
               / "escolas-municipais-campina-grande.csv")
SINISTROS_CSV = (DATASETS / "sinistros-campina-grande-pb" / "data" / "processed"
                 / "sinistros.csv")
VIAS = RAW / "vias.geojson"
VIAS_CORRIGIDAS = AUXILIARES / "vias_corrigidas.geojson"
DECISOES = AUXILIARES / "decisoes_ruas.csv"

# A padronização dos nomes de rua é a mesma do dataset de sinistros.
sys.path.append(str(DATASETS / "sinistros-campina-grande-pb" / "scripts"))

RAIO = 150  # metros
PESOS = {"sinistros": 0.60, "hierarquia": 0.25, "extensao": 0.15}
CLASSES = 6  # a classe da rua, de 0 a 5, é dividida por 6
FAIXAS = [(20, "0 a 20"), (40, "20 a 40"), (60, "40 a 60"), (80, "60 a 80"), (101, "80 a 100")]

# SIRGAS 2000 em graus -> SIRGAS 2000 / UTM 25S em metros, a projeção do mapa.
PARA_METROS = Transformer.from_crs(4674, 31985, always_xy=True)


def sha256(caminho):
    """Ignora a quebra de linha, que o Git pode trocar no Windows."""
    return hashlib.sha256(Path(caminho).read_bytes().replace(b"\r\n", b"\n")).hexdigest()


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


def vias_do_mapa(caminhos=(VIAS, VIAS_CORRIGIDAS)):
    """Ruas do mapa, com o traçado em metros. As corrigidas substituem as originais de mesmo via_id."""
    vias = {}
    for caminho in caminhos:
        for f in json.loads(caminho.read_text(encoding="utf-8"))["features"]:
            vias[f["properties"]["via_id"]] = f
    return [{**f["properties"], "geom": transform(shape(f["geometry"]), PARA_METROS.transform, interleaved=False)}
            for f in vias.values()]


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
