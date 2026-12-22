"""Build the single current Windows download, with no working database or secrets."""
import hashlib,os,csv,json
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
ROOT=Path(__file__).resolve().parents[1];os.chdir(ROOT)
package=Path('downloads/PAT-Intelligence-Windows.zip')
with ZipFile(package,'w',ZIP_DEFLATED) as z:
 for folder in ['collector','config','web','seed']:
  for p in Path(folder).rglob('*'):
   if p.is_file() and '__pycache__' not in p.parts:z.write(p,Path('background')/p)
 # Include only the dated public archive additions. The original links already ship in seed.
 publishers={'www.dailynews.co.th':'Daily News','www.thaipbs.or.th':'Thai PBS','www.port.co.th':'PAT'}
 from urllib.parse import urlsplit
 with Path('website/links.csv').open(encoding='utf-8',newline='') as links:
  records=[]
  for row in csv.DictReader(links):
   publisher=publishers.get(urlsplit(row['url']).netloc)
   if publisher:
    records.append(json.dumps(dict(url=row['url'],publisher=publisher,title=row['description_th'],
        published_at=row['published_at'],topic=row['catalog'],excerpt='',provenance='PAT public link archive',
        rights_basis='Public headline and link for local indexing'),ensure_ascii=False))
  z.writestr('background/seed/public-links.jsonl','\n'.join(records)+'\n')
 for name in ['docs/PAT-Annual-Master-Prompt-TH.txt','docs/WEBSITE.md','docs/PAT-User-Guide.html','docs/PAT-User-Guide.pdf','README.md','update_pat.py','Update-PAT.bat','Install-Import-Tools.bat','requirements-import.txt','Check-Collector.bat','check_collector.py']:z.write(name,Path('background')/name)
 z.write('dist/pat-intelligence.exe','pat-intelligence.exe')
 z.writestr('background/READ-ME.txt','Install Windows Python 3.11+ with Add Python to PATH. Extract into C:\\PAT, then double-click pat-intelligence.exe. All supporting files are in background. The dashboard opens directly with no administrator setup, account or sign-in. Use the close application button in the website before backup or shutdown. No data folder/database is included, so existing data is preserved.\n')
with ZipFile(package) as z:
 assert z.testzip() is None
 assert set(Path(n).parts[0] for n in z.namelist())=={'pat-intelligence.exe','background'}
 assert not any(n.startswith('data/') or n.startswith('background/data/') for n in z.namelist())
 assert not any('OpenAI' in n or 'GPT-' in n for n in z.namelist())
Path('release').mkdir(exist_ok=True);Path('release/windows.sha256').write_text(hashlib.sha256(package.read_bytes()).hexdigest()+'\n')
print('Single Windows package verified')
