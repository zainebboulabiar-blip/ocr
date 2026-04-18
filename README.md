# Financial Data Extraction Microservice

Microservice Python FastAPI pour extraire automatiquement les données financières (bilans, actif, passif) à partir de documents scannés (PDF ou images).

## Features

✅ **OCR avancé** - Extraction de texte depuis PDF et images  
✅ **Parsing intelligent** - Structuration des données financières  
✅ **API REST** - Endpoints FastAPI simples et documentés  
✅ **Support batch** - Traitement de plusieurs fichiers  
✅ **Support multilingue** - Français et Anglais  
✅ **Docker** - Container prêt pour production  

## Installation

### Prérequis
- Python 3.11+
- Tesseract OCR installé

#### Installation de Tesseract

**Windows:**
```bash
# Télécharger l'installateur depuis:
# https://github.com/UB-Mannheim/tesseract/wiki
# Installer puis mettre à jour le chemin dans .env
```

**Linux:**
```bash
sudo apt-get install tesseract-ocr
```

**macOS:**
```bash
brew install tesseract
```

### Setup du projet

1. **Cloner/Extraire le projet**
```bash
cd ocr
```

2. **Créer un environnement virtuel**
```bash
python -m venv venv
source venv/bin/activate  # Sur Windows: venv\Scripts\activate
```

3. **Installer les dépendances**
```bash
pip install -r requirements.txt
```

4. **Configurer les variables (optionnel)**
```bash
# Éditer le fichier .env selon vos besoins
# Par défaut, tout est configuré pour Windows
```

## Utilisation

### Mode développement

```bash
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Accédez à:
- API: http://localhost:8000
- Documentation: http://localhost:8000/docs
- Alternative docs: http://localhost:8000/redoc

### Mode Production avec Docker

```bash
docker-compose up -d
```

## Endpoints API

### 1. Health Check
```bash
GET /health
```
Vérifie que le service est actif.

### 2. Extraction simple
```bash
POST /extract
Content-Type: multipart/form-data

file: <fichier PDF ou image>
```

**Response:**
```json
{
  "success": true,
  "filename": "bilan.pdf",
  "message": "Extraction réussie",
  "actif": {
    "statement_type": "ACTIF",
    "items": [
      {
        "ref": "AD",
        "label": "IMMOBILISATIONS INCORPORELLES",
        "values": {
          "2020": 0,
          "2021": 3086546267,
          "2022": 3011395761,
          "2023": 3613659970
        }
      }
    ]
  },
  "passif": { ... }
}
```

### 3. Traitement batch
```bash
POST /extract/batch
Content-Type: multipart/form-data

files: <multiple fichiers>
```

## Structure du projet

```
ocr/
├── app/
│   ├── main.py                 # Application FastAPI
│   ├── config.py               # Configuration
│   ├── models/
│   │   └── schemas.py          # Modèles Pydantic
│   └── services/
│       ├── ocr_service.py      # Extraction OCR
│       ├── parsing_service.py  # Parsing des données
│       └── file_service.py     # Gestion des fichiers
├── uploads/                    # Fichiers temporaires
├── tests/                      # Tests unitaires
├── requirements.txt            # Dépendances Python
├── Dockerfile                  # Image Docker
├── docker-compose.yml          # Orchestration
├── .env                        # Variables d'environnement
└── README.md                   # Ce fichier
```

## Configuration

Éditer `.env` pour personnaliser:

```env
DEBUG=True                          # Mode debug
OCR_LANGUAGE=fra+eng               # Langues (fra, eng, etc.)
TESSERACT_PATH=<chemin>            # Chemin vers tesseract.exe
```

## Formats acceptés

- **PDF**: `.pdf`
- **Images**: `.jpg`, `.jpeg`, `.png`, `.tiff`, `.bmp`
- **Taille maximale**: 50 MB

## Exemple d'utilisation avec Python

```python
import requests

# Upload un fichier
with open("bilan.pdf", "rb") as f:
    files = {"file": f}
    response = requests.post("http://localhost:8000/extract", files=files)
    
data = response.json()

if data["success"]:
    print(f"Actif total:", data["actif"]["total"])
    print(f"Passif total:", data["passif"]["total"])
    
    for item in data["actif"]["items"]:
        print(f"{item['ref']} - {item['label']}: {item['values']}")
```

## Exemple avec cURL

```bash
curl -X POST "http://localhost:8000/extract" \
  -F "file=@bilan.pdf"
```

## Développement

### Tests

```bash
pytest tests/
```

### Linting

```bash
flake8 app/
```

### Formatting

```bash
black app/
```

## Performance

- **OCR**: ~5-10 secondes par page PDF
- **Parsing**: ~100ms
- **Temps total**: ~5-15 secondes par document

## Intégration dans une application web

### Exemple avec Django/DRF

```python
from django.views.decorators.http import require_http_methods
import requests

@require_http_methods(["POST"])
def extract_financial_data(request):
    file = request.FILES['document']
    
    # Envoyer au microservice
    response = requests.post(
        "http://microservice:8000/extract",
        files={"file": file}
    )
    
    data = response.json()
    
    if data['success']:
        # Sauvegarder en base de données
        FinancialData.objects.create(
            file_name=data['filename'],
            actif=data['actif'],
            passif=data['passif']
        )
    
    return JsonResponse(data)
```

### Exemple avec React

```javascript
const extractBilan = async (file) => {
  const formData = new FormData();
  formData.append('file', file);
  
  const response = await fetch(
    'http://localhost:8000/extract',
    { method: 'POST', body: formData }
  );
  
  const data = await response.json();
  
  if (data.success) {
    console.log('Actif:', data.actif);
    console.log('Passif:', data.passif);
  }
  
  return data;
};
```

## Troubleshooting

### Erreur: "Tesseract not found"
- Vérifier l'installation de Tesseract OCR
- Mettre à jour le chemin dans `.env`

### Erreur: "No text detected"
- La qualité du scan est faible
- Essayer d'augmenter la résolution (DPI)
- Vérifier que c'est un document financier

### Erreur: "File too large"
- Fichier > 50MB
- Compresser l'image ou le PDF

## Support des langues OCR

Vous pouvez ajouter d'autres langues via la variable `OCR_LANGUAGE`:

```env
OCR_LANGUAGE=fra+eng+deu+ita  # Français, Anglais, Allemand, Italien
```

[Liste complète des langues Tesseract](https://github.com/UB-Mannheim/tesseract/wiki)

## License

MIT

## Support

Pour les issues ou suggestions: créer une issue sur le repo.

---

**Version**: 1.0.0  
**Dernière mise à jour**: Avril 2026
