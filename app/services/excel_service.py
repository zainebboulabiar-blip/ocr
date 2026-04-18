import logging
import re
from typing import Dict, List, Optional, Tuple
from app.models.schemas import FinancialLineItem, FinancialStatement
from app.exceptions import ParsingError

logger = logging.getLogger(__name__)

# Mapping REF OHADA → section
_REF_SECTION_MAP = {
    'A': 'ACTIF',
    'B': 'ACTIF',
    'C': 'PASSIF',
    'D': 'PASSIF',
    'T': 'COMPTE_RESULTAT',
    'R': 'COMPTE_RESULTAT',
    'X': 'COMPTE_RESULTAT',
    'F': 'FLUX',
}

# Codes REF OHADA valides (1 ou 2 lettres majuscules)
_REF_RE = re.compile(r'^[A-Z]{1,2}$')


class ExcelService:
    """Extraction des données financières OHADA depuis un fichier Excel (.xlsx/.xls)."""

    @staticmethod
    def extract_from_excel(file_path: str) -> Dict[str, Optional[FinancialStatement]]:
        """Lit un fichier Excel et retourne les 4 sections financières OHADA.

        Stratégie :
        1. Chercher la ligne d'en-tête contenant les années (2018..2030).
        2. Pour chaque ligne suivante, détecter un code REF OHADA en colonne A ou B.
        3. Lire les valeurs dans les colonnes correspondant aux années trouvées.

        Args:
            file_path: Chemin vers le fichier .xlsx ou .xls

        Returns:
            Dict avec les clés : actif, passif, compte_resultat, flux
        """
        try:
            import openpyxl
        except ImportError:
            raise ParsingError("openpyxl est requis pour traiter les fichiers Excel. "
                               "Installez-le avec : pip install openpyxl")

        try:
            wb = openpyxl.load_workbook(file_path, data_only=True)
        except Exception as e:
            raise ParsingError(f"Impossible d'ouvrir le fichier Excel : {e}")

        items: Dict[str, List[FinancialLineItem]] = {
            "ACTIF": [], "PASSIF": [], "COMPTE_RESULTAT": [], "FLUX": [],
        }

        # Traiter toutes les feuilles
        for sheet_name in wb.sheetnames:
            ws = wb[sheet_name]
            logger.info(f"Analyse de la feuille : {sheet_name}")

            rows = list(ws.iter_rows(values_only=True))
            if not rows:
                continue

            year_col_map, header_row_idx = ExcelService._find_header_row(rows)
            if not year_col_map:
                logger.warning(f"Aucune colonne d'année trouvée dans '{sheet_name}'")
                continue

            logger.info(f"En-têtes années trouvés : {year_col_map} (ligne {header_row_idx + 1})")

            for row in rows[header_row_idx + 1:]:
                item = ExcelService._parse_row(row, year_col_map)
                if item is None:
                    continue
                section = _REF_SECTION_MAP.get(item.ref[0].upper())
                if section:
                    items[section].append(item)

        logger.info(
            f"Excel parsé : ACTIF={len(items['ACTIF'])}, PASSIF={len(items['PASSIF'])}, "
            f"CR={len(items['COMPTE_RESULTAT'])}, FLUX={len(items['FLUX'])}"
        )

        def _make(key: str, label: str) -> Optional[FinancialStatement]:
            section_items = items[key]
            if not section_items:
                return None
            total: Dict[str, float] = {}
            for it in section_items:
                for yr, val in it.values.items():
                    if val and val > 0:
                        total[yr] = total.get(yr, 0) + val
            return FinancialStatement(
                statement_type=label,
                items=section_items,
                total=total or None,
            )

        return {
            "actif":           _make("ACTIF",           "ACTIF"),
            "passif":          _make("PASSIF",          "PASSIF"),
            "compte_resultat": _make("COMPTE_RESULTAT", "COMPTE DE RÉSULTAT"),
            "flux":            _make("FLUX",            "FLUX"),
        }

    # ── Helpers privés ───────────────────────────────────────────────────────

    @staticmethod
    def _find_header_row(rows: list) -> Tuple[Dict[str, int], int]:
        """Cherche la ligne contenant des années (ex: 2018, 2019 … 2030).

        Returns:
            (year_col_map, header_row_idx)
            year_col_map: {str(year): col_index}
            header_row_idx: index de la ligne d'en-tête
        """
        for idx, row in enumerate(rows):
            year_map: Dict[str, int] = {}
            for col_idx, cell in enumerate(row):
                if cell is None:
                    continue
                try:
                    val = int(str(cell).strip().replace(" ", "").replace(",", ""))
                    if 2015 <= val <= 2035:
                        year_map[str(val)] = col_idx
                except (ValueError, AttributeError):
                    pass
            if len(year_map) >= 2:  # Au moins 2 années pour confirmer
                return year_map, idx
        return {}, -1

    @staticmethod
    def _parse_row(
        row: tuple,
        year_col_map: Dict[str, int],
    ) -> Optional[FinancialLineItem]:
        """Essaie de parser une ligne Excel en FinancialLineItem.

        Le code REF peut être en colonne 0 ou 1.
        Le libellé est pris de la colonne adjacente au REF.
        """
        if not row or all(c is None for c in row):
            return None

        ref: Optional[str] = None
        label: str = ""
        ref_col: int = -1

        # Chercher le REF dans les 3 premières colonnes
        for col_idx in range(min(3, len(row))):
            cell = row[col_idx]
            if cell is None:
                continue
            candidate = str(cell).strip().upper()
            if _REF_RE.match(candidate) and candidate in _ref_section_keys():
                ref = candidate
                ref_col = col_idx
                break

        if ref is None:
            return None

        # Libellé : colonne juste après le REF
        for col_idx in range(ref_col + 1, min(ref_col + 4, len(row))):
            cell = row[col_idx]
            if cell and str(cell).strip():
                label = str(cell).strip()
                break

        if not label:
            label = ref

        # Valeurs par année
        values: Dict[str, float] = {}
        for year, col_idx in year_col_map.items():
            if col_idx >= len(row):
                continue
            cell = row[col_idx]
            if cell is None:
                continue
            try:
                raw = str(cell).strip().replace(" ", "").replace("\xa0", "")
                # Gérer formats français et anglais
                if "," in raw and "." in raw:
                    if raw.rindex(",") > raw.rindex("."):
                        raw = raw.replace(".", "").replace(",", ".")
                    else:
                        raw = raw.replace(",", "")
                elif "," in raw:
                    raw = raw.replace(",", ".")
                val = float(raw)
                if val != 0:
                    values[year] = val
            except (ValueError, AttributeError):
                pass

        if not values:
            return None

        return FinancialLineItem(ref=ref, label=label, values=values)


def _ref_section_keys() -> set:
    """Tous les premiers caractères de REF OHADA valides."""
    return set(_REF_SECTION_MAP.keys())
