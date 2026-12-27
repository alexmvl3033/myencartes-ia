"""Libera o plano Completo sem cobrança para um cliente já cadastrado. Uso: python ferramentas/cortesia.py TELEFONE AAAA-MM-DD"""
import os, sqlite3, sys, time
from datetime import date
from pathlib import Path

telefone, ate = sys.argv[1], date.fromisoformat(sys.argv[2]).isoformat()
dados = Path(os.environ.get("MYENCARTES_DADOS") or Path(__file__).parent.parent / "servidor" / "dados")
b = sqlite3.connect(f"file:{(dados / 'myencartes.db').as_posix()}?mode=rw", uri=True, timeout=10)
c = b.execute("SELECT id FROM clientes WHERE telefone=?", (telefone,)).fetchone()
if not c: sys.exit("Nenhum cadastro com esse telefone.")
copia = sqlite3.connect(dados / f"antes-da-cortesia-{int(time.time())}.db"); b.backup(copia); copia.close()
with b:
    b.execute("DELETE FROM contratos WHERE cliente=? AND forma='cortesia'", c)
    b.execute("INSERT INTO contratos(cliente,ref,plano,valor,forma,estado,pago_ate,quando) VALUES(?,'cortesia','Completo',0,'cortesia','cancelada',?,?)", (c[0], ate, time.time()))
print("Liberado até", ate)
