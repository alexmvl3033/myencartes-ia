"""Envio de e-mail pelo Gmail do administrador. O e-mail e a senha de app ficam em dados/email.json, que nunca vai para o GitHub."""
import json, os, smtplib
from email.message import EmailMessage
from pathlib import Path

ARQUIVO = Path(os.environ.get("MYENCARTES_DADOS", Path(__file__).parent / "dados")) / "email.json"


def conta():
    try: c = json.loads(ARQUIVO.read_text(encoding="utf8")); return c if c["email"] and c["senha"] else None
    except (OSError, ValueError, KeyError, TypeError): return None


def sugerido():
    """E-mail já escolhido, mas ainda sem a senha de app: só preenche o formulário do painel."""
    try: c = json.loads(ARQUIVO.read_text(encoding="utf8")); return "" if c["senha"] else c["email"]
    except (OSError, ValueError, KeyError, TypeError): return ""


def guardar(email, senha):
    novo = ARQUIVO.with_suffix(".novo"); novo.write_text(json.dumps({"email": email, "senha": senha}), encoding="utf8"); os.replace(novo, ARQUIVO)


def escondido():
    """E-mail para mostrar na tela sem entregar inteiro: al***@gmail.com."""
    c = conta()
    if c: nome, casa = c["email"].split("@"); return f"{nome[:2]}***@{casa}"


def mandar(assunto, texto, c=None):
    """O administrador manda para ele mesmo."""
    c = c or conta(); m = EmailMessage()
    m["Subject"], m["From"], m["To"] = assunto, f"My.Encartes <{c['email']}>", c["email"]; m.set_content(texto)
    with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=15) as s: s.login(c["email"], c["senha"]); s.send_message(m)
