import re
import logging
import datetime
from typing import Dict, List, Optional
from app.models.schemas import FinancialLineItem, FinancialStatement
from app.exceptions import ParsingError

logger = logging.getLogger(__name__)

class ParsingService:
    """Service pour parser et structurer les données financières extraites

    Responsabilités:
    - Identifier les sections ACTIF / PASSIF / COMPTE DE RÉSULTAT / FLUX
    - Parser les lignes du bilan (références, labels, valeurs)
    - Structurer les données en modèles Pydantic
    - Gérer les formats français et anglais (OHADA)
    """

    # Patterns pour identifier les sections du bilan
    ACTIF_PATTERNS = [
        r"(?i)(^\s*ACTIF\s*$)",
        r"(?i)(^\s*ASSETS\s*$)",
        r"(?i)(Immobilisations|Actif Circulant|Stocks|Créances)",
    ]

    PASSIF_PATTERNS = [
        r"(?i)(^\s*PASSIF\s*$)",
        r"(?i)(^\s*LIABILITIES\s*$)",
        r"(?i)(Capital|Réserves|Emprunts|Dettes)",
    ]

    COMPTE_RESULTAT_PATTERNS = [
        r"(?i)(^\s*COMPTE\s+DE\s+R[EÉ]SULTAT\s*$)",
        r"(?i)(MARGE\s+COMMERCIALE|CHIFFRE\s+D.AFFAIRES|VALEUR\s+AJOUT[EÉ]E|R[EÉ]SULTAT\s+NET)",
    ]

    FLUX_PATTERNS = [
        r"(?i)(^\s*FLUX\s*$)",
        r"(?i)(Tableau\s+des\s+flux|flux\s+de\s+tr[eé]sorerie)",
        r"(?i)(Encaissements\s+li[eé]s|Augmentations\s+de\s+capital|Dividendes\s+vers[eé]s)",
    ]

    # Patterns pour les références (AD, AI, AQ, TA, XA, FI, etc.)
    REF_PATTERN = r"^([A-Z]{1,2})\s+"

    # Regex pour extraire les nombres financiers avec espaces/insécables comme séparateurs de milliers
    # Ex: "3 086 745 557"  "-192 723 762"  "0"  "1 691 793 398"
    _FINANCIAL_NUM_RE = re.compile(
        r'-?\d{1,3}(?:[ \t\u00a0]\d{3}){1,5}(?:[.,]\d+)?'  # format français: 3 086 745 557
        r'|-?\d+(?:[.,]\d+)?'                                 # nombre simple: 0  100  1,5
    )

    @staticmethod
    def clean_number(text: str) -> Optional[float]:
        """Nettoie et convertit un nombre en float.

        Gère les formats :
        - Français avec espaces : 3 086 745 557  (espace ou insécable comme séparateur)
        - Français avec points  : 1.234.567
        - Français avec virgule : 1.234,56
        - Anglais               : 1,234.56
        - Simples               : 1234.56
        - Négatifs              : -192 723 762
        """
        if not text:
            return None

        # Supprimer espaces ordinaires et insécables (séparateurs de milliers français)
        text = text.strip().replace("\u00a0", "").replace(" ", "").replace("\t", "")

        # Gérer les formats avec virgule et point
        if "," in text and "." in text:
            if text.rindex(",") > text.rindex("."):
                # Format français : 1.234,56
                text = text.replace(".", "").replace(",", ".")
            else:
                # Format anglais : 1,234.56
                text = text.replace(",", "")
        elif "," in text:
            # Virgule seule : séparateur décimal français (ex: 0,0)
            text = text.replace(",", ".")
        elif text.count(".") > 1:
            # Plusieurs points : séparateurs de milliers (ex: 1.234.567)
            text = text.replace(".", "")

        try:
            return float(text)
        except ValueError:
            logger.debug(f"Impossible de convertir '{text}' en nombre")
            return None

    @staticmethod
    def _get_dynamic_years() -> List[str]:
        """Retourne les 4 dernières années dynamiquement (fallback)."""
        current_year = datetime.datetime.now().year
        return [str(current_year - 3), str(current_year - 2),
                str(current_year - 1), str(current_year)]

    @staticmethod
    def _detect_years_from_text(text: str) -> List[str]:
        """Détecte les années réelles présentes dans le document OCR.

        Chaque bilan peut couvrir des années différentes (2018-2021, 2019-2022, etc.).
        La détection gère deux formats OCR :
          - Normal    : "2020 2021 2022 2023"
          - Avec espace (séparateur milliers) : "2 020 2 021 2 022 2 023"

        Stratégie :
        1. Parcourir chaque ligne à la recherche d'au moins 2 années distinctes.
        2. Normaliser "2 020" → "2020" avant de stocker.
        3. Retourner les années triées dès qu'une ligne en contient ≥ 2.

        Returns:
            Liste d'années normalisées triées (ex: ['2020','2021','2022','2023']),
            ou liste vide si aucune trouvée (fallback dynamique utilisé à la place).
        """
        # Reconnaît "2020" ET "2 020" (espace ordinaire ou insécable entre "2" et "0XX")
        year_re = re.compile(r'\b(2[ \t\u00a0]?0\d{2})\b')

        for line in text.split("\n"):
            raw_found = year_re.findall(line)
            # Normaliser : "2 020" → "2020"
            normalized = []
            for raw in raw_found:
                clean = raw.replace(" ", "").replace("\t", "").replace("\u00a0", "")
                try:
                    val = int(clean)
                    if 2000 <= val <= 2035:
                        normalized.append(clean)
                except ValueError:
                    pass

            years = sorted(set(normalized))
            if len(years) >= 2:
                logger.info(f"Années détectées dans le document : {years}")
                return years

        logger.warning("Aucune année détectée dans le document — utilisation du fallback dynamique")
        return []

    # Mapping REF OHADA → section (basé sur le premier caractère du code)
    # Plus fiable que chercher un en-tête dans le texte OCR
    _REF_SECTION_MAP = {
        'A': 'ACTIF',           # AD, AE, AI, AQ, AZ…
        'B': 'ACTIF',           # BB, BG, BT, BZ…
        'C': 'PASSIF',          # CA, CF, CG, CP…
        'D': 'PASSIF',          # DA, DB, DD, DP, DZ…
        'T': 'COMPTE_RESULTAT', # TA, TB, TC, TJ, TK, TN…
        'R': 'COMPTE_RESULTAT', # RA, RC, RG, RK, RM…
        'X': 'COMPTE_RESULTAT', # XA, XB, XC, XD, XE, XF, XG, XH, XI
        'F': 'FLUX',            # FI, FJ, FK, FL, FM, FN, FO, FP, FQ
    }

    # En-têtes de section explicites (fallback si REF absent)
    _SECTION_HEADERS = [
        (r"(?i)^\s*ACTIF\b",             "ACTIF"),
        (r"(?i)^\s*ASSETS\b",            "ACTIF"),
        (r"(?i)^\s*PASSIF\b",            "PASSIF"),
        (r"(?i)^\s*LIABILITIES\b",       "PASSIF"),
        (r"(?i)COMPTE\s+DE\s+R[EÉ]SULTAT", "COMPTE_RESULTAT"),
        (r"(?i)Tableau\s+des\s+flux",    "FLUX"),
        (r"(?i)^\s*FLUX\b",              "FLUX"),
    ]

    @staticmethod
    def _section_from_ref(ref: str) -> Optional[str]:
        """Retourne la section OHADA d'après le premier caractère du REF."""
        if ref:
            return ParsingService._REF_SECTION_MAP.get(ref[0].upper())
        return None

    @staticmethod
    def parse_financial_text(text: str) -> Dict[str, Optional[FinancialStatement]]:
        """Parse le texte OCR en structures financières OHADA.

        Stratégie de détection (du plus fiable au moins fiable) :
        1. Préfixe du code REF OHADA  (A/B→ACTIF, C/D→PASSIF, T/R/X→CR, F→FLUX)
        2. En-tête de section explicite dans le texte

        Args:
            text: Texte OCR brut

        Returns:
            Dict avec les clés: actif, passif, compte_resultat, flux
        """
        lines = text.split("\n")

        # Détecter les vraies années du document (ex: 2020 2021 2022 2023)
        # avant de parser les lignes de données
        detected_years = ParsingService._detect_years_from_text(text)
        years = detected_years if detected_years else ParsingService._get_dynamic_years()
        logger.info(f"Années utilisées pour le parsing : {years}")

        items: Dict[str, List[FinancialLineItem]] = {
            "ACTIF": [],
            "PASSIF": [],
            "COMPTE_RESULTAT": [],
            "FLUX": [],
        }
        header_section: Optional[str] = None  # section forcée par un en-tête

        try:
            for i, line in enumerate(lines):
                line = line.strip()
                if not line:
                    continue

                # 1. Détecter un en-tête de section explicite
                for pattern, sec in ParsingService._SECTION_HEADERS:
                    if re.search(pattern, line):
                        header_section = sec
                        logger.debug(f"Ligne {i}: en-tête section '{sec}' → {line[:60]}")
                        break

                # 2. Tenter de parser la ligne comme un item REF
                ref_match = re.match(ParsingService.REF_PATTERN, line)
                if not ref_match:
                    continue

                ref = ref_match.group(1)
                item = ParsingService.parse_line_item(line, years)
                if not item:
                    continue

                # 3. Choisir la section : REF d'abord, en-tête en fallback
                section = ParsingService._section_from_ref(ref) or header_section
                if section and section in items:
                    items[section].append(item)
                    logger.debug(f"[{section}] {item.ref} — {item.label[:40]}")
                else:
                    logger.debug(f"Section inconnue pour REF={ref}, ligne ignorée")

            logger.info(
                f"Parsing complété: ACTIF={len(items['ACTIF'])}, "
                f"PASSIF={len(items['PASSIF'])}, "
                f"CR={len(items['COMPTE_RESULTAT'])}, "
                f"FLUX={len(items['FLUX'])}"
            )

            def _make_statement(section_key: str, label: str) -> Optional[FinancialStatement]:
                section_items = items[section_key]
                if not section_items:
                    return None
                return FinancialStatement(
                    statement_type=label,
                    items=section_items,
                    total=ParsingService.calculate_total(section_items),
                )

            return {
                "actif":           _make_statement("ACTIF",           "ACTIF"),
                "passif":          _make_statement("PASSIF",          "PASSIF"),
                "compte_resultat": _make_statement("COMPTE_RESULTAT", "COMPTE DE RÉSULTAT"),
                "flux":            _make_statement("FLUX",            "FLUX"),
            }

        except Exception as e:
            logger.error(f"Erreur lors du parsing: {str(e)}")
            raise ParsingError(f"Erreur lors du parsing du texte: {str(e)}")

    @staticmethod
    def parse_line_item(
        line: str,
        years: Optional[List[str]] = None,
    ) -> Optional[FinancialLineItem]:
        """Parse une ligne du bilan en FinancialLineItem.

        Utilise une regex pour extraire les nombres financiers avec espaces comme
        séparateurs de milliers (format français : "3 086 745 557").

        Args:
            line:  Ligne du bilan
            years: Liste des années du document (ex: ['2020','2021','2022','2023']).
                   Si None, utilise les 4 dernières années dynamiquement.

        Returns:
            FinancialLineItem ou None si la ligne n'est pas exploitable.
        """
        parts = line.split()
        if len(parts) < 2:
            logger.debug(f"Ligne ignorée (trop courte): {line[:50]}")
            return None

        ref = parts[0]
        effective_years = years if years else ParsingService._get_dynamic_years()
        year_set = set(effective_years)

        # ── 1. Extraire tous les nombres financiers via regex ──────────────
        # La regex reconnaît "3 086 745 557" comme UN seul nombre
        rest = line[len(ref):].strip()

        def _is_year(raw: str) -> bool:
            """Vérifie si ce token est une année du document (normalise '2 020' → '2020')."""
            normalized = raw.replace(" ", "").replace("\t", "").replace("\u00a0", "")
            return normalized in year_set

        raw_matches = [
            m.group() for m in ParsingService._FINANCIAL_NUM_RE.finditer(rest)
            if not _is_year(m.group())  # exclure les années (en-têtes de colonnes)
        ]

        if not raw_matches:
            logger.debug(f"Ligne sans valeurs numériques: {line[:50]}")
            return None

        # Garder uniquement les N derniers nombres (1 par année, du plus ancien au plus récent)
        n = len(effective_years)
        value_raws = raw_matches[-n:] if len(raw_matches) > n else raw_matches

        # ── 2. Mapper les valeurs aux années (alignement à droite) ─────────
        # Si 3 valeurs pour 4 années → la 1ère année reste vide
        values_dict: Dict[str, float] = {}
        offset = n - len(value_raws)
        for i, raw in enumerate(value_raws):
            val = ParsingService.clean_number(raw)
            yi = offset + i
            if val is not None and 0 <= yi < n:
                values_dict[effective_years[yi]] = val

        if not values_dict:
            logger.debug(f"Ligne sans valeurs convertibles: {line[:50]}")
            return None

        # ── 3. Extraire le libellé (tokens contenant des lettres) ──────────
        # Ex: ["IMMOBILISATIONS", "CORPORELLES", "(Net)"] → ignorés: "3", "086"...
        label_tokens = [
            tok for tok in parts[1:]
            if re.search(r'[A-Za-zÀ-ÿ]', tok)
        ]
        label = " ".join(label_tokens).strip() or ref

        logger.debug(f"Parsé: {ref} | {label[:40]} | {values_dict}")
        return FinancialLineItem(ref=ref, label=label, values=values_dict)

    @staticmethod
    def calculate_total(items: List[FinancialLineItem]) -> Optional[Dict[str, float]]:
        """Calcule le total des valeurs par année

        Args:
            items: Liste d'éléments financiers

        Returns:
            Dict: Total par année {année: montant}
        """
        totals: Dict[str, float] = {}
        for item in items:
            for year, value in item.values.items():
                if value and value > 0:
                    totals[year] = totals.get(year, 0) + value

        logger.debug(f"Totaux calculés: {totals}")
        return totals if totals else None