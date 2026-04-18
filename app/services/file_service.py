import shutil
import os
import mimetypes
from pathlib import Path
from fastapi import UploadFile
from app.config import UPLOAD_DIR, ALLOWED_EXTENSIONS, MAX_FILE_SIZE
from app.exceptions import FileTypeError, FileSizeError, FileReadError
import uuid

class FileService:
    """Service pour gérer les fichiers uploadés
    
    Responsabilités:
    - Validation du type et de la taille des fichiers
    - Gestion sécurisée des uploads
    - Nettoyage des fichiers temporaires
    """
    
    ALLOWED_MIME_TYPES = {
        "application/pdf",
        "image/jpeg",
        "image/png",
        "image/tiff",
        "image/bmp",
        "image/x-bmp",
        "image/x-tiff",
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",  # .xlsx
        "application/vnd.ms-excel",                                            # .xls
        "application/octet-stream",  # certains navigateurs envoient ce type pour Excel
    }
    
    @staticmethod
    def validate_file(file: UploadFile) -> None:
        """Valide le fichier uploadé (type + nom + taille)
        
        Args:
            file: Fichier uploadé
            
        Raises:
            FileTypeError: Si le type/extension est non autorisé
            FileReadError: Si le fichier ne peut pas être lu
        """
        if not file or not file.filename:
            raise FileReadError("Aucun fichier fourni")
        
        # Vérifier l'extension
        file_ext = Path(file.filename).suffix.lower()
        if file_ext not in ALLOWED_EXTENSIONS:
            raise FileTypeError(
                f"Format de fichier non autorisé: {file_ext}. "
                f"Formats acceptés: {', '.join(ALLOWED_EXTENSIONS)}"
            )
        
        # Vérifier le MIME type
        if file.content_type is None:
            import logging
            logging.getLogger(__name__).warning(
                f"content_type absent pour '{file.filename}', validation basée sur l'extension uniquement"
            )
        elif file.content_type not in FileService.ALLOWED_MIME_TYPES:
            raise FileTypeError(
                f"Type MIME non autorisé: {file.content_type}. "
                f"Types acceptés: {', '.join(FileService.ALLOWED_MIME_TYPES)}"
            )
    
    @staticmethod
    async def save_file(file: UploadFile) -> str:
        """Sauvegarde le fichier uploadé de manière sécurisée
        
        Args:
            file: Fichier uploadé
            
        Returns:
            Path: Chemin du fichier sauvegardé
            
        Raises:
            FileTypeError: Si le type n'est pas autorisé
            FileSizeError: Si le fichier dépasse la limite
            FileReadError: Si la lecture/sauvegarde échoue
        """
        # Valider d'abord
        FileService.validate_file(file)
        
        try:
            # Lire le contenu
            contents = await file.read()
            content_size = len(contents)
            
            # Vérifier la taille
            if content_size > MAX_FILE_SIZE:
                raise FileSizeError(
                    f"Fichier trop volumineux ({content_size / (1024*1024):.1f} MB). "
                    f"Taille maximale: {MAX_FILE_SIZE / (1024*1024):.1f} MB"
                )
            
            # Créer un nom de fichier unique (sécurité)
            file_ext = Path(file.filename).suffix.lower()
            unique_filename = f"{uuid.uuid4()}{file_ext}"
            file_path = os.path.join(UPLOAD_DIR, unique_filename)
            
            # Sauvegarder le fichier
            with open(file_path, "wb") as f:
                f.write(contents)
            
            return file_path
            
        except FileSizeError:
            raise
        except FileTypeError:
            raise
        except Exception as e:
            raise FileReadError(f"Impossible de sauvegarder le fichier: {str(e)}")
    
    @staticmethod
    def delete_file(file_path: str) -> bool:
        """Supprime un fichier en toute sécurité
        
        Args:
            file_path: Chemin du fichier à supprimer
            
        Returns:
            bool: True si succès, False sinon
        """
        try:
            if os.path.exists(file_path):
                os.remove(file_path)
                return True
            return False
        except Exception as e:
            raise FileReadError(f"Impossible de supprimer le fichier: {str(e)}")
    
    @staticmethod
    def cleanup_uploads(max_age_hours: int = 24) -> int:
        """Nettoie les fichiers anciens du répertoire uploads
        
        Args:
            max_age_hours: Âge maximum des fichiers en heures (défaut: 24h)
            
        Returns:
            int: Nombre de fichiers supprimés
        """
        import time
        deleted_count = 0
        current_time = time.time()
        
        try:
            for file in os.listdir(UPLOAD_DIR):
                file_path = os.path.join(UPLOAD_DIR, file)
                if os.path.isfile(file_path):
                    file_age = (current_time - os.path.getmtime(file_path)) / 3600
                    if file_age > max_age_hours:
                        try:
                            os.remove(file_path)
                            deleted_count += 1
                        except Exception as e:
                            import logging
                            logging.getLogger(__name__).warning(
                                f"Impossible de supprimer {file_path}: {str(e)}"
                            )
        except Exception:
            pass
        
        return deleted_count
