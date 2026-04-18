# Guide du Développeur - Service OCR Financier

## Architecture

```
app/
├── main.py                 # Application FastAPI et endpoints
├── config.py               # Configuration (chemins, variables)
├── exceptions.py           # Exceptions personnalisées (NOUVEAU)
├── models/
│   └── schemas.py          # Modèles Pydantic
└── services/
    ├── file_service.py     # Gestion des fichiers (AMÉLIORÉ)
    ├── ocr_service.py      # Extraction OCR (AMÉLIORÉ)
    └── parsing_service.py  # Parsing des données (AMÉLIORÉ)
```

## Exceptions Personnalisées

Tous les services utilisent des exceptions hérités de `OCRException` pour une meilleure gestion des erreurs :

```python
from app.exceptions import (
    FileTypeError,      # Type de fichier non autorité
    FileSizeError,      # Fichier trop volumineux
    OCRServiceError,    # Erreur extraction OCR
    ParsingError        # Erreur parsing données
)
```

## Services Améliorés

### FileService - Validation Sécurisée

Validation complète des fichiers uploadés :

```python
# Valide extension ET MIME type
FileService.validate_file(file)  # Lève FileTypeError si invalide

# Sauvegarde sécurisée avec nom UUID
file_path = await FileService.save_file(file)  # Lève FileSizeError si > 50MB

# Suppression sûre
FileService.delete_file(file_path)

# Nettoyage automatique des fichiers anciens
deleted = FileService.cleanup_uploads(max_age_hours=24)
```

Types MIME acceptés :
- `application/pdf`
- `image/jpeg`, `image/png`, `image/tiff`, `image/bmp`

### OCRService - Extraction Améliorée

```python
# Extraction avec prétraitement d'image
text = OCRService.extract_text_from_file("document.pdf")

# Stratégies automatiques :
# - PDFs: pdfplumber (texte natif) → pdf2image + OCR
# - Images: OpenCV (contraste) → Tesseract OCR

# Logs détaillés pour le débogage
logger.debug("Extraction PDF: 5 pages converties")
```

### ParsingService - Parsing Robuste

```python
# Parse le texte en structure financière
actif, passif = ParsingService.parse_financial_text(raw_text)

# Gère les formats de nombres
- Français: "1.234,56"
- Anglais: "1,234.56"
- Simples: "1234.56"

# Identifie les sections automatiquement
# - ACTIF / ASSETS
# - PASSIF / LIABILITIES
```

## Tests Améliorés

Tests couvrant :
- ✅ Endpoints API
- ✅ Validation fichiers
- ✅ Parsing nombres
- ✅ Cas limites

```bash
python -m pytest tests/test_api.py -v
```

## Logging Structuré

Tous les services utilisent des logs détaillés :

```
2026-04-13 10:30:45 - app.services.ocr_service - INFO - Extraction texte: document.pdf (.pdf)
2026-04-13 10:30:45 - app.services.ocr_service - DEBUG - PDF ouvert: 5 pages
2026-04-13 10:30:47 - app.services.parsing_service - INFO - Parsing complété: 12 actif(s), 8 passif(s)
```

## Gestion d'Erreurs

Chaque endpoint capture les erreurs spécifiques :

```python
try:
    # Processus
except FileTypeError as e:
    # Type de fichier invalide
except FileSizeError as e:
    # Fichier trop volumineux
except OCRServiceError as e:
    # Erreur OCR spécifique
except ParsingError as e:
    # Erreur parsing spécifique
except Exception as e:
    # Erreur inattendue
```

## Améliorations Apportées

### 1. **Exceptions Personnalisées** ✨
- Meilleure distinction des erreurs
- Logging approprié par type
- Gestion fine des cas d'erreur

### 2. **Validation Fichiers Renforcée** ✨
- Vérification MIME type (en plus d'extension)
- Noms fichiers uniques (UUID)
- Vérification taille AVANT sauvegarde

### 3. **Documentation Complète** ✨
- Docstrings détaillés dans tous les services
- Exemples d'utilisation dans les commentaires
- Architecture documentée

### 4. **Logging Amélioré** ✨
- Logs DEBUG pour tracer le flux
- Logs INFO pour les étapes importantes
- Logs ERROR/WARNING pour les problèmes

### 5. **Tests Étendus** ✨
- Tests unitaires par service
- Tests des cas d'erreurs
- Tests d'intégration

### 6. **Code Plus Robuste** ✨
- Gestion des variables non initialisées
- Try/except/finally propres
- Cleanup des ressources garantie

## Utilisation en Production

### Avec Docker

```bash
docker-compose up -d
# Service accessible sur http://localhost:8000
```

### Mode Debug vs Production

```python
# Dans config.py
DEBUG = True   # Retourne raw_text, plus de logs
DEBUG = False  # Caché raw_text, logs limités
```

### Nettoyage Automatique

```python
# Ajouter une tâche cron pour nettoyer les uploads anciens
# Utile si beaucoup de fichiers temporaires

from app.services.file_service import FileService
FileService.cleanup_uploads(max_age_hours=24)
```

## Monitoring

### Endpoints de Santé

```bash
# Santé du service
curl http://localhost:8000/health

# Infos du service
curl http://localhost:8000/

# Docs interactives
# http://localhost:8000/docs
```

### Métriques Disponibles

- Nombre de fichiers traités
- Taux de succès/erreurs
- Temps d'extraction
- Taille moyenne des fichiers

### Logs à Monitorer

```bash
# Erreurs OCR
grep "OCRServiceError" app.log

# Fichiers rejetés
grep "FileTypeError\|FileSizeError" app.log

# Erreurs parsing
grep "ParsingError" app.log
```

## Prochaines Améliorations Possibles

- [ ] Cache des résultats (Redis)
- [ ] Webhook pour résultats async
- [ ] Limite de rate-limit par IP
- [ ] Export PDF/Excel des résultats
- [ ] Web UI pour visualiser les bilans
- [ ] Support de plus de langues
- [ ] Détection automatique de la langue
- [ ] Validation des totaux ACTIF=PASSIF
