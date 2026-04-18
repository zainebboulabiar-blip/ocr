# Financial Extraction API Postman Collection

Vous pouvez importer cette collection dans Postman pour tester l'API rapidement.

## Endpoints

### 1. Health Check
```
GET http://localhost:8000/health
```

### 2. Extract Financial Data
```
POST http://localhost:8000/extract
Content-Type: multipart/form-data

Body Form Data:
- Key: file
- Value: <select your PDF or image file>
```

### 3. Root (Service Info)
```
GET http://localhost:8000/
```

## cURL Examples

```bash
# Health check
curl http://localhost:8000/health

# Extract from file
curl -X POST -F "file=@bilan.pdf" http://localhost:8000/extract

# Extract batch
curl -X POST \
  -F "files=@bilan1.pdf" \
  -F "files=@bilan2.pdf" \
  http://localhost:8000/extract/batch
```

## Python Requests Examples

```python
import requests

# Single file
with open("bilan.pdf", "rb") as f:
    response = requests.post(
        "http://localhost:8000/extract",
        files={"file": f}
    )
    print(response.json())

# Batch
files = [
    ("files", ("bilan1.pdf", open("bilan1.pdf", "rb"))),
    ("files", ("bilan2.pdf", open("bilan2.pdf", "rb")))
]
response = requests.post("http://localhost:8000/extract/batch", files=files)
print(response.json())
```
