"""Refresh user distributions without including secrets or the working database."""
import hashlib,os
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
ROOT=Path(__file__).resolve().parents[1]
os.chdir(ROOT)
files={str(p):p for folder in ['collector','config','web'] for p in Path(folder).rglob('*') if p.is_file() and '__pycache__' not in p.parts}
files.update({'pat-intelligence.exe':Path('dist/pat-intelligence.exe'),'README.md':Path('README.md'),'update_pat.py':Path('update_pat.py'),'Update-PAT.bat':Path('Update-PAT.bat')})
for p in Path('docs').rglob('*.md'):files[str(p)]=p
launcher='@echo off\r\ncd /d "%~dp0"\r\npat-intelligence.exe -root . -python python\r\npause\r\n'
full=Path('downloads/apps/PAT-Intelligence-Windows.zip');temp=full.with_suffix('.tmp')
with ZipFile(full) as old,ZipFile(temp,'w',ZIP_DEFLATED) as z:
 for item in old.infolist():
  if item.filename not in files and item.filename!='Start-PAT.bat':z.writestr(item,old.read(item.filename))
 for target,file in files.items():z.write(file,target)
 z.writestr('Start-PAT.bat',launcher)
os.replace(temp,full)
update=Path('downloads/updates/PAT-Windows-Update.zip')
with ZipFile(update,'w',ZIP_DEFLATED) as z:
 for target,file in files.items():z.write(file,target)
 z.writestr('Start-PAT.bat',launcher)
 z.writestr('READ-ME.txt','Close the app. Extract into the existing application folder; keep data unchanged. Run Start-PAT.bat and refresh with Ctrl+F5. Use Update-PAT.bat for subsequent updates. GPT requires a server-side API key. Feed errors and unconnected freight quotes remain explicit.\n')
Path(str(update)+'.sha256').write_text(hashlib.sha256(update.read_bytes()).hexdigest()+'  '+update.name+'\n')
with ZipFile('downloads/updates/PAT-Updater.zip','w',ZIP_DEFLATED) as z:
 z.write('update_pat.py','update_pat.py');z.write('Update-PAT.bat','Update-PAT.bat')
 z.writestr('READ-ME.txt','Extract both files into C:\\PAT (or your current app folder). Close the running PAT app. Double-click Update-PAT.bat. It downloads and applies the latest package automatically, preserving data. Restart Start-PAT.bat afterward. Python and accessible GitHub are required.\n')
with ZipFile('downloads/apps/PAT-Intelligence-Local-Docker.zip','w',ZIP_DEFLATED) as z:
 for folder in ['collector','cmd','web','config','deploy','docs']:
  for p in Path(folder).rglob('*'):
   if p.is_file() and '__pycache__' not in p.parts:z.write(p,p)
 for name in ['Dockerfile','compose.yaml','compose.local.yaml','.dockerignore','.env.example','Start-Docker.bat','start-local.sh','go.mod','README.md','DESIGN.md','UX-CONTRACT.md','downloads/data/collected-news.jsonl','downloads/reports/collection-report.json']:z.write(name,name)
for path in [full,update,Path('downloads/updates/PAT-Updater.zip'),Path('downloads/apps/PAT-Intelligence-Local-Docker.zip')]:
 with ZipFile(path) as z:assert z.testzip() is None
print('Distributions and updater checksum verified')
