import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import home


class HomeTests(unittest.TestCase):
    def test_create_messages(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp)/"config.json"
            with patch.object(home,"save_dialog",return_value=output), patch.object(home,"edit") as edit:
                home.create("Text conversation")
            data = json.loads(output.read_text())
            self.assertEqual(data["mode"],"messages")
            self.assertEqual(data["clock"],"")
            edit.assert_called_once_with(output)

    def test_gallery_relative_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            folder=root/"photos"
            folder.mkdir()
            output=root/"config.json"
            with patch.object(home,"save_dialog",return_value=output), patch.object(home,"file_dialog",return_value=folder), patch.object(home,"edit"):
                home.create("Photo gallery")
            self.assertEqual(json.loads(output.read_text())["photos"],"photos")

    def test_no_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            output=Path(tmp)/"config.json"
            output.write_text("original")
            with patch.object(home,"save_dialog",return_value=output):
                with self.assertRaises(ValueError):
                    home.create("Document / homework")
            self.assertEqual(output.read_text(),"original")

    def test_cancel(self):
        with patch.object(home,"choose",return_value=None):
            home.main()
