"""Build the single current Windows download, with no working database or secrets."""
import hashlib,os
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
ROOT=Path(__file__).resolve().parents[1];os.chdir(ROOT)
package=Path('downloads/PAT-Intelligence-Windows.zip')
with ZipFile(package,'w',ZIP_DEFLATED) as z:
 for folder in ['collector','config','web','seed']:
  for p in Path(folder).rglob('*'):
   if p.is_file() and '__pycache__' not in p.parts:z.write(p,p)
 for name in ['docs/PAT-User-Guide.html','docs/PAT-User-Guide.pdf','README.md','update_pat.py','Update-PAT.bat','Install-Import-Tools.bat','requirements-import.txt','Check-Collector.bat','check_collector.py']:z.write(name,name)
 z.write('dist/pat-intelligence.exe','pat-intelligence.exe')
 z.writestr('READ-ME.txt','Install Windows Python 3.11+ with Add Python to PATH. Extract into C:\\PAT, then double-click pat-intelligence.exe. The dashboard opens directly with no administrator setup, account or sign-in. Use the close application button in the website before backup or shutdown. No data folder/database is included, so existing data is preserved.\n')
with ZipFile(package) as z:
 assert z.testzip() is None
 assert not any(n.startswith('data/') for n in z.namelist())
 assert not any('OpenAI' in n or 'GPT-' in n for n in z.namelist())
Path('release').mkdir(exist_ok=True);Path('release/windows.sha256').write_text(hashlib.sha256(package.read_bytes()).hexdigest()+'\n')
print('Single Windows package verified')
