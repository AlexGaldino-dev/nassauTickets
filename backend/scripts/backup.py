"""Backup do banco. SQLite: cópia consistente (API de backup). MySQL: mysqldump.
Uso: python scripts/backup.py   (lê DATABASE_URL do .env). Agende via cron (ex.: a cada hora)."""
import os
import shutil
import sqlite3
import subprocess
from datetime import datetime
from urllib.parse import urlparse

from dotenv import load_dotenv

load_dotenv()
url = os.getenv("DATABASE_URL", "sqlite:///lab_atendimento.db")
os.makedirs("backups", exist_ok=True)
stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
if url.startswith("sqlite"):
    origem = url.replace("sqlite:///", "")
    origem = origem if os.path.exists(origem) else os.path.join("instance", origem)
    destino = f"backups/lab_{stamp}.db"
    src, dst = sqlite3.connect(origem), sqlite3.connect(destino)
    src.backup(dst)
    dst.close(); src.close()
else:
    u = urlparse(url)
    destino = f"backups/lab_{stamp}.sql"
    with open(destino, "w") as f:
        subprocess.run(["mysqldump", "-h", u.hostname, "-P", str(u.port or 3306), "-u", u.username,
                        "--single-transaction", u.path.lstrip("/")], stdout=f, check=True,
                       env={**os.environ, "MYSQL_PWD": u.password or ""})
print("Backup gerado:", destino)
