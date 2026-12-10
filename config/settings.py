import os
import sys
from pathlib import Path
from dotenv import load_dotenv

IS_FROZEN = getattr(sys, 'frozen', False)
# En modo .exe congelado, los recursos empaquetados viven en sys._MEIPASS y los archivos externos junto al .exe
RESOURCE_DIR = Path(getattr(sys, '_MEIPASS', Path(__file__).resolve().parent.parent))
BASE_DIR = Path(sys.executable).resolve().parent if IS_FROZEN else Path(__file__).resolve().parent.parent

for _env_candidate in (
    Path.cwd() / '.env',
    BASE_DIR / '.env',
    BASE_DIR.parent / '.env',
    BASE_DIR.parent.parent / '.env',
    Path(__file__).resolve().parent.parent / '.env',
):
    if _env_candidate.exists():
        load_dotenv(_env_candidate)
        break

APP_NAME = os.getenv('APP_NAME', 'OdontoCloud Desktop')
APP_VERSION = '2.0.0'

# Base de datos: Si no se define DATABASE_URL, usa SQLite local como respaldo resiliente
DATABASE_URL = os.getenv('DATABASE_URL', '').strip()
if not DATABASE_URL:
    DATABASE_URL = f"sqlite:///{BASE_DIR / 'consultorio_dental.db'}"
elif DATABASE_URL.startswith('postgres://'):
    DATABASE_URL = DATABASE_URL.replace('postgres://', 'postgresql+psycopg://', 1)
elif DATABASE_URL.startswith('postgresql://') and not ('+' in DATABASE_URL.split('://')[0]):
    DATABASE_URL = DATABASE_URL.replace('postgresql://', 'postgresql+psycopg://', 1)

ASSETS_DIR = RESOURCE_DIR / 'assets'
_reports_base = Path.cwd() if IS_FROZEN and (Path.cwd() / '.env').exists() else BASE_DIR
REPORTS_DIR = _reports_base / 'reportes'
try:
    REPORTS_DIR.mkdir(exist_ok=True)
except OSError:
    REPORTS_DIR = Path.home() / 'Documents' / 'OdontoCloud_Reportes'
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

THEME = {
    'primary': '#0284C7',
    'primary_hover': '#0369A1',
    'secondary': '#0D9488',
    'secondary_hover': '#0F766E',
    'accent': '#38BDF8',
    'success': '#10B981',
    'warning': '#F59E0B',
    'danger': '#EF4444',
    'bg_dark': '#0F172A',
    'card_dark': '#1E293B',
    'card_light': '#FFFFFF',
    'text_dark': '#0F172A',
    'text_light': '#F8FAFC',
    'text_muted': '#94A3B8'
}
