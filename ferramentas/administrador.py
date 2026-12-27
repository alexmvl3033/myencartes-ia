"""Torna um cliente já cadastrado administrador do site. Uso: python ferramentas/administrador.py TELEFONE"""
import os, sqlite3, sys, time
from pathlib import Path

dados = Path(os.environ.get("MYENCARTES_DADOS") or Path(__file__).parent.parent / "servidor" / "dados")
b = sqlite3.connect(f"file:{(dados / 'myencartes.db').as_posix()}?mode=rw", uri=True, timeout=10)
c = b.execute("SELECT id FROM clientes WHERE telefone=?", (sys.argv[1],)).fetchone()
if not c: sys.exit("Nenhum cadastro com esse telefone.")
copia = sqlite3.connect(dados / f"antes-do-administrador-{int(time.time())}.db"); b.backup(copia); copia.close()
with b: b.execute("UPDATE clientes SET admin=1 WHERE id=?", c)
print("Agora é administrador.")
