"""Build the single current Windows download, with no working database or secrets."""
import hashlib,os
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
ROOT=Path(__file__).resolve().parents[1];os.chdir(ROOT)
package=Path('downloads/PAT-Intelligence-Windows.zip')
with ZipFile(package,'w',ZIP_DEFLATED) as z:
 for folder in ['collector','config','web','docs','seed']:
  for p in Path(folder).rglob('*'):
   if p.is_file() and '__pycache__' not in p.parts:z.write(p,p)
 for name in ['README.md','update_pat.py','Update-PAT.bat','Install-Import-Tools.bat','requirements-import.txt','setup_admin.py']:z.write(name,name)
 z.write('dist/pat-intelligence.exe','pat-intelligence.exe')
 z.writestr('Start-PAT.bat','@echo off\r\ncd /d "%~dp0"\r\npython setup_admin.py\r\nif errorlevel 1 exit /b 1\r\npat-intelligence.exe -root . -python python -collect-interval 5m\r\npause\r\n')
 z.writestr('READ-ME.txt','Install Python 3.11+. Extract into C:\\PAT. No data folder/database is included, so existing data is preserved. Double-click Start-PAT.bat. New installations import seed metadata once. Use Update-PAT.bat for future updates.\n')
with ZipFile(package) as z:assert z.testzip() is None;assert not any(n.startswith('data/') for n in z.namelist())
Path('release').mkdir(exist_ok=True);Path('release/windows.sha256').write_text(hashlib.sha256(package.read_bytes()).hexdigest()+'\n')
print('Single Windows package verified')
