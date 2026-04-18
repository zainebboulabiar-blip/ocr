from pydantic import BaseModel
from typing import Optional, Dict, Any, List

class FinancialLineItem(BaseModel):
    """Modèle pour un élément du bilan financier"""
    ref: str
    label: str
    note: Optional[str] = None
    values: Dict[str, float]  # {année: valeur}

class FinancialStatement(BaseModel):
    """Modèle pour la réponse du bilan financier complet"""
    statement_type: str  # "ACTIF" ou "PASSIF"
    items: List[FinancialLineItem]
    total: Optional[Dict[str, float]] = None
    notes: Optional[List[str]] = None

class ExtractionResponse(BaseModel):
    """Réponse de l'API d'extraction"""
    success: bool
    filename: str
    message: str
    actif: Optional[FinancialStatement] = None
    passif: Optional[FinancialStatement] = None
    compte_resultat: Optional[FinancialStatement] = None
    flux: Optional[FinancialStatement] = None
    error_details: Optional[str] = None
    raw_text: Optional[str] = None

class ExtractionStatus(BaseModel):
    """Statut de l'extraction"""
    status: str
    progress: int
    message: str
