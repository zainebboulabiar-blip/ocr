import os
import sys
from dotenv import load_dotenv

try:
    load_dotenv()
except Exception as e:
    import logging
    logging.warning(f"Impossible de charger le fichier .env: {e}")

# Configuration générale
PROJECT_NAME = "Financial Data Extraction Microservice"
VERSION = "1.0.0"
DEBUG = os.getenv("DEBUG", "True").lower() == "true"

# Chemins
UPLOAD_DIR = os.path.join(os.path.dirname(__file__), "..", "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)

# Configuration OCR
OCR_LANGUAGE = os.getenv("OCR_LANGUAGE", "fra+eng")  # French + English
# Chemin Tesseract selon la plateforme
if sys.platform == "win32":
    _default_tesseract = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
else:
    _default_tesseract = "tesseract"  # Accessible via PATH sur Linux/macOS
TESSERACT_PATH = os.getenv("TESSERACT_PATH", _default_tesseract)

# Fichiers autorisés
ALLOWED_EXTENSIONS = {".pdf", ".jpg", ".jpeg", ".png", ".tiff", ".bmp", ".xlsx", ".xls"}
MAX_FILE_SIZE = 50 * 1024 * 1024  # 50 MB

MIN_CONFIDENCE = 0.3
RESOLUTION_DPI = 300
