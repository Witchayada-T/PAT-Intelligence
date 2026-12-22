"""Build a self-contained Finder app wrapper without changing the Windows package."""

import hashlib
import os
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
os.chdir(ROOT)

PACKAGE_ROOT = Path("PAT-Intelligence-Mac")
APP_ROOT = PACKAGE_ROOT / "PAT Intelligence.app"
CONTENTS = APP_ROOT / "Contents"
RESOURCES = CONTENTS / "Resources"
DOWNLOAD = Path("downloads/Mac/PAT-Intelligence-Mac.zip")


def add_file(archive: ZipFile, source: Path, target: Path) -> None:
    archive.write(source, target.as_posix())


DOWNLOAD.parent.mkdir(parents=True, exist_ok=True)
with ZipFile(DOWNLOAD, "w", ZIP_DEFLATED) as package:
    add_file(package, Path("docs/WEBSITE.md"), PACKAGE_ROOT / "WEBSITE.md")
    add_file(package, Path("macos/launcher"), CONTENTS / "MacOS/launcher")
    add_file(package, Path("macos/Info.plist"), CONTENTS / "Info.plist")
    add_file(package, Path("dist/macos/pat-intelligence-arm64"), RESOURCES / "bin/pat-intelligence-arm64")
    add_file(package, Path("dist/macos/pat-intelligence-amd64"), RESOURCES / "bin/pat-intelligence-amd64")

    for folder in ("collector", "config", "web", "seed"):
        for source in Path(folder).rglob("*"):
            if source.is_file() and "__pycache__" not in source.parts:
                add_file(package, source, RESOURCES / "background" / source)

    add_file(package, Path("docs/PAT-User-Guide-Mac.html"), RESOURCES / "background/docs/PAT-User-Guide.html")
    add_file(package, Path("docs/PAT-User-Guide-Mac.pdf"), RESOURCES / "background/docs/PAT-User-Guide.pdf")
    add_file(package, Path("docs/PAT-User-Guide-Mac.html"), PACKAGE_ROOT / "PAT-User-Guide-Mac.html")
    add_file(package, Path("docs/PAT-User-Guide-Mac.pdf"), PACKAGE_ROOT / "PAT-User-Guide-Mac.pdf")

    package.writestr(
        (PACKAGE_ROOT / "READ-ME-FIRST.txt").as_posix(),
        "PAT Intelligence สำหรับ Mac\n\n"
        "1. แตก ZIP แล้วลาก PAT Intelligence.app ไปไว้ใน Applications\n"
        "2. ดับเบิลคลิก PAT Intelligence.app\n"
        "3. หาก Mac บล็อกแอปครั้งแรก ให้ Control-click > Open > Open\n"
        "4. แอปเตรียม Python ให้อัตโนมัติ ไม่ต้องเปิด Terminal\n"
        "5. เมื่อใช้งานเสร็จ กดปุ่ม ปิดโปรแกรม ในหน้าเว็บก่อนปิดแท็บ\n",
    )

with ZipFile(DOWNLOAD) as package:
    assert package.testzip() is None
    names = package.namelist()
    assert names and all(Path(name).parts[0] == PACKAGE_ROOT.name for name in names)
    assert not any("/data/" in f"/{name}" or "__pycache__" in name for name in names)
    assert any(name.endswith("PAT Intelligence.app/Contents/MacOS/launcher") for name in names)
    assert any(name.endswith("pat-intelligence-arm64") for name in names)
    assert any(name.endswith("pat-intelligence-amd64") for name in names)
    for executable in ("launcher", "pat-intelligence-arm64", "pat-intelligence-amd64"):
        entry = next(info for info in package.infolist() if info.filename.endswith(executable))
        assert (entry.external_attr >> 16) & 0o111, f"{executable} is not executable"

Path("release").mkdir(exist_ok=True)
Path("release/macos.sha256").write_text(hashlib.sha256(DOWNLOAD.read_bytes()).hexdigest() + "\n")
print("Mac package verified; Windows package was not modified")
