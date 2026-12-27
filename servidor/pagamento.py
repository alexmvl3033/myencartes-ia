"""Conversa com o Asaas, que cobra as assinaturas. O cartão é digitado só na página deles: nada passa por aqui."""
import json, os, re, ssl, urllib.error, urllib.request
from pathlib import Path
from urllib.parse import quote
import certifi

ARQUIVO = Path(__file__).parent / "chave-asaas.txt"  # fica só no computador, fora do site e do GitHub
TESTE, REAL = "https://api-sandbox.asaas.com/v3", "https://api.asaas.com/v3"
PAGO = {"CONFIRMED", "RECEIVED", "RECEIVED_IN_CASH", "DUNNING_RECEIVED"}
ABERTO = {"PENDING", "OVERDUE", "AWAITING_RISK_ANALYSIS"}


class SemPagamento(Exception): pass


class Recusado(Exception):
    def __init__(self, codigo, texto): super().__init__(texto); self.codigo = codigo


def chave(): return (ARQUIVO.read_text(encoding="utf-8-sig").strip() if ARQUIVO.exists() else "") or os.environ.get("ASAAS_API_KEY", "")


def endereco():
    """Chave de teste vai para o ambiente de testes. A de verdade só vale com MYENCARTES_COBRAR=sim, para ninguém ser cobrado sem querer."""
    k = chave()
    if k.startswith("$aact_hmlg_"): return TESTE
    if k.startswith("$aact_prod_") and os.environ.get("MYENCARTES_COBRAR") == "sim": return REAL
    raise SemPagamento("sem chave do Asaas" if not k else "chave de verdade sem MYENCARTES_COBRAR=sim, ou chave que não é do Asaas")


def modo():
    try: return "teste" if endereco() == TESTE else "real"
    except SemPagamento: return ""


def pedir(metodo, rota, dados=None):
    r = urllib.request.Request(endereco() + rota, method=metodo, data=json.dumps(dados).encode() if dados is not None else None,
                               headers={"access_token": chave(), "Content-Type": "application/json", "User-Agent": "MyEncartes/1.0"})
    try:
        with urllib.request.urlopen(r, timeout=25, context=ssl.create_default_context(cafile=certifi.where())) as x: return json.loads(x.read() or b"{}")
    except urllib.error.HTTPError as e:
        try: erro = json.loads(e.read())["errors"][0]
        except (ValueError, LookupError, TypeError): erro = {}
        if e.code in (401, 403): raise SemPagamento(f"o Asaas recusou a chave: {erro.get('code')}") from None
        raise Recusado(e.code, str(erro.get("description") or "")) from None


def criar_cliente(nome, doc): return pedir("POST", "/customers", {"name": nome, "cpfCnpj": doc})["id"]


def criar_assinatura(cliente, forma, valor, vence, descricao, ref, anual=False):
    return pedir("POST", "/subscriptions", {"customer": cliente, "billingType": forma, "value": valor, "nextDueDate": vence, "cycle": "YEARLY" if anual else "MONTHLY", "description": descricao, "externalReference": ref})["id"]


def achar_assinaturas(ref): return [x["id"] for x in pedir("GET", "/subscriptions?externalReference=" + quote(ref))["data"] if x.get("externalReference") == ref and not x.get("deleted")]


def cancelar(assinatura):
    try: pedir("DELETE", "/subscriptions/" + quote(assinatura))
    except Recusado as e:
        if e.codigo != 404: raise


def cobrancas(assinatura): return [x for x in pedir("GET", f"/subscriptions/{quote(assinatura)}/payments?limit=100")["data"] if not x.get("deleted")]


def documento(v):
    """CPF ou CNPJ só com os caracteres que valem, ou None se os dígitos não conferem. O CNPJ novo pode ter letras."""
    n = re.sub(r"[^0-9A-Z]", "", v.upper()) if isinstance(v, str) and len(v) <= 30 else ""
    def digito(base, pesos): r = sum((ord(c) - 48) * p for c, p in zip(base, pesos)) % 11; return "0" if r < 2 else str(11 - r)
    if len(set(n)) < 2: return None
    if re.fullmatch(r"[0-9]{11}", n): a = digito(n[:9], range(10, 1, -1)); return n if n[9:] == a + digito(n[:9] + a, range(11, 1, -1)) else None
    if re.fullmatch(r"[0-9A-Z]{12}[0-9]{2}", n): p = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]; a = digito(n[:12], p); return n if n[12:] == a + digito(n[:12] + a, [6] + p) else None
