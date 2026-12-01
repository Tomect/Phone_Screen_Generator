import tempfile
import unittest
from pathlib import Path
from PIL import Image
from conversation import dimensions, gallery_settings, mode_of

class GalleryModeTests(unittest.TestCase):
    def test_defaults(self):
        self.assertEqual(mode_of({"mode":"gallery"}),"gallery")
        self.assertEqual(dimensions({"mode":"gallery"}),(1500,958))
        self.assertEqual(dimensions({"mode":"gallery","orientation":"portrait"}),(958,1500))
    def test_settings(self):
        with tempfile.TemporaryDirectory() as tmp:
            Image.new("RGB",(50,50)).save(Path(tmp)/"photo.png")
            folder,duration,fps,seed=gallery_settings({"photos":tmp,"fps":25},preview=15)
            self.assertEqual((duration,fps,seed),(15,25,2026))
    def test_empty_folder(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                gallery_settings({"photos":tmp})
    def test_bad_fps(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                gallery_settings({"photos":tmp,"fps":0})
