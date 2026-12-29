"""Acha no acervo a foto que combina com o nome que o cliente escreveu. Marca ou tamanho diferente não serve."""
import json, re, unicodedata
from difflib import SequenceMatcher
from pathlib import Path

PASTA = Path(__file__).parent / "acervo"
LIGACOES = set("de da do das dos com c p para e o a em ao na no por un und unid unidade kg quilo kilo g l lt ml cada".split())
# o cliente pode escrever e a foto não precisa ter
SOLTAS = set("pacote pct garrafa caixa cx lata pet vidro sache bandeja tradicional especial fardo congelado congelada resfriado resfriada fresco fresca tipo oferta grande".split())
SINONIMOS = {"bolacha": "biscoito", "panetone": "panettone", "refri": "refrigerante", "espaguetti": "espaguete", "spaghetti": "espaguete"}
# nomes que o cliente usa sozinhos: "Limão" é a fruta e nunca uma bebida de limão
FEIRA = "limao banana melancia manga morango maracuja coco pera ameixa pessego kiwi acerola caju abacate alface coentro couve repolho chuchu abobora jerimum macaxeira berinjela brocolis quiabo inhame".split()
MEDIDA = re.compile(r"(\d+(?:[.,]\d+)?)\s*(kg|gr?|ml|lt|litros?|l)\b")


def chave(nome):
    sem = unicodedata.normalize("NFD", nome); sem = "".join(c for c in sem if not unicodedata.combining(c)).lower()
    return re.sub(r"[^a-z0-9]+", " ", sem).strip()


def raiz(p):
    p = re.sub(r"(.)\1", r"\1", SINONIMOS.get(p, p))
    if len(p) > 3 and p.endswith("s"): p = p[:-1]
    return p[:-1] if len(p) > 4 and p[-1] in "ao" else p


def ler(nome):
    """(palavras em ordem, medida em g ou ml)"""
    sem = "".join(c for c in unicodedata.normalize("NFD", nome) if not unicodedata.combining(c)).lower().replace("'", "").replace("’", "")
    medida = None
    for n, u in MEDIDA.findall(sem):
        v = float(n.replace(",", ".")); medida = medida or (("ml", v * (1 if u == "ml" else 1000)) if u[0] in "ml" else ("g", v * (1000 if u == "kg" else 1)))
    palavras = [p for p in re.split(r"[^a-z0-9]+", MEDIDA.sub(" ", sem)) if p and p not in LIGACOES and not p.isdigit()]
    return palavras, medida


def sem_ordem(nome): return re.sub(r"^\d{1,2}\s*[.)]\s+(?=\S)", "", nome)  # "2. Cerveja" em lista numerada


def numeros(nome):
    """Quantidades que não são peso nem volume: 12 ovos não são 30 ovos."""
    sem = "".join(c for c in unicodedata.normalize("NFD", nome) if not unicodedata.combining(c)).lower()
    return sorted(re.findall(r"\d+", MEDIDA.sub(" ", sem_ordem(sem))))


def grupo(nome):
    """O mesmo produto escrito de outro jeito cai no mesmo grupo: 'Arroz Camil 1kg' e 'CAMIL ARROZ 1 KG'."""
    palavras, medida = ler(nome); uteis = [p for p in palavras if p not in ("pacote", "pct", "tipo", "oferta")] or palavras
    return " ".join(sorted({raiz(p) for p in uteis}) + numeros(nome)) + (f" {medida[1]:g}{medida[0]}" if medida else "") if uteis else chave(nome)


def item(id, nome, texto, extras=()):
    palavras, medida = ler(texto); cabecas = {raiz(palavras[0])} | {raiz(chave(e)) for e in extras if e[0] == "*"} if palavras else set()
    return {"id": id, "nome": nome, "palavras": {raiz(p) for p in palavras} | {raiz(chave(e)) for e in extras}, "proprias": {raiz(p) for p in palavras}, "cabecas": cabecas, "medida": medida}


class Acervo:
    def __init__(self):
        self.itens, self.cabecas = {}, {raiz(x) for x in FEIRA}
        for x in json.loads((PASTA / "catalogo.json").read_text(encoding="utf-8")):
            self.itens[x["id"]] = item(x["id"], x["nome"], x["id"].replace("-", " ") + " " + x["medida"], x["extras"].split())
            self.cabecas |= self.itens[x["id"]]["cabecas"]

    def achar(self, nome, mais=()):
        palavras, medida = ler(nome)
        if not palavras: return None
        melhor = None
        parecida = lambda a, b: a == b or (min(len(a), len(b)) > 4 and SequenceMatcher(None, a, b).ratio() >= .86)
        primeira = raiz(palavras[0])
        for x in [*mais, *self.itens.values()]:
            if any(parecida(primeira, c) for c in self.cabecas.union(*(m["cabecas"] for m in mais))) and not any(parecida(primeira, c) for c in x["cabecas"]): continue
            if not all(p in SOLTAS or any(parecida(raiz(p), q) for q in x["palavras"]) for p in palavras): continue
            if all(p in SOLTAS for p in palavras): continue
            igual = False
            if medida and x["medida"] and medida[0] == x["medida"][0]:
                if abs(medida[1] - x["medida"][1]) > .03 * medida[1]: continue
                igual = True
            pedidas = {raiz(p) for p in palavras}
            sobra = sum(not any(parecida(p, q) for q in pedidas) for p in x["proprias"] if p != "tradicional")
            nota = (sobra - 1.5 * igual, sum(not any(parecida(p, q) for q in x["proprias"]) for p in pedidas), len(x["id"]))
            if melhor is None or nota < melhor[0]: melhor = (nota, x)
        return melhor and melhor[1]
