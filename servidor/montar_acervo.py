"""Monta servidor/acervo (fotos leves sem fundo + catalogo.json) a partir do acervo de encartes. Só lê a pasta de origem."""
import json, re, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage

ORIGEM = Path(sys.argv[1] if __name__ == "__main__" and len(sys.argv) > 1 else r"D:\IMAGENS\ATACAREJO ANDRESA\ACERVO ENCARTES")
DESTINO = Path(__file__).parent / "acervo"
FORA = re.compile(r"^(personagem|cabecalho)|^(vinho-quinta-do-morgado-suave-750ml|desodorante-aerosol-monange-150ml)$")  # a mesma foto de outro item e um print de celular
# as opções numeradas viram um item para cada versão do produto
NOMES = {"desodorante-monange-150ml-1": "desodorante-monange-esporte-150ml", "desodorante-monange-150ml-2": "desodorante-monange-clinical-150ml", "desodorante-monange-150ml-3": "desodorante-monange-flor-de-lavanda-150ml",
         "hidratante-paixao-200ml-1": "hidratante-paixao-avela-200ml", "hidratante-paixao-200ml-2": "hidratante-paixao-tentadora-200ml", "hidratante-paixao-200ml-3": "hidratante-paixao-flor-de-baunilha-200ml",
         "limpador-casa-perfume-500ml-1": "limpador-casa-perfume-azul-500ml", "limpador-casa-perfume-500ml-2": "limpador-casa-perfume-branco-500ml", "limpador-casa-perfume-500ml-3": "limpador-casa-perfume-lilas-500ml",
         "sabonete-liquido-alyne-1l-1": "sabonete-liquido-alyne-morango-silvestre-1l", "sabonete-liquido-alyne-1l-2": "sabonete-liquido-alyne-campo-de-rosas-1l", "sabonete-liquido-alyne-1l-3": "sabonete-liquido-alyne-erva-doce-1l",
         "kit-laborene-sabonete-hidratante": "kit-laborene-maracuja-e-alecrim"}
# fundo difícil: o recorte foi feito à parte e já está pronto na pasta do site
PRONTAS = ("kit-laborene-maracuja-e-alecrim", "maionese-hellmanns-200g-sache", "zinebra-galia-960ml", "desodorante-monange-esporte-150ml", "desodorante-monange-flor-de-lavanda-150ml",
           "sabonete-liquido-alyne-morango-silvestre-1l", "sabonete-liquido-alyne-campo-de-rosas-1l", "sabonete-liquido-alyne-erva-doce-1l", "limpador-casa-perfume-branco-500ml")
ACENTOS = dict(p.split(":") for p in """acucar:açúcar agua:água sanitaria:sanitária feijao:feijão cafe:café oleo:óleo macarrao:macarrão sabao:sabão
po:pó flocao:flocão maca:maçã mamao:mamão melao:melão limao:limão pimentao:pimentão figado:fígado acem:acém linguica:linguiça suina:suína file:filé tilapia:tilápia
lactea:láctea triangulo:triângulo mao:mão cachaca:cachaça energetico:energético higienico:higiênico japones:japonês liquido:líquido intimo:íntimo panelaco:panelaço
avela:avelã lilas:lilás maracuja:maracujá hellmanns:Hellmann's betania:Betânia cancao:Canção vitoria:Vitória culinario:culinário maionese:maionese sache:sachê instantaneo:instantâneo galia:Gália sao:são braz:Braz
pilao:Pilão ype:Ypê tambau:Tambaú ecocucar:Ecoçúcar coracao:Coração vacuo:vácuo galinha:galinha itambe:Itambé paixao:Paixão perdigao:Perdigão ypioca:Ypióca damare:Damare mista:mista""".split())
# palavras que o cliente costuma escrever e que não estão no nome do arquivo
# com * a palavra também vale como nome principal do produto
EXTRAS = {"feijao-dona-de": "carioca", "cerveja": "lata", "flocao": "milho cuscuz floco", "goma-natural": "*tapioca", "sabao-assim": "pó", "cream-cracker": "*biscoito", "nescau": "*achocolatado",
          "agua-sanitaria": "*candida", "massa-p-lasanha": "*macarrão", "oleo-soja": "de", "caixa-bombom": "*bombom *chocolate", "coxa-sobrecoxa": "frango", "coxinha-da-asa": "frango", "mistura-lactea": "condensada",
          "file-de-peito": "frango", "empanado": "frango *nuggets", "vinho-quinta-do-morgado": "tinto suave", "panettone-bauducco-choco": "*chocottone chocolate", "zinebra": "*genebra", "redwave": "*energético red wave", "macarrao-instantaneo": "*miojo", "papel-higienico": "folha", "leite-betania": "caixa", "biscoito-sortido": "bolacha", "peru-perdigao-chester": "*chester",
          "margarina": "cremosa", "limpador": "*multiuso", "carne-de-hamburguer": "*hamburguer", "milho-verde": "conserva", "frutas-cristalizadas": "*fruta cristalizada"}
MEDIDAS = {"arroz-seu-arroz-parboilizado": "1kg", "acucar-coruripe-cristal": "1kg"}


def limpar(im, fino=False):
    """Devolve a foto recortada em transparência, ou None se o fundo não for liso e claro.
    fino: para fotos de loja em branco puro, protege a borda de embalagem clara (arroz, açúcar, leite)."""
    im = im.convert("RGBA"); im.thumbnail((900, 900))
    a = im.getchannel("A")
    if a.getextrema()[0] > 20:
        cor = np.asarray(im.convert("RGB")).astype(int); claro = cor.min(axis=2) > 230
        if np.concatenate([claro[0], claro[-1], claro[:, 0], claro[:, -1]]).mean() < .93: return None
        if fino and np.median(np.concatenate([cor[0], cor[-1], cor[:, 0], cor[:, -1]])) >= 254: claro = cor.min(axis=2) >= 251
        # só sai o branco ligado à borda; o branco de dentro da embalagem fica
        grupos, _ = ndimage.label(claro)
        fundo = np.isin(grupos, np.setdiff1d(np.concatenate([grupos[0], grupos[-1], grupos[:, 0], grupos[:, -1]]), [0]))
        if fino:  # fecha os dentes pequenos que sobrarem no contorno do produto
            r = 9; y, x = np.ogrid[-r:r + 1, -r:r + 1]
            fundo = ~ndimage.binary_closing(np.pad(~fundo, r), x * x + y * y <= r * r)[r:-r, r:-r] & fundo
        a = Image.fromarray(np.where(fundo, 0, 255).astype("uint8")).filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(.7)); im.putalpha(a)
    caixa = a.point(lambda v: 255 if v > 25 else 0).getbbox()
    if not caixa: return None
    im = im.crop(caixa); im.thumbnail((448, 448), Image.LANCZOS)
    return im


def preparar(f):
    if f.suffix.lower() not in (".png", ".jpg", ".jpeg", ".webp"): return None
    slug = re.sub(r"-(foto-usuario|c12)$", "", re.sub(r"-sem-fundo$", "", f.stem))
    if FORA.search(slug) or slug == "molho-de-tomate-tambau-300g-sache" and f.parent.name == "recortes": return None  # esse recorte é um prato, não o sachê
    slug = NOMES.get(slug, slug)
    if slug in PRONTAS: return None
    with Image.open(f) as im: return None if max(im.size) < 290 else (slug, limpar(im))


if __name__ == "__main__":
    DESTINO.mkdir(exist_ok=True)
    for f in DESTINO.glob("*.webp"):
        if f.stem not in PRONTAS: f.unlink()
    arquivos = [f for pasta in ("recortes", "originais") for f in sorted((ORIGEM / pasta).iterdir(), key=lambda f: (not f.stem.endswith("-sem-fundo"), f.name))]
    with ThreadPoolExecutor(8) as grupo: prontas = [x for x in grupo.map(preparar, arquivos) if x]
    escolhidas, fora = {}, [slug for slug, im in prontas if im is None]
    for slug, im in prontas:
        if im is not None: escolhidas.setdefault(slug, im)
    with ThreadPoolExecutor(8) as grupo: list(grupo.map(lambda x: x[1].save(DESTINO / f"{x[0]}.webp", quality=84, method=3), escolhidas.items()))
    catalogo = []
    for slug in sorted({*escolhidas, *(p for p in PRONTAS if (DESTINO / f"{p}.webp").exists())}):
        nome = " ".join(p if len(p) < 4 or p[0].isdigit() else p[0].upper() + p[1:] for p in (ACENTOS.get(p, p) for p in re.sub(r"-(natal|prato|tabua|\d+-(pacotes|caixas|garrafas|unidades|frascos|latas|barras|sabores))(?=-|$)", "", slug).split("-")))
        catalogo.append({"id": slug, "nome": nome[0].upper() + nome[1:], "medida": MEDIDAS.get(slug, ""), "extras": " ".join(v for k, v in EXTRAS.items() if slug.startswith(k))})
    (DESTINO / "catalogo.json").write_text(json.dumps(catalogo, ensure_ascii=False, indent=0), encoding="utf-8")
    print(len(catalogo), "fotos;", "sem uso:", ", ".join(sorted(set(fora) - set(escolhidas))))
