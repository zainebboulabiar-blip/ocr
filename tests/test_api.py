# Tests pour le service d'extraction
import unittest
import tempfile
import os
from pathlib import Path
from fastapi.testclient import TestClient
from app.main import app
from app.services.file_service import FileService
from app.services.parsing_service import ParsingService
from app.exceptions import FileTypeError, FileSizeError
from PIL import Image
import io


class TestExtractionAPI(unittest.TestCase):
    """Tests pour les endpoints de l'API d'extraction"""
    
    def setUp(self):
        """Initialisation avant chaque test"""
        self.client = TestClient(app)
    
    def test_health_endpoint(self):
        """Test que l'endpoint /health fonctionne"""
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["status"], "healthy")
        self.assertIn("service", data)
        self.assertIn("version", data)
    
    def test_root_endpoint(self):
        """Test que l'endpoint / retourne les infos du service"""
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn("service", data)
        self.assertIn("version", data)
        self.assertEqual(data["status"], "OK")
        self.assertIn("endpoints", data)
    
    def test_extract_invalid_file_type(self):
        """Test que les types de fichier non autorisés sont rejetés"""
        # Créer un fichier texte
        invalid_file = ("test.txt", io.BytesIO(b"texte invalide"), "text/plain")
        response = self.client.post("/extract", files={"file": invalid_file})
        
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertFalse(data["success"])
        self.assertEqual(data["message"], "Type de fichier non supporté")
        self.assertIn("error_details", data)
        self.assertIsNotNone(data["error_details"])


class TestFileService(unittest.TestCase):
    """Tests pour FileService"""
    
    def setUp(self):
        """Initialisation avant chaque test"""
        self.temp_dir = tempfile.mkdtemp()
    
    def tearDown(self):
        """Nettoyage après chaque test"""
        import shutil
        if os.path.exists(self.temp_dir):
            shutil.rmtree(self.temp_dir)
    
    def test_validate_file_valid_extension(self):
        """Test la validation d'un fichier avec extension valide"""
        # Créer un fichier temporaire
        temp_file = tempfile.NamedTemporaryFile(suffix=".pdf", delete=False)
        temp_file.write(b"PDF test")
        temp_file.close()
        
        try:
            # Créer un mock UploadFile
            from fastapi import UploadFile
            
            class MockUploadFile:
                def __init__(self, filename, content_type):
                    self.filename = filename
                    self.content_type = content_type
            
            mock_file = MockUploadFile("test.pdf", "application/pdf")
            # Ne doit pas lever d'exception
            FileService.validate_file(mock_file)
        finally:
            os.unlink(temp_file.name)
    
    def test_validate_file_invalid_extension(self):
        """Test la validation d'un fichier avec extension invalide"""
        from fastapi import UploadFile
        
        class MockUploadFile:
            def __init__(self, filename, content_type):
                self.filename = filename
                self.content_type = content_type
        
        mock_file = MockUploadFile("test.txt", "text/plain")
        
        with self.assertRaises(FileTypeError):
            FileService.validate_file(mock_file)


class TestParsingService(unittest.TestCase):
    """Tests pour ParsingService"""
    
    def test_clean_number_french_format(self):
        """Test la conversion des nombres au format français"""
        # Format français: 1.234,56
        result = ParsingService.clean_number("1.234,56")
        self.assertAlmostEqual(result, 1234.56)
    
    def test_clean_number_english_format(self):
        """Test la conversion des nombres au format anglais"""
        # Format anglais: 1,234.56
        result = ParsingService.clean_number("1,234.56")
        self.assertAlmostEqual(result, 1234.56)
    
    def test_clean_number_simple_format(self):
        """Test la conversion des nombres simples"""
        result = ParsingService.clean_number("1234.56")
        self.assertAlmostEqual(result, 1234.56)
    
    def test_clean_number_with_spaces(self):
        """Test la conversion des nombres avec espaces"""
        result = ParsingService.clean_number("1 234 567")
        self.assertEqual(result, 1234567.0)
    
    def test_clean_number_invalid(self):
        """Test la conversion d'un texte invalide"""
        result = ParsingService.clean_number("non-numeric")
        self.assertIsNone(result)
    
    def test_clean_number_none(self):
        """Test la conversion de None"""
        result = ParsingService.clean_number(None)
        self.assertIsNone(result)
    
    def test_parse_line_item_valid(self):
        """Test le parsing d'une ligne valide"""
        import datetime
        current_year = datetime.datetime.now().year
        years = [str(current_year - 3), str(current_year - 2),
                 str(current_year - 1), str(current_year)]

        line = "AD IMMOBILISATIONS 1000 2000 3000"
        item = ParsingService.parse_line_item(line)

        self.assertIsNotNone(item)
        self.assertEqual(item.ref, "AD")
        # 3 nombres → mappés aux 3 premières années de la fenêtre dynamique
        self.assertEqual(len(item.values), 3)
        self.assertIn(years[0], item.values)
        self.assertEqual(item.values[years[0]], 1000.0)
        self.assertEqual(item.values[years[1]], 2000.0)
        self.assertEqual(item.values[years[2]], 3000.0)
    
    def test_parse_line_item_no_numbers(self):
        """Test le parsing d'une ligne sans nombres"""
        line = "AD IMMOBILISATIONS"
        item = ParsingService.parse_line_item(line)
        
        self.assertIsNone(item)
    
    def test_parse_financial_text_empty(self):
        """Test le parsing de texte vide"""
        result = ParsingService.parse_financial_text("")

        self.assertIsNone(result["actif"])
        self.assertIsNone(result["passif"])
        self.assertIsNone(result["compte_resultat"])
        self.assertIsNone(result["flux"])
    
    def test_calculate_total_empty(self):
        """Test le calcul de total sur une liste vide"""
        result = ParsingService.calculate_total([])
        self.assertIsNone(result)


class TestIntegration(unittest.TestCase):
    """Tests d'intégration"""
    
    def setUp(self):
        """Initialisation avant chaque test"""
        self.client = TestClient(app)
    
    def test_batch_endpoint_exists(self):
        """Vérifie que l'endpoint /extract/batch existe"""
        # Créer un fichier test
        test_image = Image.new('RGB', (100, 100), color='red')
        image_bytes = io.BytesIO()
        test_image.save(image_bytes, format='PNG')
        image_bytes.seek(0)
        
        test_file = ("test.png", image_bytes, "image/png")
        
        response = self.client.post(
            "/extract/batch",
            files={"files": test_file}
        )
        
        # Devrait réussir ou retourner une erreur spécifique (pas 404)
        self.assertNotEqual(response.status_code, 404)


if __name__ == "__main__":
    unittest.main()
