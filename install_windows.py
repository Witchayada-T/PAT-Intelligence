"""Install the bundled Windows release from a Git checkout without another download."""
import hashlib
import json
import shutil
import sys
import tempfile
import zipfile
from datetime import datetime
from pathlib import Path

from update_pat import source_merge

SOURCE_ROOT = Path(__file__).resolve().parent
ARCHIVE = SOURCE_ROOT / "downloads" / "PAT-Intelligence-Windows.zip"
MANIFEST = SOURCE_ROOT / "release" / "windows.sha256"
DEFAULT_TARGET = Path("C:/PAT")
LEGACY_LAUNCHERS = (
    "setup_admin.py",
    "Start-PAT.bat",
    "Start-PAT-Quiet.bat",
    "Open-PAT.vbs",
    "Stop-PAT.vbs",
    "launch_pat.py",
)


def validate_archive(archive: Path, manifest: Path) -> None:
    expected = manifest.read_text(encoding="utf-8").split()[0]
    actual = hashlib.sha256(archive.read_bytes()).hexdigest()
    if len(expected) != 64 or actual != expected:
        raise ValueError("Windows package checksum failed; no application files were installed")


def safe_members(package: zipfile.ZipFile):
    for entry in package.infolist():
        parts = Path(entry.filename).parts
        if (
            not parts
            or Path(entry.filename).is_absolute()
            or ".." in parts
            or ":" in entry.filename
            or "\\" in entry.filename
        ):
            raise ValueError("Unsafe path in Windows package")
        lowered = tuple(part.lower() for part in parts)
        if parts[0].lower() in ("data", ".env", ".git") or lowered[:2] == ("background", "data"):
            raise ValueError("Windows package attempted to replace protected local data")
        yield entry


def install(target: Path) -> Path:
    target = target.resolve()
    if target == SOURCE_ROOT.resolve():
        raise ValueError("Choose a separate app folder; the Git source folder cannot be the install folder")
    if not ARCHIVE.is_file() or not MANIFEST.is_file():
        raise FileNotFoundError("Bundled Windows ZIP or checksum is missing; run git pull in the source folder")
    validate_archive(ARCHIVE, MANIFEST)

    with tempfile.TemporaryDirectory(prefix="pat-install-") as temporary:
        stage = Path(temporary) / "files"
        with zipfile.ZipFile(ARCHIVE) as package:
            members = list(safe_members(package))
            if "pat-intelligence.exe" not in package.namelist() or not any(
                name.startswith("background/") for name in package.namelist()
            ):
                raise ValueError("Windows package does not contain the Go backend executable")
            package.extractall(stage, members=members)

        target.mkdir(parents=True, exist_ok=True)
        backup = target / ".pat-backups" / datetime.now().strftime("%Y%m%d-%H%M%S")
        installed = []
        try:
            for source in sorted((p for p in stage.rglob("*") if p.is_file())):
                relative = source.relative_to(stage)
                destination = target / relative
                if destination.is_symlink():
                    raise ValueError(f"Refusing to replace symbolic link: {relative}")
                if destination.exists():
                    saved = backup / relative
                    saved.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(destination, saved)
                destination.parent.mkdir(parents=True, exist_ok=True)
                legacy_settings = target / "config" / "sources.json"
                if relative.as_posix() == "background/config/sources.json" and (
                    destination.exists() or legacy_settings.exists()
                ):
                    existing_settings = destination if destination.exists() else legacy_settings
                    old = json.loads(existing_settings.read_text(encoding="utf-8"))
                    new = json.loads(source.read_text(encoding="utf-8"))
                    destination.write_text(
                        json.dumps(source_merge(old, new), ensure_ascii=False, indent=2) + "\n",
                        encoding="utf-8",
                    )
                else:
                    shutil.copy2(source, destination)
                installed.append(relative)
            for name in LEGACY_LAUNCHERS:
                obsolete = target / name
                if obsolete.is_file():
                    saved = backup / "legacy-launchers" / name
                    saved.parent.mkdir(parents=True, exist_ok=True)
                    shutil.move(obsolete, saved)
        except Exception:
            for relative in reversed(installed):
                saved = backup / relative
                destination = target / relative
                if saved.exists():
                    shutil.copy2(saved, destination)
                elif destination.exists():
                    destination.unlink()
            raise
    return target


def main() -> int:
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_TARGET
    installed = install(target)
    print(f"Installed verified Windows application to: {installed}")
    print("Existing data, accounts, approvals and local source settings were preserved.")
    print(f"Next: open {installed} and double-click pat-intelligence.exe; supporting files are in background")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as error:
        print("Installation failed:", error)
        raise SystemExit(1)
