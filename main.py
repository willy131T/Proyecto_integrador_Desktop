import sys
import subprocess
import threading
from pathlib import Path

# Auto-detección y cambio transparente al entorno virtual (solo en modo script, no en .exe)
base_dir = Path(__file__).resolve().parent
if not getattr(sys, "frozen", False):
    venv_python = base_dir / "venv" / "Scripts" / "python.exe"
    if venv_python.exists():
        try:
            is_in_venv = Path(sys.executable).resolve() == venv_python.resolve()
        except Exception:
            is_in_venv = False
        if not is_in_venv:
            print(f"🔄 Activando entorno virtual automáticamente: {venv_python}")
            sys.exit(subprocess.call([str(venv_python)] + sys.argv))
    sys.path.insert(0, str(base_dir))

from config.database import init_db, get_db
from src.models.usuario import Usuario
from src.utils.seed_data import seed_database
from src.ui.app import OdontoApp


def _bootstrap_db_async() -> None:
    """Sincroniza tablas y datos semilla en segundo plano sin retrasar el arranque de la ventana."""
    try:
        init_db()
        with get_db() as db:
            if db.query(Usuario).first() is None:
                print("🌱 Base de datos vacía. Poblado inicial automático en proceso...")
                seed_database()
    except Exception as exc:
        print(f"⚠️ Aviso al sincronizar BD en segundo plano: {exc}")


def main() -> None:
    print("🚀 Iniciando OdontoCloud Desktop...")
    threading.Thread(target=_bootstrap_db_async, daemon=True).start()
    app = OdontoApp()
    app.mainloop()


if __name__ == "__main__":
    main()
