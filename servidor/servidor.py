"""Servidor do MyEncartes.ia: entrega o site, guarda cadastros e pedidos e procura as fotos dos produtos."""
import base64, calendar, hashlib, hmac, io, json, os, re, secrets, sqlite3, sys, threading, time
from contextlib import contextmanager
from datetime import date, datetime, timedelta, timezone
from http.cookies import SimpleCookie
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit
import anthropic, openai
import ia, pagamento
from PIL import Image
from acervo import Acervo, PASTA, chave, grupo, item, numeros, sem_ordem
from montar_acervo import limpar

AQUI = Path(__file__).parent
SITE, DADOS = AQUI.parent / "site", Path(os.environ.get("MYENCARTES_DADOS", AQUI / "dados"))
PORTA = int(os.environ.get("PORT", 4175))
LIMITE, DURACAO = 2, 2 * 86400               # teste grátis: 2 encartes em 2 dias
BUSCAS_CLIENTE, BUSCAS_PLANO, BUSCAS_DIA = 48, 150, 150   # cada busca com a IA custa: teto no teste, por mês em um plano e por dia no site todo
PLANOS = {"Essencial": {"valor": 600, "semana": 3, "tamanhos": (12, 24)}, "Completo": {"valor": 800, "semana": 5, "tamanhos": (12, 24, 48)}}
FORMAS, TOLERANCIA = {"cartao": "CREDIT_CARD", "pix": "PIX"}, 3   # dias que o plano segue valendo depois do vencimento
HORA = timezone(timedelta(hours=-3))         # horário de Brasília e Fortaleza
OPCOES_PRODUTO, CONFERIR_DIA, ESPERA = 3, 200, 30   # fotos de clientes por produto; conferências da IA por dia; segundos antes de conferir
ACHADAS, OPCOES = DADOS / "achadas", DADOS / "opcoes"; ACHADAS.mkdir(parents=True, exist_ok=True); OPCOES.mkdir(exist_ok=True)
acervo, trava, tentativas, travas = Acervo(), threading.Lock(), {}, {}


class Erro(Exception):
    def __init__(self, texto, codigo=400): super().__init__(texto); self.codigo = codigo


@contextmanager
def banco():
    with trava:
        b = sqlite3.connect(DADOS / "myencartes.db", isolation_level=None); b.row_factory = sqlite3.Row
        try:
            b.execute("BEGIN IMMEDIATE"); yield b; b.execute("COMMIT")
        except BaseException:
            if b.in_transaction: b.execute("ROLLBACK")
            raise
        finally: b.close()


with banco() as b:
    for t in ("clientes(id INTEGER PRIMARY KEY, nome TEXT, mercado TEXT, telefone TEXT UNIQUE, senha TEXT, inicio REAL, perfil TEXT)", "sessoes(token TEXT PRIMARY KEY, cliente INTEGER, expira REAL)",
              "pedidos(id INTEGER PRIMARY KEY, cliente INTEGER, dados TEXT)", "fotos(cliente INTEGER, chave TEXT, valor TEXT, PRIMARY KEY(cliente, chave))",
              # assinaturas: criando, aberta, cancelada (vale até o fim do que foi pago) ou fora. Datas em AAAA-MM-DD
              "contratos(id INTEGER PRIMARY KEY, cliente INTEGER, ref TEXT, plano TEXT, valor REAL, forma TEXT, assinatura TEXT, estado TEXT, pago_ate TEXT, link TEXT, vence TEXT, quando REAL, conferido REAL DEFAULT 0)",
              "achadas(chave TEXT PRIMARY KEY, arquivo TEXT, nome TEXT, origem TEXT, quando REAL)", "buscas(cliente INTEGER, quando REAL)",
              # fotos que os clientes trocaram: espera (a IA ainda vai conferir), boa (está no acervo) ou fora
              "opcoes(id INTEGER PRIMARY KEY, grupo TEXT, pedido TEXT, nome TEXT, arquivo TEXT, marca TEXT, cliente INTEGER, quando REAL, estado TEXT, tentativas INTEGER DEFAULT 0, conferida REAL)"):
        b.execute("CREATE TABLE IF NOT EXISTS " + t)
    for coluna in ("quando REAL", "plano TEXT"):  # sem plano: encarte do teste grátis
        if coluna.split()[0] not in {x["name"] for x in b.execute("PRAGMA table_info(pedidos)")}: b.execute("ALTER TABLE pedidos ADD COLUMN " + coluna)


def texto(d, campo, maximo, falta):
    v = d.get(campo); v = v.strip() if isinstance(v, str) else ""
    if not v or len(v) > maximo: raise Erro(falta)
    return v


def telefone(v, falta="Confira o telefone com DDD."):
    n = re.sub(r"^55(?=\d{10,11}$)", "", re.sub(r"\D", "", v if isinstance(v, str) else ""))
    if not re.fullmatch(r"[1-9]{2}(9\d{8}|[2-5]\d{7})", n): raise Erro(falta)
    return n


def cifrar(senha, sal=None):
    sal = sal or secrets.token_bytes(16)
    return sal.hex() + ":" + hashlib.scrypt(senha.encode(), salt=sal, n=2**14, r=8, p=1).hex()


def abrir_sessao(b, cliente):
    token = secrets.token_urlsafe(32)
    b.execute("DELETE FROM sessoes WHERE expira<?", (time.time(),))
    b.execute("INSERT INTO sessoes VALUES(?,?,?)", (hashlib.sha256(token.encode()).hexdigest(), cliente, time.time() + 30 * 86400))
    return token


def estado(b, c):
    fotos = {f["chave"]: f["valor"] for f in b.execute("SELECT chave,valor FROM fotos WHERE cliente=?", (c["id"],))}
    nomes = {f"achadas/{a['arquivo']}": a["nome"] for a in b.execute("SELECT arquivo,nome FROM achadas")}
    nomes |= {f"acervo/{x['id']}.webp": x["nome"] for x in acervo.itens.values()}
    pedidos = [json.loads(p["dados"]) | {"plano": p["plano"] or ""} for p in b.execute("SELECT dados,plano FROM pedidos WHERE cliente=? ORDER BY id", (c["id"],))]
    boas = opcoes_boas(b); nomes |= {f"opcoes/{o['arquivo']}": o["nome"] for g in boas.values() for o in g}
    opcoes = {chave(n): [f"opcoes/{o['arquivo']}" for o in boas[grupo(n)]] for p in pedidos for n in map(nome_do_item, p["itens"]) if grupo(n) in boas}
    return {"mercado": c["mercado"], "inicio": c["inicio"] * 1000, "agora": time.time() * 1000, "perfil": json.loads(c["perfil"]) if c["perfil"] else None, "ia": ia.ligada(), "assinatura": situacao(b, c),
            "pedidos": pedidos, "opcoes": opcoes, "fotos": fotos, "nomes": {v: nomes[v] for v in [*fotos.values(), *(o for l in opcoes.values() for o in l)] if v in nomes}}


def hoje(): return datetime.now(HORA).date()


def mais_um_mes(d): a, m = d.year + d.month // 12, d.month % 12 + 1; return date(a, m, min(d.day, calendar.monthrange(a, m)[1]))


def plano_atual(b, c):
    """O contrato pago que vale hoje, ou None."""
    vale = [x for x in b.execute("SELECT * FROM contratos WHERE cliente=? AND estado IN ('aberta','cancelada') AND pago_ate IS NOT NULL", (c["id"],))
            if hoje() <= date.fromisoformat(x["pago_ate"]) + timedelta(days=TOLERANCIA if x["estado"] == "aberta" else 0)]
    return max(vale, key=lambda x: (x["valor"], x["pago_ate"]), default=None)


def feitos_na_semana(b, c):
    d = hoje(); segunda = datetime(d.year, d.month, d.day, tzinfo=HORA) - timedelta(days=d.weekday())
    return b.execute("SELECT COUNT(*) FROM pedidos WHERE cliente=? AND plano<>'' AND quando>=?", (c["id"], segunda.timestamp())).fetchone()[0]


def situacao(b, c):
    """O que o painel precisa saber da assinatura."""
    x, d = plano_atual(b, c), hoje()
    a = b.execute("SELECT * FROM contratos WHERE cliente=? AND estado='aberta' ORDER BY id DESC LIMIT 1", (c["id"],)).fetchone()
    atual = x and {"nome": x["plano"], "limite": PLANOS[x["plano"]]["semana"], "usados": feitos_na_semana(b, c), "ate": x["pago_ate"], "cancelada": x["estado"] == "cancelada", "forma": x["forma"]}
    # cobrança a pagar: a primeira, a atrasada ou o Pix dos próximos 7 dias (o cartão é cobrado sozinho)
    pagar = a and (not a["pago_ate"] or a["vence"] and (date.fromisoformat(a["vence"]) < d or a["forma"] == "pix" and date.fromisoformat(a["vence"]) <= d + timedelta(days=7)))
    return {"modo": pagamento.modo(), "atual": atual, "ja_teve": bool(b.execute("SELECT 1 FROM contratos WHERE cliente=? AND pago_ate IS NOT NULL", (c["id"],)).fetchone()),
            "pagar": {"nome": a["plano"], "valor": a["valor"], "forma": a["forma"], "link": a["link"], "vence": a["vence"], "primeira": not a["pago_ate"], "atrasada": bool(a["vence"]) and date.fromisoformat(a["vence"]) < d} if pagar else None}


def conferir_contrato(n):
    """Pergunta ao Asaas o que já foi pago. É essa resposta que libera ou bloqueia o plano."""
    with banco() as b: x = b.execute("SELECT * FROM contratos WHERE id=?", (n,)).fetchone()
    L = pagamento.cobrancas(x["assinatura"])
    pagos, abertos = [p["dueDate"] for p in L if p["status"] in pagamento.PAGO], sorted((p for p in L if p["status"] in pagamento.ABERTO), key=lambda p: p["dueDate"])
    ate = mais_um_mes(date.fromisoformat(max(pagos))).isoformat() if pagos else None; a = abertos[0] if abertos else {}
    link = a.get("invoiceUrl"); link = link if isinstance(link, str) and link.startswith("https://") else None
    with banco() as b: b.execute("UPDATE contratos SET pago_ate=?, link=?, vence=?, conferido=? WHERE id=? AND estado='aberta'", (ate, link, a.get("dueDate"), time.time(), n))
    return bool(pagos or link)


def desfazer(x):
    """Tira do Asaas uma assinatura que ficou sem pagar. Se a criação caiu no meio, procura pela nossa referência."""
    for s in [x["assinatura"]] if x["assinatura"] else pagamento.achar_assinaturas(x["ref"]): pagamento.cancelar(s)
    with banco() as b: b.execute("UPDATE contratos SET estado='fora' WHERE id=?", (x["id"],))


def abertos(c):
    with banco() as b: return b.execute("SELECT * FROM contratos WHERE cliente=? AND estado IN ('criando','aberta')", (c["id"],)).fetchall()


def estado_novo(c):
    with banco() as b: return estado(b, b.execute("SELECT * FROM clientes WHERE id=?", (c["id"],)).fetchone())


def assinar(d, c):
    nome, forma, doc = d.get("plano"), d.get("forma"), pagamento.documento(d.get("doc"))
    if nome not in PLANOS or forma not in FORMAS: raise Erro("Escolha o plano e a forma de pagamento.")
    if not doc: raise Erro("Confira o CPF ou CNPJ.")
    if not pagamento.modo(): raise Erro("O pagamento ainda não foi ligado no site. Nada foi cobrado.", 503)
    for x in abertos(c):
        if x["estado"] == "aberta": conferir_contrato(x["id"])
    with banco() as b: atual = plano_atual(b, c)
    if atual and atual["estado"] == "aberta": raise Erro(f"Você já tem o plano {atual['plano']} ativo.", 409)
    for x in abertos(c): desfazer(x)
    # quem cancelou e volta para o mesmo plano, ou um menor, só paga quando acabar o que já pagou
    valor = PLANOS[nome]["valor"]; vence = atual["pago_ate"] if atual and valor <= atual["valor"] else hoje().isoformat()
    ref = "myencartes-" + secrets.token_hex(12); pagador = pagamento.criar_cliente(json.loads(c["perfil"])["nome"] if c["perfil"] else c["mercado"], doc)
    with banco() as b: n = b.execute("INSERT INTO contratos(cliente,ref,plano,valor,forma,estado,quando) VALUES(?,?,?,?,?,'criando',?)", (c["id"], ref, nome, valor, forma, time.time())).lastrowid
    s = pagamento.criar_assinatura(pagador, FORMAS[forma], valor, vence, f"MyEncartes.ia, plano {nome}", ref)
    with banco() as b: b.execute("UPDATE contratos SET assinatura=?, estado='aberta', vence=? WHERE id=?", (s, vence, n))
    for _ in range(4):  # a primeira cobrança pode levar uns segundos para aparecer; depois disso o painel continua conferindo
        try:
            if conferir_contrato(n): break
        except (pagamento.Recusado, OSError, ValueError, LookupError): pass
        time.sleep(1)
    return estado_novo(c)


def conferir_plano(d, c):
    for x in abertos(c):
        if x["estado"] == "aberta" and time.time() - x["conferido"] > 4: conferir_contrato(x["id"])
    return estado_novo(c)


def cancelar_plano(d, c):
    for x in abertos(c):
        if x["estado"] == "criando": desfazer(x); continue
        conferir_contrato(x["id"]); pagamento.cancelar(x["assinatura"])
        with banco() as b: b.execute("UPDATE contratos SET estado=CASE WHEN pago_ate IS NULL THEN 'fora' ELSE 'cancelada' END, link=NULL, vence=NULL WHERE id=?", (x["id"],))
    return estado_novo(c)


def trava_de(cliente): return travas.setdefault(cliente, threading.Lock())


def cobrar(faz, d, c):
    """Uma coisa por vez para cada cliente: clicar duas vezes não cria duas assinaturas."""
    if not trava_de(c["id"]).acquire(timeout=40): raise Erro("Ainda estou falando com o banco. Tente de novo em instantes.", 503)
    try: return faz(d, c)
    except pagamento.SemPagamento as e: print("Pagamento desligado:", e, file=sys.stderr); raise Erro("O pagamento ainda não foi ligado no site. Nada foi cobrado.", 503) from None
    except pagamento.Recusado as e: print("Asaas recusou:", e.codigo, e, file=sys.stderr); raise Erro(str(e) if e.codigo == 400 and str(e) else "O serviço de pagamento não respondeu agora. Tente de novo.", 502) from None
    except (OSError, ValueError, LookupError) as e: print("Asaas falhou:", repr(e), file=sys.stderr); raise Erro("O serviço de pagamento não respondeu agora. Tente de novo.", 502) from None
    finally: trava_de(c["id"]).release()


def conferir_todos():
    """Quem ainda vai pagar é conferido a cada 2 minutos nos primeiros 2 dias; o resto, a cada 6 horas."""
    t = time.time()
    with banco() as b: L = b.execute("SELECT * FROM contratos WHERE estado='aberta' AND conferido<CASE WHEN pago_ate IS NULL AND quando>? THEN ? ELSE ? END OR estado='criando' AND quando<? AND conferido<?", (t - 2 * 86400, t - 120, t - 6 * 3600, t - 600, t - 3600)).fetchall()
    for x in L:
        with banco() as b: b.execute("UPDATE contratos SET conferido=? WHERE id=?", (t, x["id"]))  # se falhar, espera a próxima vez
        with trava_de(x["cliente"]):
            with banco() as b: y = b.execute("SELECT * FROM contratos WHERE id=?", (x["id"],)).fetchone()
            try:
                if y["estado"] == "aberta": conferir_contrato(y["id"])
                elif y["estado"] == "criando": desfazer(y)
            except (pagamento.Recusado, OSError, ValueError, LookupError) as e: print("Conferência do pagamento:", repr(e), file=sys.stderr)


def vigiar_pagamentos():
    while True:
        try:
            if pagamento.modo(): conferir_todos()
        except Exception as e: print("Pagamentos:", repr(e), file=sys.stderr)
        time.sleep(30)


def guardar_foto(b, c, k, valor): b.execute("INSERT INTO fotos VALUES(?,?,?) ON CONFLICT(cliente,chave) DO UPDATE SET valor=excluded.valor", (c["id"], k, valor))


def opcoes_boas(b):
    """As fotos de clientes que já estão no acervo, por produto, na ordem em que chegaram."""
    r = {}
    for o in b.execute("SELECT o.*, (SELECT COUNT(*) FROM fotos f WHERE f.valor='opcoes/'||o.arquivo) AS usos FROM opcoes o WHERE estado='boa' ORDER BY id"): r.setdefault(o["grupo"], []).append(o)
    return r


def achar_foto(b, nome):
    """Primeiro a foto que os clientes escolheram para esse produto, depois o acervo, depois a que a IA já achou."""
    boas = opcoes_boas(b); g = grupo(nome)
    if g in boas: return f"opcoes/{max(boas[g], key=lambda o: o['usos'])['arquivo']}"  # a que mais mercados usam
    x = acervo.achar(nome, [item(f"opcoes/{o['arquivo']}", o["nome"], o["nome"]) for l in boas.values() for o in l if numeros(o["nome"]) == numeros(nome)])
    if x: return x["id"] if x["id"].startswith("opcoes/") else f"acervo/{x['id']}.webp"
    antiga = b.execute("SELECT arquivo FROM achadas WHERE chave=?", (chave(nome),)).fetchone()
    return antiga and f"achadas/{antiga['arquivo']}"


def digital(im):
    """Resumo da imagem, para reconhecer a mesma foto enviada de novo."""
    p = list(im.convert("L").resize((17, 16), Image.LANCZOS).getdata()); return "".join("1" if p[i * 17 + j] > p[i * 17 + j + 1] else "0" for i in range(16) for j in range(16))


def igual(a, b): return sum(x != y for x, y in zip(a, b)) <= 12


def apagar_opcao(b, o): b.execute("DELETE FROM opcoes WHERE id=?", (o["id"],)); (OPCOES / o["arquivo"]).unlink(missing_ok=True)


def oferecer(b, c, nome, dados):
    """Põe a foto que o cliente enviou na fila do acervo. Trocar de novo o mesmo produto vale pela última foto."""
    g = grupo(nome)
    try: im = Image.open(io.BytesIO(base64.b64decode(dados))); im.load()
    except (OSError, ValueError, Image.DecompressionBombError): raise Erro("Não consegui guardar essa foto.") from None
    for o in b.execute("SELECT * FROM opcoes WHERE cliente=? AND grupo=? AND estado='espera'", (c["id"], g)).fetchall(): apagar_opcao(b, o)
    marca = digital(im)
    if min(im.size) < 120 or max(im.size) < 220 or any(igual(marca, o["marca"]) for o in b.execute("SELECT marca FROM opcoes WHERE grupo=?", (g,))): return
    if b.execute("SELECT COUNT(*) FROM opcoes WHERE cliente=?", (c["id"],)).fetchone()[0] >= 100: return
    arquivo = secrets.token_hex(8) + ".webp"; (limpar(im, fino=True) or im.convert("RGB")).save(OPCOES / arquivo, quality=84, method=3)
    b.execute("INSERT INTO opcoes(grupo,pedido,nome,arquivo,marca,cliente,quando,estado) VALUES(?,?,?,?,?,?,?,'espera')", (g, sem_ordem(nome), sem_ordem(nome), arquivo, marca, c["id"], time.time()))


def conferir_uma():
    """Confere com a IA a próxima foto da fila. Devolve False quando não há nada para fazer agora."""
    agora = time.time()
    with banco() as b:
        o = b.execute("SELECT * FROM opcoes WHERE estado='espera' AND quando<=? ORDER BY quando LIMIT 1", (agora - ESPERA,)).fetchone()
        if not o or not ia.ligada() or b.execute("SELECT COUNT(*) FROM opcoes WHERE conferida>?", (agora - 86400,)).fetchone()[0] >= CONFERIR_DIA: return False
        b.execute("UPDATE opcoes SET conferida=?, tentativas=tentativas+1, quando=? WHERE id=?", (agora, agora + 600, o["id"]))  # se a IA falhar, tenta de novo em 10 minutos
    try: im = Image.open(OPCOES / o["arquivo"]).convert("RGBA")
    except OSError: im = None
    nome = None
    if im:
        f = Image.new("RGB", im.size, "white"); f.paste(im, mask=im.getchannel("A")); s = io.BytesIO(); f.save(s, "JPEG", quality=88)
        try: nome = ia.conferir(o["pedido"], s.getvalue())
        except Exception as e:  # sem IA agora: a foto espera; depois de 5 falhas, sai da fila
            print("Conferência falhou:", type(e).__name__, file=sys.stderr)
            if isinstance(e, ia.SemIA):
                with banco() as b: b.execute("UPDATE opcoes SET tentativas=tentativas-1 WHERE id=?", (o["id"],))
                return False
            if o["tentativas"] < 4: return True
    with banco() as b:
        if not b.execute("SELECT 1 FROM opcoes WHERE id=? AND estado='espera'", (o["id"],)).fetchone(): return True  # o cliente trocou a foto enquanto isso
        boas = opcoes_boas(b).get(o["grupo"], [])
        minhas = [x for x in boas if x["cliente"] == o["cliente"] and not x["usos"]]
        if nome and (minhas or len(boas) >= OPCOES_PRODUTO):
            livres = minhas or sorted((x for x in boas if not x["usos"]), key=lambda x: x["id"])  # com as 3 vagas cheias, só sai foto que nenhum outro mercado usa
            if livres: apagar_opcao(b, livres[0])
            else: nome = None
        b.execute("UPDATE opcoes SET estado=?, nome=? WHERE id=?", ("boa" if nome else "fora", nome or o["nome"], o["id"]))
        if not nome: (OPCOES / o["arquivo"]).unlink(missing_ok=True)
    return True


def vigiar_fila():
    while True:
        try: fez = conferir_uma()
        except Exception as e: print("Fila do acervo:", repr(e), file=sys.stderr); fez = False
        time.sleep(1 if fez else 15)


def nome_do_item(x): return re.match(r"^(.*?)[\s:–-]*(?:R\$\s*)?\d+[.,]\d{2}$", x)[1].strip()


def cadastro(d, b, c):
    nome, mercado = texto(d, "nome", 120, "Escreva o seu nome."), texto(d, "mercado", 120, "Escreva o nome do supermercado.")
    tel, senha = telefone(d.get("telefone")), d.get("senha")
    if not isinstance(senha, str) or not 8 <= len(senha) <= 100: raise Erro("Crie uma senha com pelo menos 8 caracteres.")
    if b.execute("SELECT 1 FROM clientes WHERE telefone=?", (tel,)).fetchone(): raise Erro("Esse telefone já tem cadastro. Use “Já tenho cadastro”.", 409)
    n = b.execute("INSERT INTO clientes(nome,mercado,telefone,senha,inicio) VALUES(?,?,?,?,?)", (nome, mercado, tel, cifrar(senha), time.time())).lastrowid
    return {"ok": True, "_sessao": abrir_sessao(b, n)}


def entrar(d, b, c):
    tel, senha, agora = telefone(d.get("telefone")), d.get("senha"), time.time()
    ultimas = tentativas[tel] = [t for t in tentativas.get(tel, []) if agora - t < 900]
    if len(ultimas) >= 8: raise Erro("Muitas tentativas. Espere 15 minutos.", 429)
    ultimas.append(agora)
    x = b.execute("SELECT id,senha FROM clientes WHERE telefone=?", (tel,)).fetchone(); guardada = x["senha"] if x else cifrar("x")
    certa = hmac.compare_digest(cifrar(senha[:100] if isinstance(senha, str) else "", bytes.fromhex(guardada.split(":")[0])), guardada)
    if not x or not certa: raise Erro("Telefone ou senha não conferem.", 401)
    tentativas.pop(tel, None)
    return {"ok": True, "_sessao": abrir_sessao(b, x["id"])}


def perfil(d, b, c):
    logo, tel = d.get("logo") or "", d.get("tel") or ""
    if logo and not (isinstance(logo, str) and len(logo) < 900_000 and re.fullmatch(r"data:image/png;base64,[A-Za-z0-9+/=]+", logo)): raise Erro("Não consegui guardar esse logotipo.")
    if not isinstance(d.get("delivery"), bool): raise Erro("Marque se faz delivery ou não.")
    p = {"nome": texto(d, "nome", 60, "Escreva o nome do estabelecimento."), "endereco": texto(d, "endereco", 110, "Escreva o endereço."), "zap": telefone(d.get("zap"), "Confira o WhatsApp com DDD."),
         "tel": telefone(tel, "Confira o número de contato com DDD.") if tel else "", "logo": logo, "delivery": d["delivery"]}
    b.execute("UPDATE clientes SET perfil=? WHERE id=?", (json.dumps(p), c["id"]))


def pedido(d, b, c):
    atual = plano_atual(b, c); plano = atual["plano"] if atual else ""
    if plano:
        if feitos_na_semana(b, c) >= PLANOS[plano]["semana"]: raise Erro(f"Você já fez os {PLANOS[plano]['semana']} encartes desta semana. Na segunda-feira libera de novo.", 402)
    elif time.time() > c["inicio"] + DURACAO: raise Erro("Assine um plano para continuar fazendo encartes.", 402)
    elif b.execute("SELECT COUNT(*) FROM pedidos WHERE cliente=? AND COALESCE(plano,'')=''", (c["id"],)).fetchone()[0] >= LIMITE: raise Erro("Para fazer o 3º encarte, você precisa ser premium.", 402)
    itens, maximo = d.get("itens"), d.get("max")
    if maximo not in (PLANOS[plano]["tamanhos"] if plano else (12, 24)): raise Erro("Escolha 12 ou 24 produtos." if maximo != 48 else "O encarte de 48 produtos é do plano Completo.")
    if not isinstance(itens, list) or not 1 <= len(itens) <= maximo or not all(isinstance(x, str) and len(x) <= 160 and re.fullmatch(r"\S.*\s(R\$\s*)?\d{1,4}[.,]\d{2}", x) for x in itens): raise Erro("Confira a lista de produtos e preços.")
    try: de, ate = date.fromisoformat(d["de"]), date.fromisoformat(d["ate"])
    except (KeyError, TypeError, ValueError): raise Erro("Escolha o período de validade.") from None
    if ate < de: raise Erro("O último dia precisa ser depois do primeiro.")
    p = {"nome": texto(d, "nome", 80, "Dê um nome para o encarte."), "itens": itens, "max": maximo, "de": de.isoformat(), "ate": ate.isoformat()} | {k: texto(d, k, 60, "Escolha tema, cor e letra.") for k in ("tema", "cor", "letra")}
    b.execute("INSERT INTO pedidos(cliente,dados,quando,plano) VALUES(?,?,?,?)", (c["id"], json.dumps(p), time.time(), plano))
    # o que ainda não tem foto recebe a do acervo ou a que a IA já achou antes
    for nome in {nome_do_item(x) for x in itens}:
        k = chave(nome)
        if b.execute("SELECT 1 FROM fotos WHERE cliente=? AND chave=?", (c["id"], k)).fetchone(): continue
        v = achar_foto(b, nome)
        if v: guardar_foto(b, c, k, v)


def foto(d, b, c):
    k, v = chave(texto(d, "chave", 160, "Produto não encontrado.")), d.get("valor")
    meus = {chave(n): n for p in b.execute("SELECT dados FROM pedidos WHERE cliente=?", (c["id"],)) for n in map(nome_do_item, json.loads(p["dados"])["itens"])}; escrito = meus.get(k, k)
    if not v: esquecer_oferta(b, c, escrito); b.execute("DELETE FROM fotos WHERE cliente=? AND chave=?", (c["id"], k)); return
    do_acervo = isinstance(v, str) and re.fullmatch(r"acervo/([a-z0-9-]+)\.webp", v)
    sua = isinstance(v, str) and len(v) < 400_000 and re.fullmatch(r"data:image/jpeg;base64,[A-Za-z0-9+/=]+", v)
    de_cliente = isinstance(v, str) and re.fullmatch(r"opcoes/([0-9a-f]{16}\.webp)", v)
    if not sua and not (do_acervo and do_acervo[1] in acervo.itens) and not (de_cliente and b.execute("SELECT 1 FROM opcoes WHERE arquivo=? AND estado='boa'", (de_cliente[1],)).fetchone()): raise Erro("Não consegui guardar essa foto.")
    if b.execute("SELECT COUNT(*) FROM fotos WHERE cliente=? AND chave<>? AND valor LIKE 'data:%'", (c["id"], k)).fetchone()[0] >= 300: raise Erro("Você chegou ao limite de fotos guardadas.")
    guardar_foto(b, c, k, v)
    if not sua: esquecer_oferta(b, c, escrito)
    # só alimenta o acervo com produto que está em um encarte do cliente
    elif k in meus: oferecer(b, c, escrito, v.split(",", 1)[1])


def esquecer_oferta(b, c, nome):
    """O cliente desistiu da foto antes de ela ser conferida."""
    for o in b.execute("SELECT * FROM opcoes WHERE cliente=? AND grupo=? AND estado='espera'", (c["id"], grupo(nome))).fetchall(): apagar_opcao(b, o)


def buscar_foto(d, c):
    """Fora da trava do banco, porque a IA demora."""
    nome = texto(d, "nome", 160, "Produto não encontrado."); k, agora = chave(nome), time.time()
    with banco() as b:
        # só procura produto que está em um encarte do cliente
        if k not in {chave(nome_do_item(x)) for p in b.execute("SELECT dados FROM pedidos WHERE cliente=?", (c["id"],)) for x in json.loads(p["dados"])["itens"]}: raise Erro("Produto não encontrado.")
        pronta = achar_foto(b, nome)
        if pronta: guardar_foto(b, c, k, pronta); return estado(b, c)
        if not ia.ligada(): raise Erro("A busca com a IA ainda não foi ligada.", 503)
        teto, desde = (BUSCAS_PLANO, agora - 30 * 86400) if plano_atual(b, c) else (BUSCAS_CLIENTE, 0)
        if b.execute("SELECT COUNT(*) FROM buscas WHERE cliente=? AND quando>?", (c["id"], desde)).fetchone()[0] >= teto or b.execute("SELECT COUNT(*) FROM buscas WHERE quando>?", (agora - 86400,)).fetchone()[0] >= BUSCAS_DIA:
            raise Erro("O limite de buscas com a IA foi atingido. Envie a sua foto.", 429)
        b.execute("INSERT INTO buscas VALUES(?,?)", (c["id"], agora))
    try: r = ia.buscar(nome, acervo)
    except ia.SemIA as e: print("IA sem acesso:", e, file=sys.stderr); raise Erro("A busca com a IA ainda não foi ligada.", 503) from e
    except (anthropic.RateLimitError, openai.RateLimitError) as e: raise Erro("A IA está ocupada. Tente de novo em instantes.", 503) from e
    except (anthropic.APIStatusError, openai.APIStatusError) as e: print("IA recusou:", e.status_code, e.message, file=sys.stderr); raise Erro("A IA não respondeu agora. Tente de novo.", 502) from e
    except (anthropic.APIConnectionError, openai.APIConnectionError, ValueError, StopIteration, KeyError) as e: print("IA falhou:", repr(e), file=sys.stderr); raise Erro("A IA não respondeu agora. Tente de novo.", 502) from e
    if not r: raise Erro("Não achei uma foto confiável. Envie a sua.", 404)
    with banco() as b:
        if "acervo" in r: guardar_foto(b, c, k, f"acervo/{r['acervo']}.webp")
        else:
            im = limpar(r["imagem"], fino=True) or r["imagem"].convert("RGBA"); im.thumbnail((448, 448))
            arquivo = secrets.token_hex(8) + ".webp"; im.save(ACHADAS / arquivo, quality=84, method=3)
            b.execute("INSERT INTO achadas VALUES(?,?,?,?,?) ON CONFLICT(chave) DO UPDATE SET arquivo=excluded.arquivo,nome=excluded.nome,origem=excluded.origem", (k, arquivo, r["nome"], r["origem"], agora))
            guardar_foto(b, c, k, f"achadas/{arquivo}")
        return estado(b, c)


ABERTAS, FECHADAS = {"cadastro": cadastro, "entrar": entrar}, {"perfil": perfil, "pedido": pedido, "foto": foto}
DEMORADAS = {"buscar-foto": buscar_foto} | {k: (lambda d, c, f=f: cobrar(f, d, c)) for k, f in {"assinar": assinar, "conferir-plano": conferir_plano, "cancelar-plano": cancelar_plano}.items()}  # fora da trava do banco


class Pagina(SimpleHTTPRequestHandler):
    def __init__(self, *a): super().__init__(*a, directory=str(SITE))
    def log_message(self, *a): pass
    def list_directory(self, caminho): self.send_error(404)

    def end_headers(self):
        self.send_header("X-Content-Type-Options", "nosniff"); self.send_header("Cache-Control", "no-cache"); super().end_headers()

    def translate_path(self, caminho):
        m = re.fullmatch(r"/(acervo|achadas|opcoes)/([a-z0-9-]+\.webp)", unquote(urlsplit(caminho).path))
        return str({"acervo": PASTA, "achadas": ACHADAS, "opcoes": OPCOES}[m[1]] / m[2]) if m else super().translate_path(caminho)

    def sessao(self, b):
        t = SimpleCookie(self.headers.get("Cookie", "")).get("sessao")
        return t and b.execute("SELECT c.* FROM sessoes s JOIN clientes c ON c.id=s.cliente WHERE s.token=? AND s.expira>?", (hashlib.sha256(t.value.encode()).hexdigest(), time.time())).fetchone()

    def responder(self, dados, codigo=200, cookie=None):
        corpo = json.dumps(dados, ensure_ascii=False).encode(); self.send_response(codigo); self.send_header("Content-Type", "application/json; charset=utf-8"); self.send_header("Content-Length", str(len(corpo)))
        if cookie is not None: self.send_header("Set-Cookie", f"sessao={cookie}; Path=/; HttpOnly; SameSite=Strict; Max-Age={30 * 86400 if cookie else 0}")
        self.end_headers(); self.wfile.write(corpo)

    def local(self):
        ok = self.headers.get("Host") in (f"localhost:{PORTA}", f"127.0.0.1:{PORTA}")
        if not ok: self.responder({"erro": "Endereço não permitido."}, 403)
        return ok

    def do_GET(self):
        if not self.local(): return
        rota = urlsplit(self.path).path
        if rota == "/api/eu":
            with banco() as b: c = self.sessao(b); dados = c and estado(b, c)
            return self.responder(dados or {"erro": "Entre no seu cadastro."}, 200 if dados else 401)
        if rota == "/api/acervo": 
            with banco() as b: boas = opcoes_boas(b)
            return self.responder([{"src": f"opcoes/{o['arquivo']}", "nome": o["nome"] + (f" (opção {i})" if len(l) > 1 else "")} for l in boas.values() for i, o in enumerate(l, 1)] + [{"src": f"acervo/{x['id']}.webp", "nome": x["nome"]} for x in acervo.itens.values()])
        super().do_GET()

    def do_POST(self):
        if not self.local(): return
        try:
            if self.headers.get("Origin") not in (None, f"http://{self.headers['Host']}") or not (self.headers.get("Content-Type") or "").startswith("application/json"): raise Erro("Pedido não permitido.", 403)
            tamanho = int(self.headers.get("Content-Length") or 0)
            if tamanho > 1_500_000: self.close_connection = True; raise Erro("Arquivo grande demais.", 413)
            d = json.loads(self.rfile.read(tamanho) or b"{}"); rota = urlsplit(self.path).path.removeprefix("/api/")
            if not isinstance(d, dict): raise Erro("Pedido inválido.")
            with banco() as b:
                c = self.sessao(b)
                if rota == "sair": b.execute("DELETE FROM sessoes WHERE cliente=?", (c["id"] if c else -1,)); return self.responder({"ok": True}, cookie="")
                if rota in ABERTAS: r = ABERTAS[rota](d, b, c); return self.responder(r, cookie=r.pop("_sessao", None))
                if not c: raise Erro("Entre no seu cadastro.", 401)
                if rota in FECHADAS: FECHADAS[rota](d, b, c); return self.responder(estado(b, b.execute("SELECT * FROM clientes WHERE id=?", (c["id"],)).fetchone()))
            if rota not in DEMORADAS: raise Erro("Não encontrado.", 404)
            self.responder(DEMORADAS[rota](d, c))
        except Erro as e: self.responder({"erro": str(e)}, e.codigo)
        except ValueError: self.responder({"erro": "Pedido inválido."}, 400)
        except ConnectionError: pass
        except Exception as e: print("Falha:", repr(e), file=sys.stderr); self.responder({"erro": "Algo deu errado. Tente de novo."}, 500)


if __name__ == "__main__":
    print(f"MyEncartes.ia em http://localhost:{PORTA}, com {len(acervo.itens)} fotos no acervo", flush=True)
    for f in (vigiar_fila, vigiar_pagamentos): threading.Thread(target=f, daemon=True).start()
    ThreadingHTTPServer(("127.0.0.1", PORTA), Pagina).serve_forever()
