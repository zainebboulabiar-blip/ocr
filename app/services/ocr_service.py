import re
import pytesseract
import cv2
import numpy as np
from pathlib import Path
from typing import List, Dict, Optional, Tuple
import pdf2image
import pdfplumber
from app.config import TESSERACT_PATH, OCR_LANGUAGE, RESOLUTION_DPI
from app.exceptions import OCRServiceError, FileReadError
import os
import logging

logger = logging.getLogger(__name__)

pytesseract.pytesseract.tesseract_cmd = TESSERACT_PATH

if TESSERACT_PATH != "tesseract" and not os.path.exists(TESSERACT_PATH):
    logger.warning(
        f"Tesseract introuvable à : {TESSERACT_PATH}. "
        "Vérifiez TESSERACT_PATH dans .env"
    )

# Reconnaît "2020" ou "20" suivi de "20", "21", etc.
_YEAR_RE = re.compile(r'^20\d{2}$')


class OCRService:
    """Extraction de texte depuis PDF ou image.

    Stratégie PDF (du plus fiable au moins fiable) :
      1. Extraction par positions de mots (pdfplumber) — colonnes respectées
      2. pdf2image + Tesseract — pour PDF scannés sans texte natif

    Stratégie image :
      - Prétraitement OpenCV + Tesseract
    """

    # ─────────────────────────────────────────────────────────────────────────
    # Point d'entrée
    # ─────────────────────────────────────────────────────────────────────────

    @staticmethod
    def extract_text_from_file(file_path: str) -> str:
        ext = Path(file_path).suffix.lower()
        logger.info(f"Extraction : {file_path} ({ext})")
        if ext == ".pdf":
            return OCRService.extract_text_from_pdf(file_path)
        elif ext in {".jpg", ".jpeg", ".png", ".tiff", ".bmp"}:
            return OCRService.extract_text_from_image(file_path)
        else:
            raise FileReadError(f"Format non supporté : {ext}")

    # ─────────────────────────────────────────────────────────────────────────
    # PDF
    # ─────────────────────────────────────────────────────────────────────────

    @staticmethod
    def extract_text_from_pdf(pdf_path: str) -> str:
        """Tente d'abord l'extraction positionnelle (texte natif),
        puis OCR sur image si le PDF est scanné."""
        try:
            text = OCRService._extract_by_word_positions(pdf_path)
            if text and len(text.strip()) > 30:
                logger.info(f"PDF extrait par positions : {len(text)} caractères")
                return text
        except Exception as e:
            logger.warning(f"Extraction positionnelle échouée : {e}")

        logger.info("Fallback OCR image pour PDF scanné…")
        return OCRService._extract_via_image_ocr(pdf_path)

    @staticmethod
    def _extract_by_word_positions(pdf_path: str) -> str:
        """Extrait chaque page en regroupant les mots par ligne (y) et colonne (x).

        Algorithme :
        1. Extraire tous les mots avec leurs coordonnées (x0, top, x1, bottom).
        2. Regrouper par ligne via la coordonnée y (tolérance 4 px).
        3. Détecter la ligne d'en-tête des années (contient ≥2 années 20XX).
        4. Mémoriser la position x-centre de chaque colonne d'année.
        5. Pour chaque ligne de données :
           - Les mots dont le x-centre tombe dans une plage d'année → valeur de cette année
           - Les autres → libellé / REF / note
           - Concaténer les fragments numériques d'une même colonne
             ("3" "086" "745" "557" → "3086745557")
        """
        all_lines: List[str] = []

        with pdfplumber.open(pdf_path) as pdf:
            for page_num, page in enumerate(pdf.pages):
                lines = OCRService._parse_page_by_positions(page)
                all_lines.extend(lines)
                logger.debug(f"Page {page_num+1} : {len(lines)} lignes extraites")

        return "\n".join(all_lines)

    @staticmethod
    def _parse_page_by_positions(page) -> List[str]:
        """Analyse une page et retourne une liste de lignes textuelles."""

        words = page.extract_words(x_tolerance=5, y_tolerance=3)
        if not words:
            return []

        # ── 1. Regrouper les mots par ligne (bucket de 4 px) ─────────────
        row_buckets: Dict[int, List[dict]] = {}
        for w in words:
            y_key = int(float(w["top"]) // 4) * 4
            row_buckets.setdefault(y_key, []).append(w)

        sorted_rows = [
            sorted(row_buckets[y], key=lambda w: float(w["x0"]))
            for y in sorted(row_buckets)
        ]

        # ── 2. Détecter la ligne d'en-tête des années ───────────────────
        year_cols: Dict[str, float] = {}   # {"2020": x_center, ...}
        output_lines: List[str] = []

        for row in sorted_rows:
            detected = OCRService._detect_year_header(row)
            if detected and len(detected) >= 2:
                year_cols = detected
                # Inclure la ligne d'en-tête telle quelle
                output_lines.append(" ".join(w["text"] for w in row))
                continue

            if not year_cols:
                # Avant l'en-tête : sortie simple
                output_lines.append(" ".join(w["text"] for w in row))
                continue

            # ── 3. Ligne de données : assigner chaque mot à sa colonne ──
            line = OCRService._reconstruct_row(row, year_cols)
            if line:
                output_lines.append(line)

        return output_lines

    @staticmethod
    def _detect_year_header(row: List[dict]) -> Dict[str, float]:
        """Détecte les années dans une ligne et retourne {année: x_centre}.

        Gère les formats :
          - "2020"       → 1 token
          - "2" + "020"  → 2 tokens (séparateur milliers)
        """
        found: Dict[str, float] = {}
        i = 0
        while i < len(row):
            tok = row[i]["text"]

            # Format "2020" (un seul token)
            if _YEAR_RE.match(tok):
                yr = tok
                xc = (float(row[i]["x0"]) + float(row[i]["x1"])) / 2
                found[yr] = xc
                i += 1
                continue

            # Format "2 020" → tokens "2" puis "020" / "021" / "022" / "023"
            if tok == "2" and i + 1 < len(row):
                nxt = row[i + 1]["text"]
                if re.match(r"^0[0-9]{2}$", nxt):
                    yr = "20" + nxt
                    if 2000 <= int(yr) <= 2035:
                        xc = (float(row[i]["x0"]) + float(row[i + 1]["x1"])) / 2
                        found[yr] = xc
                        i += 2
                        continue

            i += 1

        return found

    @staticmethod
    def _reconstruct_row(
        row: List[dict],
        year_cols: Dict[str, float],
    ) -> str:
        """Reconstruit une ligne en assignant chaque mot à sa colonne d'année.

        Les mots hors colonnes d'années forment le libellé / REF.
        Les fragments numériques d'une même colonne sont concaténés :
        "3" "086" "745" "557" → "3086745557".
        """
        if not row:
            return ""

        # Calculer les bornes de chaque colonne d'année
        sorted_yc = sorted(year_cols.items(), key=lambda kv: kv[1])
        boundaries: List[Tuple[str, float, float]] = []
        for j, (yr, xc) in enumerate(sorted_yc):
            lo = (sorted_yc[j - 1][1] + xc) / 2 if j > 0 else xc - 100
            hi = (xc + sorted_yc[j + 1][1]) / 2 if j < len(sorted_yc) - 1 else xc + 100
            boundaries.append((yr, lo, hi))

        label_tokens: List[str] = []
        col_tokens: Dict[str, List[str]] = {yr: [] for yr, _, _ in boundaries}

        for w in row:
            xc = (float(w["x0"]) + float(w["x1"])) / 2
            assigned = False
            for yr, lo, hi in boundaries:
                if lo <= xc <= hi:
                    col_tokens[yr].append(w["text"])
                    assigned = True
                    break
            if not assigned:
                label_tokens.append(w["text"])

        # Concaténer les fragments de chaque colonne (→ un seul nombre)
        parts = label_tokens[:]
        for yr, _, _ in boundaries:
            frags = col_tokens[yr]
            if frags:
                # Tout coller : "3" "086" "745" "557" → "3086745557"
                parts.append("".join(frags))

        return " ".join(p for p in parts if p)

    @staticmethod
    def _extract_via_image_ocr(pdf_path: str) -> str:
        """PDF scanné : conversion en images puis Tesseract."""
        text = ""
        images = pdf2image.convert_from_path(pdf_path, dpi=RESOLUTION_DPI)
        for i, image in enumerate(images):
            arr = np.array(image)
            processed = OCRService._preprocess(arr)
            page_text = pytesseract.image_to_string(processed, lang=OCR_LANGUAGE)
            text += page_text + "\n"
            logger.debug(f"Page {i+1} OCR image : {len(page_text)} caractères")
        logger.info(f"OCR image terminé : {len(text)} caractères")
        return text

    # ─────────────────────────────────────────────────────────────────────────
    # Images
    # ─────────────────────────────────────────────────────────────────────────

    @staticmethod
    def extract_text_from_image(image_path: str) -> str:
        """Extrait le texte d'une image avec prétraitement OpenCV + Tesseract."""
        try:
            img = cv2.imread(image_path)
            if img is None:
                raise FileReadError(f"Impossible de lire l'image : {image_path}")
            processed = OCRService._preprocess(img)
            text = pytesseract.image_to_string(processed, lang=OCR_LANGUAGE)
            logger.info(f"OCR image : {len(text)} caractères extraits")
            return text
        except FileReadError:
            raise
        except Exception as e:
            raise OCRServiceError(f"Erreur OCR image : {e}")

    @staticmethod
    def _preprocess(img: np.ndarray) -> np.ndarray:
        """Prétraite une image pour améliorer la qualité OCR."""
        if img.ndim == 3:
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        else:
            gray = img
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        enhanced = clahe.apply(gray)
        _, binary = cv2.threshold(enhanced, 150, 255, cv2.THRESH_BINARY)
        return binary
