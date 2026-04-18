import logging
import os
from fastapi import FastAPI, File, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from app.config import PROJECT_NAME, VERSION, DEBUG
from app.models.schemas import ExtractionResponse
from app.services.ocr_service import OCRService
from app.services.parsing_service import ParsingService
from app.services.file_service import FileService
from app.services.excel_service import ExcelService
from app.exceptions import OCRException, FileTypeError, FileSizeError, OCRServiceError, ParsingError

# Configuration logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# Création de l'application FastAPI
app = FastAPI(
    title=PROJECT_NAME,
    version=VERSION,
    description="Microservice pour extraire les données financières des bilans scannés"
)

# Configuration CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
async def root():
    """
    Route racine - Informations du service
    
    Returns:
        dict: Informations du service et endpoints disponibles
    """
    return {
        "service": PROJECT_NAME,
        "version": VERSION,
        "status": "OK",
        "endpoints": {
            "extract": "POST /extract",
            "extract_batch": "POST /extract/batch",
            "health": "GET /health",
            "docs": "GET /docs"
        }
    }

@app.get("/health")
async def health():
    """
    Endpoint de santé - Vérifie que le service fonctionne
    
    Returns:
        dict: Statut du service
    """
    return {
        "status": "healthy",
        "service": PROJECT_NAME,
        "version": VERSION
    }

@app.post("/extract", response_model=ExtractionResponse)
async def extract_financial_data(file: UploadFile = File(...)):
    """
    Endpoint principal pour extraire les données financières
    
    Traitement:
    1. Validation du fichier (type, taille)
    2. Sauvegarde temporaire
    3. Extraction OCR
    4. Parsing et structuration
    5. Suppression fichier temporaire
    
    Args:
        file: Fichier PDF ou image (JPG, PNG, TIFF, BMP)
    
    Returns:
        ExtractionResponse: Données structurées (ACTIF et PASSIF)
        
    Raises:
        HTTP 400: Fichier invalide
        HTTP 500: Erreur lors du traitement
    """
    file_path = None
    
    try:
        logger.info(f"Traitement du fichier: {file.filename}")
        
        # Sauvegarder le fichier
        file_path = await FileService.save_file(file)
        logger.info(f"Fichier sauvegardé: {file_path}")
        
        file_ext = os.path.splitext(file.filename or "")[1].lower()

        if file_ext in (".xlsx", ".xls"):
            # ── Extraction directe depuis Excel ──────────────────────────
            logger.info("Extraction depuis fichier Excel...")
            sections = ExcelService.extract_from_excel(file_path)

            return ExtractionResponse(
                success=True,
                filename=file.filename,
                message="Extraction Excel réussie",
                actif=sections.get("actif"),
                passif=sections.get("passif"),
                compte_resultat=sections.get("compte_resultat"),
                flux=sections.get("flux"),
            )
        else:
            # ── Extraction via OCR (PDF / image) ─────────────────────────
            logger.info("Démarrage de l'OCR...")
            raw_text = OCRService.extract_text_from_file(file_path)

            if not raw_text or len(raw_text.strip()) < 10:
                return ExtractionResponse(
                    success=False,
                    filename=file.filename,
                    message="Impossible d'extraire du texte. Vérifiez la qualité du document.",
                    error_details="Aucun texte détecté après OCR"
                )

            logger.info("OCR complété. Parsing des données...")
            sections = ParsingService.parse_financial_text(raw_text)

            return ExtractionResponse(
                success=True,
                filename=file.filename,
                message="Extraction réussie",
                actif=sections.get("actif"),
                passif=sections.get("passif"),
                compte_resultat=sections.get("compte_resultat"),
                flux=sections.get("flux"),
                raw_text=raw_text if DEBUG else None
            )
    
    except FileTypeError as e:
        logger.error(f"Erreur de type de fichier: {str(e)}")
        return ExtractionResponse(
            success=False,
            filename=file.filename if file else "unknown",
            message="Type de fichier non supporté",
            error_details=str(e)
        )
    
    except FileSizeError as e:
        logger.error(f"Erreur de taille de fichier: {str(e)}")
        return ExtractionResponse(
            success=False,
            filename=file.filename if file else "unknown",
            message="Fichier trop volumineux",
            error_details=str(e)
        )
    
    except OCRServiceError as e:
        logger.error(f"Erreur OCR: {str(e)}")
        return ExtractionResponse(
            success=False,
            filename=file.filename if file else "unknown",
            message="Erreur lors de l'extraction OCR",
            error_details=str(e)
        )
    
    except ParsingError as e:
        logger.error(f"Erreur de parsing: {str(e)}")
        return ExtractionResponse(
            success=False,
            filename=file.filename if file else "unknown",
            message="Erreur lors du parsing des données",
            error_details=str(e)
        )
    
    except OCRException as e:
        logger.error(f"Erreur OCR générique: {str(e)}")
        return ExtractionResponse(
            success=False,
            filename=file.filename if file else "unknown",
            message="Erreur lors du traitement",
            error_details=str(e)
        )
    
    except Exception as e:
        logger.error(f"Erreur inattendue: {str(e)}", exc_info=True)
        return ExtractionResponse(
            success=False,
            filename=file.filename if file else "unknown",
            message="Erreur inattendue lors de l'extraction",
            error_details=str(e) if DEBUG else "Une erreur est survenue"
        )
    
    finally:
        # Nettoyer le fichier temporaire
        if file_path and os.path.exists(file_path):
            try:
                FileService.delete_file(file_path)
                logger.info(f"Fichier temporaire supprimé: {file_path}")
            except Exception as e:
                logger.warning(f"Impossible de supprimer le fichier: {str(e)}")

@app.post("/extract/batch")
async def extract_batch(files: list[UploadFile] = File(...)):
    """
    Endpoint pour traiter plusieurs fichiers en batch
    
    Traitement:
    - Traite chaque fichier indépendamment
    - Retourne les résultats pour chaque fichier
    - Ne s'arrête pas si un fichier échoue
    
    Args:
        files: Liste de fichiers à traiter
    
    Returns:
        dict: Résultats du batch avec statistiques
    """
    logger.info(f"Traitement batch de {len(files)} fichiers")
    results = []
    
    for file in files:
        file_path = None
        try:
            file_path = await FileService.save_file(file)
            logger.debug(f"Fichier batch sauvegardé: {file_path}")
            
            raw_text = OCRService.extract_text_from_file(file_path)
            sections = ParsingService.parse_financial_text(raw_text)

            results.append({
                "filename": file.filename,
                "success": True,
                "message": "Extraction réussie",
                "actif": sections.get("actif"),
                "passif": sections.get("passif"),
                "compte_resultat": sections.get("compte_resultat"),
                "flux": sections.get("flux"),
            })
            logger.info(f"Fichier batch traité: {file.filename}")
            
        except (FileTypeError, FileSizeError, OCRServiceError, ParsingError) as e:
            logger.warning(f"Erreur pour {file.filename}: {str(e)}")
            results.append({
                "filename": file.filename,
                "success": False,
                "message": "Erreur lors du traitement",
                "error": str(e)
            })
        
        except Exception as e:
            logger.error(f"Erreur inattendue pour {file.filename}: {str(e)}")
            results.append({
                "filename": file.filename,
                "success": False,
                "message": "Erreur inattendue",
                "error": str(e) if DEBUG else "Erreur interne"
            })
        
        finally:
            if file_path and os.path.exists(file_path):
                try:
                    FileService.delete_file(file_path)
                except Exception as e:
                    logger.warning(f"Impossible de supprimer le fichier batch: {str(e)}")
    
    successful = sum(1 for r in results if r["success"])
    logger.info(f"Batch complété: {successful}/{len(results)} fichiers traités avec succès")
    
    return {
        "batch_success": True,
        "total": len(results),
        "successful": successful,
        "failed": len(results) - successful,
        "results": results
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, debug=DEBUG)
