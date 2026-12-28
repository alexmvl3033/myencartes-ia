"""Servidor do My.Encartes: entrega o site, guarda cadastros e pedidos e procura as fotos dos produtos."""
import base64, calendar, hashlib, hmac, io, json, os, re, secrets, smtplib, sqlite3, sys, threading, time
from contextlib import contextmanager
from datetime import date, datetime, timedelta, timezone
from http.cookies import SimpleCookie
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit
import anthropic, openai
import correio, ia, pagamento
from PIL import Image
from acervo import Acervo, PASTA, chave, grupo, item, numeros, sem_ordem
from montar_acervo import limpar

AQUI = Path(__file__).parent
SITE, DADOS = AQUI.parent / "site", Path(os.environ.get("MYENCARTES_DADOS", AQUI / "dados"))
PORTA = int(os.environ.get("PORT", 4175))
LIMITE, DURACAO = 2, 2 * 86400               # teste grátis: 2 encartes em 2 dias
BUSCAS_PLANO, BUSCAS_DIA = 150, 150   # cada busca com a IA custa: teto por mês em um plano e por dia no site todo. O teste grátis não usa IA
FUNDOS_PLANO, FUNDOS_DIA = 30, 60   # fundos exclusivos criados pela IA, só para assinantes: a cada 30 dias e por dia no site todo
PLANOS = {"Essencial": {"valor": 600, "mes": 12, "tamanhos": (12, 24)}, "Completo": {"valor": 800, "mes": 20, "tamanhos": (12, 24, 48)}}
MESES_PAGOS_NO_ANO = 11   # plano anual: paga 11 meses de uma vez e usa 12
FORMAS, TOLERANCIA = {"cartao": "CREDIT_CARD", "pix": "PIX"}, 3   # dias que o plano segue valendo depois do vencimento
HORA = timezone(timedelta(hours=-3))         # horário de Brasília e Fortaleza
OPCOES_PRODUTO, CONFERIR_DIA, ESPERA = 3, 200, 30   # fotos de clientes por produto; conferências da IA por dia; segundos antes de conferir
ACHADAS, OPCOES, FUNDOS = DADOS / "achadas", DADOS / "opcoes", DADOS / "fundos"
for p in (ACHADAS, OPCOES, FUNDOS): p.mkdir(parents=True, exist_ok=True)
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
              # recuperar a senha: quem pediu e os links ainda válidos (só o resumo do código fica guardado)
              "pedidos_senha(cliente INTEGER PRIMARY KEY, quando REAL)", "links_senha(token TEXT PRIMARY KEY, cliente INTEGER, expira REAL)",
              "fundos(id INTEGER PRIMARY KEY, cliente INTEGER, tema TEXT, arquivo TEXT, quando REAL)",
              # fotos que os clientes trocaram: espera (a IA ainda vai conferir), boa (está no acervo) ou fora
              "opcoes(id INTEGER PRIMARY KEY, grupo TEXT, pedido TEXT, nome TEXT, arquivo TEXT, marca TEXT, cliente INTEGER, quando REAL, estado TEXT, tentativas INTEGER DEFAULT 0, conferida REAL)"):
        b.execute("CREATE TABLE IF NOT EXISTS " + t)
    for coluna in ("quando REAL", "plano TEXT"):  # sem plano: encarte do teste grátis
        if coluna.split()[0] not in {x["name"] for x in b.execute("PRAGMA table_info(pedidos)")}: b.execute("ALTER TABLE pedidos ADD COLUMN " + coluna)
    if "ideia" not in {x["name"] for x in b.execute("PRAGMA table_info(fundos)")}: b.execute("ALTER TABLE fundos ADD COLUMN ideia TEXT")  # tema que o cliente escreveu para a IA criar
    if "meses" not in {x["name"] for x in b.execute("PRAGMA table_info(contratos)")}: b.execute("ALTER TABLE contratos ADD COLUMN meses INTEGER DEFAULT 1")  # 12 no plano anual
    if "admin" not in {x["name"] for x in b.execute("PRAGMA table_info(clientes)")}: b.execute("ALTER TABLE clientes ADD COLUMN admin INTEGER DEFAULT 0")  # ligado só por ferramentas/administrador.py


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
    pedidos = [json.loads(p["dados"]) | {"id": p["id"], "plano": p["plano"] or ""} for p in b.execute("SELECT id,dados,plano FROM pedidos WHERE cliente=? ORDER BY id", (c["id"],))]
    boas = opcoes_boas(b); nomes |= {f"opcoes/{o['arquivo']}": o["nome"] for g in boas.values() for o in g}
    opcoes = {chave(n): [f"opcoes/{o['arquivo']}" for o in boas[grupo(n)]] for p in pedidos for n in map(nome_do_item, p["itens"]) if grupo(n) in boas}
    return {"admin": bool(c["admin"]), "mercado": c["mercado"], "inicio": c["inicio"] * 1000, "agora": time.time() * 1000, "perfil": json.loads(c["perfil"]) if c["perfil"] else None, "ia": ia.ligada(), "assinatura": situacao(b, c),
            "faz_fundo": ia.faz_fundo(), "fundos_restam": fundos_restam(b, c), "fundos": [{"src": f"fundos/{f['arquivo']}", "tema": f["tema"], "proprio": bool(f["ideia"])} for f in b.execute("SELECT * FROM fundos WHERE cliente=? AND arquivo<>'' ORDER BY id", (c["id"],))],
            "pedidos": pedidos, "opcoes": opcoes, "fotos": fotos, "nomes": {v: nomes[v] for v in [*fotos.values(), *(o for l in opcoes.values() for o in l)] if v in nomes}}


def fundos_restam(b, c):
    if not plano_atual(b, c): return 0
    return max(0, FUNDOS_PLANO - b.execute("SELECT COUNT(*) FROM fundos WHERE cliente=? AND quando>?", (c["id"], time.time() - 30 * 86400)).fetchone()[0])


def hoje(): return datetime.now(HORA).date()


def mais_meses(d, n): a, m = divmod(d.year * 12 + d.month - 1 + n, 12); m += 1; return date(a, m, min(d.day, calendar.monthrange(a, m)[1]))


def plano_atual(b, c):
    """O contrato pago que vale hoje, ou None."""
    vale = [x for x in b.execute("SELECT * FROM contratos WHERE cliente=? AND estado IN ('aberta','cancelada') AND pago_ate IS NOT NULL", (c["id"],))
            if hoje() <= date.fromisoformat(x["pago_ate"]) + timedelta(days=TOLERANCIA if x["estado"] == "aberta" else 0)]
    # vale o plano maior; quando ele acaba, volta o que ainda estiver pago
    return max(vale, key=lambda x: (x["forma"] != "cortesia", PLANOS[x["plano"]]["valor"], x["pago_ate"]), default=None)


def por_mes(contrato):
    """Cortesia é o acesso que o dono do site libera direto no banco, com `ferramentas/cortesia.py`: sem cobrança e sem limite no mês."""
    return 999 if contrato["forma"] == "cortesia" else PLANOS[contrato["plano"]]["mes"]


def mes_do_plano(contrato):
    """Início e fim do mês pago que vale hoje. Ele vira no dia do vencimento, não no dia 1º, e só depois de pago."""
    ate, d, n = date.fromisoformat(contrato["pago_ate"]), hoje(), 1
    def antes(n):
        a, m = divmod(ate.year * 12 + ate.month - 1 - n, 12)
        return date(a, m + 1, min(ate.day, calendar.monthrange(a, m + 1)[1]))
    while antes(n) > d: n += 1      # pagou adiantado: o mês seguinte ainda não começou
    return antes(n), antes(n - 1)


def aviso_do_mes(contrato):
    """O que dizer a quem já usou todos os encartes do mês."""
    fim = mes_do_plano(contrato)[1]; ultimo = fim.isoformat() == contrato["pago_ate"]
    if ultimo and contrato["estado"] == "cancelada": return f"Seu plano foi cancelado e vale até {fim:%d/%m}."
    if ultimo and fim <= hoje(): return "O próximo mês do seu plano começa assim que o pagamento for confirmado."
    return f"O próximo mês do seu plano começa em {fim:%d/%m}."


def feitos_no_mes(b, c, contrato):
    i = mes_do_plano(contrato)[0]
    return b.execute("SELECT COUNT(*) FROM pedidos WHERE cliente=? AND plano<>'' AND quando>=?", (c["id"], datetime(i.year, i.month, i.day, tzinfo=HORA).timestamp())).fetchone()[0]


def situacao(b, c):
    """O que o painel precisa saber da assinatura."""
    x, d = plano_atual(b, c), hoje()
    a = b.execute("SELECT * FROM contratos WHERE cliente=? AND estado='aberta' ORDER BY id DESC LIMIT 1", (c["id"],)).fetchone()
    atual = x and {"nome": x["plano"], "limite": por_mes(x), "usados": feitos_no_mes(b, c, x), "aviso": aviso_do_mes(x), "ate": x["pago_ate"], "cancelada": x["estado"] == "cancelada", "forma": x["forma"], "anual": x["meses"] == 12}
    # cobrança a pagar: a primeira, a atrasada ou o Pix dos próximos 7 dias (o cartão é cobrado sozinho)
    pagar = a and (not a["pago_ate"] or a["vence"] and (date.fromisoformat(a["vence"]) < d or a["forma"] == "pix" and date.fromisoformat(a["vence"]) <= d + timedelta(days=7)))
    return {"modo": pagamento.modo(), "atual": atual, "ja_teve": bool(b.execute("SELECT 1 FROM contratos WHERE cliente=? AND pago_ate IS NOT NULL", (c["id"],)).fetchone()),
            "pagar": {"nome": a["plano"], "valor": a["valor"], "anual": a["meses"] == 12, "forma": a["forma"], "link": a["link"], "vence": a["vence"], "primeira": not a["pago_ate"], "atrasada": bool(a["vence"]) and date.fromisoformat(a["vence"]) < d} if pagar else None}


def conferir_contrato(n):
    """Pergunta ao Asaas o que já foi pago. É essa resposta que libera ou bloqueia o plano."""
    with banco() as b: x = b.execute("SELECT * FROM contratos WHERE id=?", (n,)).fetchone()
    L = pagamento.cobrancas(x["assinatura"])
    pagos, abertos = [p["dueDate"] for p in L if p["status"] in pagamento.PAGO], sorted((p for p in L if p["status"] in pagamento.ABERTO), key=lambda p: p["dueDate"])
    ate = mais_meses(date.fromisoformat(max(pagos)), x["meses"]).isoformat() if pagos else None; a = abertos[0] if abertos else {}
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
    anual = d.get("anual") is True
    if nome not in PLANOS or forma not in FORMAS: raise Erro("Escolha o plano e a forma de pagamento.")
    if not doc: raise Erro("Confira o CPF ou CNPJ.")
    if not pagamento.modo(): raise Erro("O pagamento ainda não foi ligado no site. Nada foi cobrado.", 503)
    for x in abertos(c):
        if x["estado"] == "aberta": conferir_contrato(x["id"])
    with banco() as b: atual = plano_atual(b, c)
    if atual and atual["estado"] == "aberta": raise Erro(f"Você já tem o plano {atual['plano']} ativo.", 409)
    for x in abertos(c): desfazer(x)
    # quem cancelou e volta para o mesmo plano, ou um menor, só paga quando acabar o que já pagou
    valor = PLANOS[nome]["valor"]; vence = atual["pago_ate"] if atual and atual["forma"] != "cortesia" and valor <= PLANOS[atual["plano"]]["valor"] else hoje().isoformat()
    if anual: valor *= MESES_PAGOS_NO_ANO
    ref = "myencartes-" + secrets.token_hex(12); pagador = pagamento.criar_cliente(json.loads(c["perfil"])["nome"] if c["perfil"] else c["mercado"], doc)
    with banco() as b: n = b.execute("INSERT INTO contratos(cliente,ref,plano,valor,forma,meses,estado,quando) VALUES(?,?,?,?,?,?,'criando',?)", (c["id"], ref, nome, valor, forma, 12 if anual else 1, time.time())).lastrowid
    s = pagamento.criar_assinatura(pagador, FORMAS[forma], valor, vence, f"My.Encartes, plano {nome}{' anual' if anual else ''}", ref, anual)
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


def achar_foto(b, nome, assinante):
    """Primeiro a foto que os clientes escolheram para esse produto, depois o acervo e, só para assinantes, a que a IA já achou."""
    boas = opcoes_boas(b); g = grupo(nome)
    if g in boas: return f"opcoes/{max(boas[g], key=lambda o: o['usos'])['arquivo']}"  # a que mais mercados usam
    x = acervo.achar(nome, [item(f"opcoes/{o['arquivo']}", o["nome"], o["nome"]) for l in boas.values() for o in l if numeros(o["nome"]) == numeros(nome)])
    if x: return x["id"] if x["id"].startswith("opcoes/") else f"acervo/{x['id']}.webp"
    antiga = assinante and b.execute("SELECT arquivo FROM achadas WHERE chave=?", (chave(nome),)).fetchone()
    return f"achadas/{antiga['arquivo']}" if antiga else None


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


def nome_do_item(x): return re.match(r"^(.*?)[\s:–—-]*(?:R\$\s*)?\d+[.,]\d{2}$", x)[1].strip()


def senha_boa(senha):
    if not isinstance(senha, str) or not 8 <= len(senha) <= 100: raise Erro("Crie uma senha com pelo menos 8 caracteres.")


def cadastro(d, b, c):
    nome, mercado = texto(d, "nome", 120, "Escreva o seu nome."), texto(d, "mercado", 120, "Escreva o nome do supermercado.")
    tel, senha = telefone(d.get("telefone")), d.get("senha")
    senha_boa(senha)
    if b.execute("SELECT 1 FROM clientes WHERE telefone=?", (tel,)).fetchone(): raise Erro("Esse telefone já tem cadastro. Use “Já tenho cadastro”.", 409)
    n = b.execute("INSERT INTO clientes(nome,mercado,telefone,senha,inicio) VALUES(?,?,?,?,?)", (nome, mercado, tel, cifrar(senha), time.time())).lastrowid
    return {"ok": True, "_sessao": abrir_sessao(b, n)}


def limitar(quem, vezes=8):
    agora = time.time(); ultimas = tentativas[quem] = [t for t in tentativas.get(quem, []) if agora - t < 900]
    if len(ultimas) >= vezes: raise Erro("Muitas tentativas. Espere 15 minutos.", 429)
    ultimas.append(agora)


def confere(senha, guardada): return hmac.compare_digest(cifrar(senha[:100] if isinstance(senha, str) else "", bytes.fromhex(guardada.split(":")[0])), guardada)


def entrar_admin(d, b, c):
    """O painel de administração pede só a senha master, que é a senha do cadastro marcado como administrador."""
    limitar("admin")
    x = next((x for x in b.execute("SELECT id,senha FROM clientes WHERE admin=1").fetchall() if confere(d.get("senha"), x["senha"])), None)
    if not x: raise Erro("Senha master errada.", 401)
    tentativas.pop("admin", None)
    return {"ok": True, "_sessao": abrir_sessao(b, x["id"])}


def entrar(d, b, c):
    tel, senha = telefone(d.get("telefone")), d.get("senha"); limitar(tel)
    x = b.execute("SELECT id,senha FROM clientes WHERE telefone=?", (tel,)).fetchone(); guardada = x["senha"] if x else cifrar("x")
    if not confere(senha, guardada) or not x: raise Erro("Telefone ou senha não conferem.", 401)
    tentativas.pop(tel, None)
    return {"ok": True, "_sessao": abrir_sessao(b, x["id"])}


def esqueci(d, b, c):
    """Anota o pedido para o administrador mandar o link. A resposta é a mesma com ou sem cadastro, para ninguém descobrir quem é cliente."""
    x = b.execute("SELECT id FROM clientes WHERE telefone=? AND admin=0", (telefone(d.get("telefone")),)).fetchone()
    if x: b.execute("INSERT INTO pedidos_senha VALUES(?,?) ON CONFLICT(cliente) DO NOTHING", (x["id"], time.time()))
    return {"ok": True}


def avisar(assunto, texto):
    """Manda o e-mail sem segurar a resposta: a demora também não pode revelar se o número é o do administrador."""
    def vai():
        try: correio.mandar(assunto, texto)
        except (OSError, smtplib.SMTPException) as e: print("E-mail não saiu:", type(e).__name__, file=sys.stderr)
    threading.Thread(target=vai, daemon=True).start()


codigos = {}   # recuperação da senha master: só na memória e sempre dentro da trava do banco; somem quando o site desliga


def esqueci_master(d, b, c):
    """Manda um código para o e-mail do administrador. O código só vale junto com o pedido que ficou na tela de quem pediu."""
    tel = telefone(d.get("telefone")); limitar("email", 5)
    if not correio.conta(): raise Erro("A recuperação por e-mail ainda não foi ligada no painel.", 409)
    pedido, agora = secrets.token_urlsafe(24), time.time()
    x = b.execute("SELECT id FROM clientes WHERE telefone=? AND admin=1", (tel,)).fetchone()
    if x:
        codigo = f"{secrets.randbelow(10**8):08d}"
        for p in [p for p, v in codigos.items() if v["expira"] < agora]: del codigos[p]
        codigos[pedido] = {"cliente": x["id"], "codigo": hashlib.sha256((pedido + codigo).encode()).hexdigest(), "expira": agora + 900, "erros": 0}
        avisar("Código para a senha master do My.Encartes", f"Seu código é {codigo[:4]} {codigo[4:]}\n\nEle vale por 15 minutos e só funciona na tela onde foi pedido.\n\nSe não foi você que pediu, não passe este código a ninguém. A sua senha continua a mesma.")
    return {"ok": True, "pedido": pedido}


def senha_master(d, b, c):
    pedido, codigo, agora = d.get("pedido"), re.sub(r"\D", "", str(d.get("codigo") or "")), time.time(); senha_boa(d.get("senha"))
    v = codigos.get(pedido) if isinstance(pedido, str) else None
    certo = v and v["expira"] > agora and v["erros"] < 5 and hmac.compare_digest(v["codigo"], hashlib.sha256((pedido + codigo).encode()).hexdigest())
    if certo: codigos.clear()
    elif v: v["erros"] += 1
    if not certo: raise Erro("Código errado ou vencido. Depois de 5 erros, peça outro.", 410)
    r = trocar_senha(b, b.execute("SELECT * FROM clientes WHERE id=?", (v["cliente"],)).fetchone(), d["senha"])
    avisar("A senha master do My.Encartes foi trocada", "A sua senha master acabou de ser trocada, e todos os aparelhos que estavam no painel saíram.\n\nSe não foi você, entre no site, clique em “Esqueci a senha master” e crie outra agora.")
    return r


def link_senha(b, cliente):
    """Código de uso único, que vale por 24 horas. Um link novo derruba o anterior."""
    token = secrets.token_urlsafe(32); b.execute("DELETE FROM links_senha WHERE cliente=? OR expira<?", (cliente, time.time()))
    b.execute("INSERT INTO links_senha VALUES(?,?,?)", (hashlib.sha256(token.encode()).hexdigest(), cliente, time.time() + 86400)); return token


def nova_senha(d, b, c):
    t = d.get("codigo"); x = isinstance(t, str) and b.execute("SELECT c.* FROM links_senha l JOIN clientes c ON c.id=l.cliente WHERE l.token=? AND l.expira>?", (hashlib.sha256(t.encode()).hexdigest(), time.time())).fetchone()
    if not x: raise Erro("Este link não vale mais. Peça outro em “Esqueci minha senha”.", 410)
    senha_boa(d.get("senha")); return trocar_senha(b, x, d["senha"])


def trocar_senha(b, x, senha):
    b.execute("UPDATE clientes SET senha=? WHERE id=?", (cifrar(senha), x["id"]))
    for tabela in ("links_senha", "pedidos_senha", "sessoes"): b.execute(f"DELETE FROM {tabela} WHERE cliente=?", (x["id"],))  # quem estava com a senha antiga sai
    tentativas.pop(x["telefone"], None)
    if x["admin"]: tentativas.pop("admin", None)
    return {"ok": True, "admin": bool(x["admin"]), "_sessao": abrir_sessao(b, x["id"])}


def painel_admin(b):
    """Tudo o que o administrador vê. Nunca sai daqui senha, sessão ou dado de pagamento."""
    L, agora, mes, receita = [], time.time(), time.time() - 30 * 86400, 0
    pediram = {x["cliente"]: x["quando"] * 1000 for x in b.execute("SELECT * FROM pedidos_senha")}
    for c in b.execute("SELECT * FROM clientes ORDER BY id DESC").fetchall():
        s = situacao(b, c); a = s["atual"]; x = plano_atual(b, c) if a else None
        if x and x["forma"] != "cortesia" and x["estado"] == "aberta": receita += x["valor"] / x["meses"]
        n = b.execute("SELECT COUNT(*) AS total, MAX(quando) AS ultimo, COUNT(CASE WHEN COALESCE(plano,'')='' THEN 1 END) AS teste FROM pedidos WHERE cliente=?", (c["id"],)).fetchone()
        tipo = "cortesia" if x and x["forma"] == "cortesia" else "assinante" if x else "pagar" if s["pagar"] else "teste" if agora < c["inicio"] + DURACAO and n["teste"] < LIMITE else "parado"
        L.append({"id": c["id"], "nome": c["nome"], "mercado": c["mercado"], "telefone": c["telefone"], "admin": bool(c["admin"]), "inicio": c["inicio"] * 1000, "tipo": tipo, "assinatura": s, "encartes": n["total"],
                  "ultimo": n["ultimo"] and n["ultimo"] * 1000, "senha": pediram.get(c["id"]), "liberado": bool(b.execute("SELECT 1 FROM contratos WHERE cliente=? AND forma='cortesia' AND pago_ate>=?", (c["id"], hoje().isoformat())).fetchone())})
    conta = lambda t: b.execute(f"SELECT COUNT(*) FROM {t} WHERE quando>?", (mes,)).fetchone()[0]
    return {"clientes": L, "receita": receita, "encartes": conta("pedidos"), "ia": conta("buscas") + conta("fundos"),
            "email": correio.escondido(), "emailSugerido": correio.sugerido(), "fotos": [{"id": o["id"], "src": f"opcoes/{o['arquivo']}", "nome": o["nome"], "usos": o["usos"]} for l in opcoes_boas(b).values() for o in l]}


def o_cliente(d, b):
    x = b.execute("SELECT * FROM clientes WHERE id=?", (d["id"],)).fetchone() if type(d.get("id")) is int else None
    if not x: raise Erro("Cliente não encontrado.", 404)
    return x


def admin_liberar(d, b):
    """Acesso sem cobrança, com data para acabar. Sem data, tira o acesso que estava liberado. Não mexe em plano pago."""
    x = o_cliente(d, b); ate = d.get("ate")
    if ate:
        try: ate = date.fromisoformat(ate)
        except (TypeError, ValueError): raise Erro("Escolha até quando liberar.") from None
        if not hoje() <= ate <= hoje() + timedelta(days=3660): raise Erro("Escolha uma data a partir de hoje.")
        if d.get("plano") not in PLANOS: raise Erro("Escolha o plano.")
    b.execute("DELETE FROM contratos WHERE cliente=? AND forma='cortesia'", (x["id"],))
    if ate: b.execute("INSERT INTO contratos(cliente,ref,plano,valor,forma,estado,pago_ate,quando) VALUES(?,'cortesia',?,0,'cortesia','cancelada',?,?)", (x["id"], d["plano"], ate.isoformat(), time.time()))


def admin_senha(d, b):
    x = o_cliente(d, b)
    if x["admin"]: raise Erro("A senha master só é trocada pelo código enviado ao e-mail.", 403)
    return {"codigo": link_senha(b, x["id"])}


def admin_email(d, c):
    """Fora da trava do banco, porque o Gmail demora. Liga o e-mail de recuperação. Pede a senha master de novo e só guarda depois que uma mensagem de teste sai de verdade."""
    if not c["admin"]: raise Erro("Este cadastro não é de administrador.", 403)
    limitar("admin")
    if not confere(d.get("master"), c["senha"]): raise Erro("Senha master errada.", 403)
    tentativas.pop("admin", None)
    email, senha = texto(d, "email", 100, "Escreva o seu e-mail.").lower(), re.sub(r"\s", "", str(d.get("senha") or ""))
    if not re.fullmatch(r"[a-z0-9._%+-]+@[a-z0-9-]+(\.[a-z0-9-]+)+", email): raise Erro("Confira o e-mail.")
    if not re.fullmatch(r"[a-zA-Z]{16}", senha): raise Erro("A senha de app do Google tem 16 letras. Não é a senha do seu e-mail.")
    try: correio.mandar("E-mail de recuperação ligado no My.Encartes", "Deu certo. Se você esquecer a senha master, o código chega aqui.", {"email": email, "senha": senha})
    except smtplib.SMTPAuthenticationError: raise Erro("O Google recusou. Confira o e-mail e a senha de app.") from None
    except (OSError, smtplib.SMTPException): raise Erro("Não consegui mandar o e-mail de teste. Confira a internet e tente de novo.", 502) from None
    correio.guardar(email, senha)
    with banco() as b: return {"painel": painel_admin(b)}


def admin_foto(d, b):
    """Tira do acervo, mas guarda o arquivo: os encartes que já usam a foto continuam iguais."""
    if type(d.get("id")) is not int or not b.execute("UPDATE opcoes SET estado='fora' WHERE id=? AND estado='boa'", (d["id"],)).rowcount: raise Erro("Foto não encontrada.", 404)


def perfil(d, b, c):
    logo, tel = d.get("logo") or "", d.get("tel") or ""
    if logo and not (isinstance(logo, str) and len(logo) < 900_000 and re.fullmatch(r"data:image/png;base64,[A-Za-z0-9+/=]+", logo)): raise Erro("Não consegui guardar esse logotipo.")
    if not isinstance(d.get("delivery"), bool): raise Erro("Marque se faz delivery ou não.")
    p = {"nome": texto(d, "nome", 60, "Escreva o nome do estabelecimento."), "endereco": texto(d, "endereco", 110, "Escreva o endereço."), "zap": telefone(d.get("zap"), "Confira o WhatsApp com DDD."),
         "tel": telefone(tel, "Confira o número de contato com DDD.") if tel else "", "logo": logo, "delivery": d["delivery"]}
    b.execute("UPDATE clientes SET perfil=? WHERE id=?", (json.dumps(p), c["id"]))


def fundo_dele(d, b, c):
    fundo = d.get("fundo") or ""
    if fundo and not (isinstance(fundo, str) and b.execute("SELECT 1 FROM fundos WHERE cliente=? AND arquivo<>'' AND 'fundos/'||arquivo=?", (c["id"], fundo)).fetchone()): raise Erro("Fundo não encontrado.", 404)
    return fundo


def so_pago(tema, plano):
    if tema.strip().lower() == "personalizado" and not plano: raise Erro("O tema Personalizado faz parte dos planos pagos.", 402)


def os_destaques(d, antes=0):
    """Quantos dos primeiros produtos saem em destaque."""
    n = d.get("destaques", antes)
    if type(n) is not int or n not in (0, 4, 8): raise Erro("Escolha 4 ou 8 produtos em destaque.")
    return n


def pedido(d, b, c):
    atual = plano_atual(b, c); plano = atual["plano"] if atual else ""
    if plano:
        if feitos_no_mes(b, c, atual) >= por_mes(atual): raise Erro(f"Você já fez os {PLANOS[plano]['mes']} encartes deste mês. {aviso_do_mes(atual)}", 402)
    elif time.time() > c["inicio"] + DURACAO: raise Erro("Assine um plano para continuar fazendo encartes.", 402)
    elif b.execute("SELECT COUNT(*) FROM pedidos WHERE cliente=? AND COALESCE(plano,'')=''", (c["id"],)).fetchone()[0] >= LIMITE: raise Erro("Para fazer o 3º encarte, você precisa ser premium.", 402)
    itens, maximo = d.get("itens"), d.get("max")
    if maximo not in (PLANOS[plano]["tamanhos"] if plano else (12, 24)): raise Erro("Escolha 12 ou 24 produtos." if maximo != 48 else "O encarte de 48 produtos é do plano Completo.")
    if not isinstance(itens, list) or not 1 <= len(itens) <= maximo or not all(isinstance(x, str) and len(x) <= 160 and re.fullmatch(r"\S.*\s(R\$\s*)?\d{1,4}[.,]\d{2}", x) for x in itens): raise Erro("Confira a lista de produtos e preços.")
    destaques = os_destaques(d)
    try: de, ate = date.fromisoformat(d["de"]), date.fromisoformat(d["ate"])
    except (KeyError, TypeError, ValueError): raise Erro("Escolha o período de validade.") from None
    if ate < de: raise Erro("O último dia precisa ser depois do primeiro.")
    p = {"nome": texto(d, "nome", 80, "Dê um nome para o encarte."), "itens": itens, "max": maximo, "destaques": destaques, "de": de.isoformat(), "ate": ate.isoformat()} | {k: texto(d, k, 60, "Escolha tema, cor e letra.") for k in ("tema", "cor", "letra")} | {"fundo": fundo_dele(d, b, c)}
    so_pago(p["tema"], atual)
    b.execute("INSERT INTO pedidos(cliente,dados,quando,plano) VALUES(?,?,?,?)", (c["id"], json.dumps(p), time.time(), plano))
    # o que ainda não tem foto recebe a do acervo ou a que a IA já achou antes
    for nome in {nome_do_item(x) for x in itens}:
        k = chave(nome)
        if b.execute("SELECT 1 FROM fotos WHERE cliente=? AND chave=?", (c["id"], k)).fetchone(): continue
        v = achar_foto(b, nome, bool(atual))
        if v: guardar_foto(b, c, k, v)


def meu_pedido(d, b, c):
    p = b.execute("SELECT * FROM pedidos WHERE id=? AND cliente=?", (d["id"], c["id"])).fetchone() if type(d.get("id")) is int else None
    if not p: raise Erro("Encarte não encontrado.", 404)
    return json.loads(p["dados"])


def vestir(b, id, p): b.execute("UPDATE pedidos SET dados=? WHERE id=?", (json.dumps(p), id))


def visual(d, b, c):
    """Troca tema, cor, fundo e destaques de um encarte que já existe. Não conta como encarte novo."""
    p = meu_pedido(d, b, c); fundo = fundo_dele(d, b, c)
    if d.get("tema") != p["tema"] and isinstance(d.get("tema"), str): so_pago(d["tema"], plano_atual(b, c))
    vestir(b, d["id"], p | {k: texto(d, k, 60, "Escolha tema e cor.") for k in ("tema", "cor")} | {"fundo": fundo, "destaques": os_destaques(d, p.get("destaques", 0))})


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
    # só alimenta o acervo com produto que está em um encarte do cliente. No teste a foto fica só com ele, porque a conferência usa IA
    elif k in meus and plano_atual(b, c): oferecer(b, c, escrito, v.split(",", 1)[1])


def esquecer_oferta(b, c, nome):
    """O cliente desistiu da foto antes de ela ser conferida."""
    for o in b.execute("SELECT * FROM opcoes WHERE cliente=? AND grupo=? AND estado='espera'", (c["id"], grupo(nome))).fetchall(): apagar_opcao(b, o)


def com_ia(faz, desligada):
    """Os erros da IA viram um aviso que a pessoa entende."""
    try: return faz()
    except ia.SemIA as e: print("IA sem acesso:", e, file=sys.stderr); raise Erro(desligada, 503) from e
    except (anthropic.RateLimitError, openai.RateLimitError) as e: raise Erro("A IA está ocupada. Tente de novo em instantes.", 503) from e
    except (anthropic.APIStatusError, openai.APIStatusError) as e: print("IA recusou:", e.status_code, e.message, file=sys.stderr); raise Erro("A IA não respondeu agora. Tente de novo.", 502) from e
    except (anthropic.APIConnectionError, openai.APIConnectionError, ValueError, StopIteration, KeyError, OSError) as e: print("IA falhou:", repr(e), file=sys.stderr); raise Erro("A IA não respondeu agora. Tente de novo.", 502) from e


def as_cores(d):
    cores = d.get("cores") or []
    if not isinstance(cores, list) or len(cores) > 3 or not all(isinstance(x, str) and re.fullmatch(r"#[0-9a-fA-F]{6}", x) for x in cores): raise Erro("Cores inválidas.")
    return cores


SEM_FUNDO = "A criação de fundos com a IA ainda não foi ligada."


def reservar_fundo(b, c, tema, ideia=""):
    """A vaga é reservada antes, para cliques repetidos não passarem do limite, e devolvida se a IA falhar."""
    if not ia.faz_fundo(): raise Erro(SEM_FUNDO, 503)
    if not fundos_restam(b, c) or b.execute("SELECT COUNT(*) FROM fundos WHERE quando>?", (time.time() - 86400,)).fetchone()[0] >= FUNDOS_DIA: raise Erro("O limite de fundos com a IA foi atingido.", 429)
    return b.execute("INSERT INTO fundos(cliente,tema,arquivo,quando,ideia) VALUES(?,?,'',?,?)", (c["id"], tema, time.time(), ideia)).lastrowid


def desenhar_fundo(vaga, tema, cores, ideia=""):
    """Fora da trava do banco, porque a IA demora."""
    try:
        im = com_ia(lambda: ia.criar_fundo(tema, cores, ideia), SEM_FUNDO); arquivo = secrets.token_hex(8) + ".webp"; im.save(FUNDOS / arquivo, quality=88, method=3); return arquivo
    except BaseException as e:
        with banco() as b: b.execute("DELETE FROM fundos WHERE id=?", (vaga,))
        if ideia and isinstance(e.__cause__, openai.BadRequestError): raise Erro("A IA não aceitou essa descrição. Escreva de outro jeito, sem marcas nem pessoas famosas.") from e
        raise


def criar_fundo(d, c):
    """Um cenário só deste cliente, para um encarte que já existe."""
    cores = as_cores(d)
    with banco() as b:
        p = meu_pedido(d, b, c)
        if not plano_atual(b, c): raise Erro("O fundo exclusivo faz parte dos planos pagos.", 402)
        vaga = reservar_fundo(b, c, p["tema"])
    arquivo = desenhar_fundo(vaga, p["tema"], cores)
    with banco() as b:
        b.execute("UPDATE fundos SET arquivo=? WHERE id=?", (arquivo, vaga))
        agora = meu_pedido(d, b, c)  # o cliente pode ter mudado o encarte enquanto a IA trabalhava
        if agora["tema"] == p["tema"]: vestir(b, d["id"], agora | {"fundo": f"fundos/{arquivo}"})
        return estado(b, c)


def criar_tema(d, c):
    """O cliente descreve o tema e a IA cria o cenário no modelo do encarte. Só no plano Completo. Fica guardado para os próximos encartes."""
    nome, ideia, cores = texto(d, "nome", 24, "Dê um nome curto para o tema, com até 24 letras."), texto(d, "ideia", 300, "Escreva como você quer o tema, em até 300 letras."), as_cores(d)
    with banco() as b:
        x = plano_atual(b, c)
        if not x or x["plano"] != "Completo": raise Erro("O tema personalizado com IA é do plano Completo.", 402)
        vaga = reservar_fundo(b, c, nome, ideia)
    arquivo = desenhar_fundo(vaga, nome, cores, ideia)
    with banco() as b: b.execute("UPDATE fundos SET arquivo=? WHERE id=?", (arquivo, vaga)); return estado(b, c) | {"criado": f"fundos/{arquivo}"}


def buscar_foto(d, c):
    """Fora da trava do banco, porque a IA demora."""
    nome = texto(d, "nome", 160, "Produto não encontrado."); k, agora = chave(nome), time.time()
    with banco() as b:
        # só procura produto que está em um encarte do cliente
        if k not in {chave(nome_do_item(x)) for p in b.execute("SELECT dados FROM pedidos WHERE cliente=?", (c["id"],)) for x in json.loads(p["dados"])["itens"]}: raise Erro("Produto não encontrado.")
        contrato = plano_atual(b, c); pronta = achar_foto(b, nome, bool(contrato))
        if pronta: guardar_foto(b, c, k, pronta); return estado(b, c)
        if not contrato: raise Erro("A busca com a IA é apenas para assinantes. Escolha do acervo ou envie a sua foto.", 402)
        if not ia.ligada(): raise Erro("A busca com a IA ainda não foi ligada.", 503)
        if b.execute("SELECT COUNT(*) FROM buscas WHERE cliente=? AND quando>?", (c["id"], agora - 30 * 86400)).fetchone()[0] >= BUSCAS_PLANO or b.execute("SELECT COUNT(*) FROM buscas WHERE quando>?", (agora - 86400,)).fetchone()[0] >= BUSCAS_DIA:
            raise Erro("O limite de buscas com a IA foi atingido. Envie a sua foto.", 429)
        b.execute("INSERT INTO buscas VALUES(?,?)", (c["id"], agora))
    r = com_ia(lambda: ia.buscar(nome, acervo), "A busca com a IA ainda não foi ligada.")
    if not r: raise Erro("Não achei uma foto confiável. Envie a sua.", 404)
    with banco() as b:
        if "acervo" in r: guardar_foto(b, c, k, f"acervo/{r['acervo']}.webp")
        else:
            im = limpar(r["imagem"], fino=True) or r["imagem"].convert("RGBA"); im.thumbnail((448, 448))
            arquivo = secrets.token_hex(8) + ".webp"; im.save(ACHADAS / arquivo, quality=84, method=3)
            b.execute("INSERT INTO achadas VALUES(?,?,?,?,?) ON CONFLICT(chave) DO UPDATE SET arquivo=excluded.arquivo,nome=excluded.nome,origem=excluded.origem", (k, arquivo, r["nome"], r["origem"], agora))
            guardar_foto(b, c, k, f"achadas/{arquivo}")
        return estado(b, c)


ADMIN = {"admin-liberar": admin_liberar, "admin-senha": admin_senha, "admin-foto": admin_foto}
ABERTAS, FECHADAS = {"cadastro": cadastro, "entrar": entrar, "entrar-admin": entrar_admin, "esqueci": esqueci, "nova-senha": nova_senha, "esqueci-master": esqueci_master, "senha-master": senha_master}, {"perfil": perfil, "pedido": pedido, "visual": visual, "foto": foto}
DEMORADAS = {"buscar-foto": buscar_foto, "criar-fundo": criar_fundo, "criar-tema": criar_tema, "admin-email": admin_email} | {k: (lambda d, c, f=f: cobrar(f, d, c)) for k, f in {"assinar": assinar, "conferir-plano": conferir_plano, "cancelar-plano": cancelar_plano}.items()}  # fora da trava do banco


class Pagina(SimpleHTTPRequestHandler):
    def __init__(self, *a): super().__init__(*a, directory=str(SITE))
    def log_message(self, *a): pass
    def list_directory(self, caminho): self.send_error(404)

    def end_headers(self):
        self.send_header("X-Content-Type-Options", "nosniff"); self.send_header("Cache-Control", "no-cache"); super().end_headers()

    def translate_path(self, caminho):
        m = re.fullmatch(r"/(acervo|achadas|opcoes|fundos)/([a-z0-9-]+\.webp)", unquote(urlsplit(caminho).path))
        return str({"acervo": PASTA, "achadas": ACHADAS, "opcoes": OPCOES, "fundos": FUNDOS}[m[1]] / m[2]) if m else super().translate_path(caminho)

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
        if rota == "/api/admin":
            with banco() as b: c = self.sessao(b); dados = c and c["admin"] and painel_admin(b)
            return self.responder(dados or {"erro": "Este cadastro não é de administrador." if c else "Entre no seu cadastro."}, 200 if dados else 403 if c else 401)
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
                if rota in ADMIN:
                    if not c["admin"]: raise Erro("Este cadastro não é de administrador.", 403)
                    r = ADMIN[rota](d, b); return self.responder((r or {}) | {"painel": painel_admin(b)})
                if rota in FECHADAS: FECHADAS[rota](d, b, c); return self.responder(estado(b, b.execute("SELECT * FROM clientes WHERE id=?", (c["id"],)).fetchone()))
            if rota not in DEMORADAS: raise Erro("Não encontrado.", 404)
            self.responder(DEMORADAS[rota](d, c))
        except Erro as e: self.responder({"erro": str(e)}, e.codigo)
        except ValueError: self.responder({"erro": "Pedido inválido."}, 400)
        except ConnectionError: pass
        except Exception as e: print("Falha:", repr(e), file=sys.stderr); self.responder({"erro": "Algo deu errado. Tente de novo."}, 500)


class Servidor(ThreadingHTTPServer):
    allow_reuse_address = os.name != "nt"  # no Windows, reaproveitar a porta deixaria dois servidores ligados ao mesmo tempo


if __name__ == "__main__":
    try: site = Servidor(("127.0.0.1", PORTA), Pagina)
    except OSError: sys.exit(f"O site já está ligado: abra http://localhost:{PORTA}")
    print(f"My.Encartes em http://localhost:{PORTA}, com {len(acervo.itens)} fotos no acervo", flush=True)
    for f in (vigiar_fila, vigiar_pagamentos): threading.Thread(target=f, daemon=True).start()
    site.serve_forever()
