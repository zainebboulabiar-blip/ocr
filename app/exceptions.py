"""Exceptions personnalisées pour le service OCR"""


class OCRException(Exception):
    """Exception de base pour les erreurs OCR"""
    pass


class FileValidationError(OCRException):
    """Exception levée lors d'une erreur de validation de fichier"""
    pass


class OCRServiceError(OCRException):
    """Exception levée lors d'une erreur du service OCR"""
    pass


class ParsingError(OCRException):
    """Exception levée lors d'une erreur de parsing"""
    pass


class FileSizeError(FileValidationError):
    """Fichier trop volumineux"""
    pass


class FileTypeError(FileValidationError):
    """Type de fichier non supporté"""
    pass


class FileReadError(FileValidationError):
    """Impossible de lire le fichier"""
    pass
