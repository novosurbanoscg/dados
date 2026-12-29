"""Padronização de nomes de ruas e bairros."""

import re
from collections import Counter, defaultdict
from difflib import SequenceMatcher

from comum import categoria

TIPOS = r"(?:RUA|R|AVENIDA|AVE|AV)"
# Travessas e praças ficam no nome: são outras vias, não a rua de mesmo nome.
# O nome completo é usado na saída. Os títulos não contam na comparação, porque
# a STTP ora escreve "FLORIANO PEIXOTO", ora "MARECHAL FLORIANO PEIXOTO".
ABREVIACOES = {
    "MAL": "MARECHAL", "JORN": "JORNALISTA", "DR": "DOUTOR", "DRA": "DOUTORA",
    "PROF": "PROFESSOR", "PROFA": "PROFESSORA", "ENG": "ENGENHEIRO",
    "PRES": "PRESIDENTE", "PREF": "PREFEITO", "DEP": "DEPUTADO", "SEN": "SENADOR",
    "GOV": "GOVERNADOR", "VER": "VEREADOR", "CEL": "CORONEL", "CAP": "CAPITAO",
    "GEN": "GENERAL", "TEN": "TENENTE", "DES": "DESEMBARGADOR", "ALM": "ALMIRANTE",
    "CONS": "CONSELHEIRO", "PE": "PADRE", "STA": "SANTA", "STO": "SANTO",
    "TRAV": "TRAVESSA", "TV": "TRAVESSA",
}
TITULOS = {
    "MARECHAL", "JORNALISTA", "DOUTOR", "DOUTORA", "PROFESSOR", "PROFESSORA",
    "ENGENHEIRO", "PRESIDENTE", "PREFEITO", "DEPUTADO", "SENADOR", "GOVERNADOR",
    "VEREADOR", "CORONEL", "CAPITAO", "GENERAL", "TENENTE", "DESEMBARGADOR",
    "ALMIRANTE", "CONSELHEIRO", "PADRE", "MAJOR", "COMERCIANTE",
}
PARTICULAS = {"DE", "DA", "DO", "DAS", "DOS", "E"}
NUMEROS = {"13": "TREZE", "15": "QUINZE", "7": "SETE"}


# Nomes incompletos ligados ao nome completo. Conferidos um a um pelo Coletivo
# Novos Urbanos em 29/12/2026: saem com o método "conferida" em
# docs/correspondencia_ruas.csv.
CONFERIDAS = {
    "DINAMERICA": "DINAMERICA ALVES CORREIA",
    "DINAMERICA CORREIA": "DINAMERICA ALVES CORREIA",
    "NOUJAIM HABIB": "CONSUL JOSEPH NOUJAIM HABIB NACAD",
    "CONSUL NOUJAIM HABIB NACAD": "CONSUL JOSEPH NOUJAIM HABIB NACAD",
    "CONSELHEIRO JOSEPH NOUJAIM HABIB MOUACAD": "CONSUL JOSEPH NOUJAIM HABIB NACAD",
    "PEDRO I": "DOM PEDRO I", "PEDRO II": "DOM PEDRO II",
    "RIO BRANCO": "BARAO RIO BRANCO",
    "APRIGIO NEPOMUCENO": "APRIGIO PEREIRA NEPOMUCENO",
    "PREFEITO SEVERINO CABRAL": "PREFEITO SEVERINO BEZERRA CABRAL",
    "FRANCISCO LOPES": "FRANCISCO LOPES DE ALMEIDA",
    "PEDRO OTAVIO DE FARIAS": "PEDRO OTAVIO DE FARIAS LEITE",
}

# Erros de digitação achados pela regra automática e conferidos um a um pelo
# Coletivo em 29/12/2026. Um par novo, fora desta lista, sai como "aproximada".
APROXIMADAS_CONFERIDAS = {
    ("ADHEMAR DE MAIA PAIVA", "CAPITAO ADEMAR DE MAIA PAIVA"),
    ("AGRIGIO PEREIRA NEPOMUCENO", "APRIGIO PEREIRA NEPOMUCENO"),
    ("AGUSTO SEVERIANO", "AUGUSTO SEVERIANO"),
    ("ASSIS CHATEUBRIAND", "JORNALISTA ASSIS CHATEAUBRIAND"),
    ("CONSUL JOSEPH NOUJAHIM HABIB NACAD", "CONSUL JOSEPH NOUJAIM HABIB NACAD"),
    ("DEPUTADO ALVARO GALDENCIO", "DEPUTADO ALVARO GAUDENCIO"),
    ("DOUTOR ACACIO FIGUEREDO", "DOUTOR ACACIO FIGUEIREDO"),
    ("DOUTOR EUPIDIO DE ALMEIDA", "DOUTOR ELPIDIO DE ALMEIDA"),
    ("ENGENHEIRO LORIVAL DE ANDRADE", "ENGENHEIRO LOURIVAL DE ANDRADE"),
    ("FELIX CAROILINO BARBOSA", "FELIX CAROLINO BARBOSA"),
    ("FERNANDES VIERA", "FERNANDES VIEIRA"),
    ("GASPARINI BARRETO", "GASPARINO BARRETO"),
    ("IRINEU JOFILLY", "IRINEU JOFFILY"),
    ("JAMILA ABRAHAO JORGE", "JAMILA ABRAAO JORGE"),
    ("JOAO WALIG", "JOAO WALLIG"),
    ("JOSE GONALVES DE LUCENA", "JOSE GONCALVES DE LUCENA"),
    ("JOSE SABASTIAO SILVA", "JOSE SEBASTIAO DA SILVA"),
    ("MONTEVIDEO", "MONTEVIDEU"),
    ("NADINHA GOES ALBUQUERQUE", "NAZINHA GOES ALBUQUERQUE"),
    ("OTACILIO NEPONUCENO", "OTACILIO NEPOMUCENO"),
    ("ROGRIGUES ALVES", "RODRIGUES ALVES"),
    ("SAGENTO EDSON SALES", "SARGENTO EDSON SALES"),
    ("SENADOR JOAO CAVALCANTI DE ARRUDA", "SENADOR JOAO CAVALCANTE DE ARRUDA"),
    ("TAVARES CAVALCANTI", "TAVARES CAVALCANTE"),
    ("TAVARES CAVALVANTE", "TAVARES CAVALCANTE"),
    ("TRES IRMAES", "TRES IRMAS"),
    ("VIGOLVINO VANDERLEY", "VIGOLVINO VANDERLEI"),
}


def nome_limpo(valor):
    """Sem acento, tipo de via, número do imóvel e abreviação."""
    n = categoria(valor)
    if not n:
        return None
    if re.search(r"\b(BR|PB) ?-?\d{3}\b", n):
        m = re.search(r"\b(BR|PB) ?-?(\d{3})\b", n)
        return f"{m[1]} {m[2]}"
    n = re.sub(r"\(.*?\)", " ", n)
    n = re.sub(r"^CRUZAMENTO COM A\s+", "", n)
    n = re.sub(r"\s+(?:EM FRENTE|CRUZAMENTO|PISTA LOCAL|S/?N)\b.*$", "", n)
    n = re.sub(rf"^(?:{TIPOS}\b[.:]?\s*)+(?=\S)", "", n)
    n = re.sub(r"[.,/-]+", " ", n)
    n = re.sub(r"\s+(?:N\s+)?\d{2,}\s*$", "", n) if not re.match(r"^\d", n) and "PAPA" not in n else n
    p = [ABREVIACOES.get(x, x) for x in n.split()]
    if len(p) > 1 and p[0] in NUMEROS:
        p[0] = NUMEROS[p[0]]
    return " ".join(p) or None


def chave(nome):
    """Forma usada só para comparar."""
    p = [x for x in nome.split() if x not in TITULOS and x not in PARTICULAS]
    return " ".join(p) if p else nome


def parecidas(a, b):
    """Erro de digitação: mesmo número de palavras e só uma um pouco diferente."""
    x, y = a.split(), b.split()
    if len(x) != len(y) or any(c.isdigit() for c in a + b):
        return False
    dif = [(i, j) for i, j in zip(x, y) if i != j]
    if len(dif) != 1:
        return False
    i, j = dif[0]
    if min(len(i), len(j)) < 5 or i[0] != j[0]:
        return False
    # Terminação A/O costuma separar nomes de pessoas (FRANCISCO e FRANCISCA).
    if i[:-1] == j[:-1] and {i[-1], j[-1]} == {"A", "O"}:
        return False
    return SequenceMatcher(None, i, j).ratio() >= 0.85


def padronizar(valores):
    """
    Recebe todos os nomes, com repetição. Devolve {original: (padrão, método)}.
    'grafia' = só escrita, título ou abreviação; 'aproximada' = erro de digitação, sem revisão;
    'conferida' = nome incompleto ou erro de digitação, com revisão humana.
    """
    limpos = {v: nome_limpo(v) for v in set(valores)}
    freq = Counter(valores)
    grupos, peso = defaultdict(Counter), Counter()
    for v, n in limpos.items():
        if n:
            grupos[chave(n)][n] += freq[v]
            peso[chave(n)] += freq[v]
    destino = {}
    ordem = [k for k, _ in sorted(peso.items(), key=lambda x: (-x[1], x[0]))]
    for i, k in enumerate(ordem):
        for forte in ordem[:i]:
            # Só um nome bem mais frequente pode absorver outro.
            if forte not in destino and peso[forte] >= 3 * peso[k] and parecidas(k, forte):
                destino[k] = forte
                break
    saida = {}
    for v, n in limpos.items():
        if not n:
            continue
        k = chave(n)
        alvo = destino.get(k, k)
        # Nome mais usado; entre títulos, prefere o mais completo se for comum.
        opcoes = grupos[alvo]
        limite = max(opcoes.values()) * 0.2
        nome = max((o for o, q in opcoes.items() if q >= limite),
                   key=lambda o: (len(o.split()), opcoes[o], o))
        metodo = "aproximada" if k in destino else "grafia"
        if (n, nome) in APROXIMADAS_CONFERIDAS:
            metodo = "conferida"
        if nome in CONFERIDAS:
            nome, metodo = CONFERIDAS[nome], "conferida"
        saida[v] = (nome, metodo)
    return saida


BAIRROS = {
    "PRESIDENTE MEDICE": "PRESIDENTE MEDICI", "BODONCONGO": "BODOCONGO",
    "LEBERDADE": "LIBERDADE", "LAURITZENA": "LAURITZEN", "LAURITIZEN": "LAURITZEN",
    "ACACIO FIGUEREDO": "ACACIO FIGUEIREDO", "TRES IRMAES": "TRES IRMAS",
    "PALMEIRAS": "PALMEIRA", "QUARENTA": "JARDIM QUARENTA",
    "ALUISIO CAMPOS": "ALUIZIO CAMPOS", "COMPLEXO ALUISIO CAMPOS": "ALUIZIO CAMPOS",
    "COMPLEXO ALUIZIO CAMPOS": "ALUIZIO CAMPOS", "BAIRRO DAS CIDADES": "CIDADES",
    "DAS CIDADES": "CIDADES", "BAIRRO DAS NACOES": "NACOES",
    "BAIRRO BELAGIO": "BELAGIO",
}
