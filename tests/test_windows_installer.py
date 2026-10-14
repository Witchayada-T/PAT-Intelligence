import io
import json
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

import install_windows


class WindowsInstallerTests(unittest.TestCase):
    def package(self, folder: Path, entries):
        archive = folder / "app.zip"
        with zipfile.ZipFile(archive, "w") as output:
            for name, value in entries.items():
                output.writestr(name, value)
        manifest = folder / "windows.sha256"
        import hashlib

        manifest.write_text(hashlib.sha256(archive.read_bytes()).hexdigest(), encoding="utf-8")
        return archive, manifest

    def test_install_preserves_data_and_merges_source_settings(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = root / "source"
            source.mkdir()
            target = root / "PAT"
            (target / "data").mkdir(parents=True)
            (target / "data" / "news.sqlite3").write_bytes(b"accounts-and-news")
            (target / "Open-PAT.vbs").write_text("old launcher", encoding="utf-8")
            (target / "config").mkdir()
            (target / "config" / "sources.json").write_text(
                json.dumps([{"name": "Thai PBS", "enabled": False, "feed_url": "https://custom.example/feed"}]),
                encoding="utf-8",
            )
            archive, manifest = self.package(
                source,
                {
                    "pat-intelligence.exe": b"go-backend",
                    "background/config/sources.json": json.dumps(
                        [{"name": "Thai PBS", "enabled": True, "feed_url": "https://new.example/feed"}]
                    ),
                },
            )
            with patch.object(install_windows, "SOURCE_ROOT", source), patch.object(
                install_windows, "ARCHIVE", archive
            ), patch.object(install_windows, "MANIFEST", manifest):
                install_windows.install(target)
            self.assertEqual((target / "pat-intelligence.exe").read_bytes(), b"go-backend")
            self.assertEqual((target / "data" / "news.sqlite3").read_bytes(), b"accounts-and-news")
            self.assertFalse((target / "Open-PAT.vbs").exists())
            self.assertEqual(
                next((target / ".pat-backups").glob("*/legacy-launchers/Open-PAT.vbs")).read_text(
                    encoding="utf-8"
                ),
                "old launcher",
            )
            settings = json.loads((target / "background" / "config" / "sources.json").read_text(encoding="utf-8"))
            self.assertFalse(settings[0]["enabled"])
            self.assertEqual(settings[0]["feed_url"], "https://custom.example/feed")

    def test_checksum_failure_changes_nothing(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = root / "source"
            source.mkdir()
            archive, manifest = self.package(source, {"pat-intelligence.exe": b"new", "background/config/sources.json": "[]"})
            manifest.write_text("0" * 64, encoding="utf-8")
            target = root / "PAT"
            target.mkdir()
            (target / "pat-intelligence.exe").write_bytes(b"old")
            with patch.object(install_windows, "SOURCE_ROOT", source), patch.object(
                install_windows, "ARCHIVE", archive
            ), patch.object(install_windows, "MANIFEST", manifest):
                with self.assertRaises(ValueError):
                    install_windows.install(target)
            self.assertEqual((target / "pat-intelligence.exe").read_bytes(), b"old")

    def test_rejects_protected_data_in_package(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = root / "source"
            source.mkdir()
            archive, manifest = self.package(
                source, {"pat-intelligence.exe": b"backend", "background/config/sources.json": "[]", "background/data/news.sqlite3": b"overwrite"}
            )
            with patch.object(install_windows, "SOURCE_ROOT", source), patch.object(
                install_windows, "ARCHIVE", archive
            ), patch.object(install_windows, "MANIFEST", manifest):
                with self.assertRaises(ValueError):
                    install_windows.install(root / "PAT")


if __name__ == "__main__":
    unittest.main()
