"""Run locally in the PAT application folder; preserves data and configuration."""
import hashlib,json,os,shutil,sys,tempfile,urllib.request,zipfile
from pathlib import Path
from datetime import datetime
BASE='https://raw.githubusercontent.com/Witchayada-T/PAT-Intelligence/main/'
SCRIPT_ROOT=Path(__file__).resolve().parent
ROOT=SCRIPT_ROOT.parent if SCRIPT_ROOT.name.casefold()=='background' else SCRIPT_ROOT
PACKAGE='downloads/PAT-Intelligence-Windows.zip'
LEGACY_LAUNCHERS=('setup_admin.py','Start-PAT.bat','Start-PAT-Quiet.bat','Open-PAT.vbs','Stop-PAT.vbs','launch_pat.py')

def source_merge(old,new):
 by_name={item['name']:item for item in old}
 preserved=('enabled','pages_enabled','feed_url','page_hosts','rights_basis','page_delay_seconds','priority')
 result=[]
 for item in new:
  previous=by_name.pop(item['name'],None)
  merged=dict(item)
  if previous:
   connector_upgrade=int(item.get('connector_version',0))>int(previous.get('connector_version',0))
   if not connector_upgrade:merged.pop('migration_enable_once',None)
   for key in preserved:
    if key in previous:
     if connector_upgrade and key in ('enabled','pages_enabled','feed_url','page_hosts','rights_basis','page_delay_seconds'):continue
     if item.get('kind')=='feed_candidate' and previous.get('kind')=='reference' and not previous.get('feed_url') and key in ('enabled','feed_url','rights_basis'):continue
     merged[key]=previous[key]
  result.append(merged)
 return result+list(by_name.values())

def fetch(address):
 with urllib.request.urlopen(address,timeout=60) as response:return response.read(20_000_001)

def main():
 print('Close the PAT terminal and browser before updating. Your data folder will be preserved.')
 archive=fetch(BASE+PACKAGE)
 if len(archive)>20_000_000:raise ValueError('Unexpected package size')
 expected=fetch(BASE+'release/windows.sha256').decode().split()[0]
 if len(expected)!=64 or hashlib.sha256(archive).hexdigest()!=expected:raise ValueError('Package checksum failed; no files changed')
 with tempfile.TemporaryDirectory(prefix='.pat-update-',dir=ROOT) as temp:
  stage=Path(temp);archive_path=stage/'package.zip';archive_path.write_bytes(archive)
  with zipfile.ZipFile(archive_path) as package:
   for entry in package.infolist():
    parts=Path(entry.filename).parts
    if not parts or Path(entry.filename).is_absolute() or '..' in parts or ':' in entry.filename or '\\' in entry.filename:raise ValueError('Unsafe archive path')
    lowered=tuple(part.lower() for part in parts)
    if parts[0].lower() in ('data','.env','.git') or lowered[:2]==('background','data'):raise ValueError('Update attempted to overwrite protected data')
   if 'pat-intelligence.exe' not in package.namelist() or not any(name.startswith('background/') for name in package.namelist()):raise ValueError('Application executable or background files missing')
   package.extractall(stage/'files')
  files=stage/'files';backup=ROOT/'.pat-backups'/datetime.now().strftime('%Y%m%d-%H%M%S');backup.mkdir(parents=True)
  ordered=sorted((p for p in files.rglob('*') if p.is_file()),key=lambda p:0 if p.name=='pat-intelligence.exe' else 1)
  installed=[]
  try:
   for source in ordered:
    relative=source.relative_to(files);target=ROOT/relative
    if target.is_symlink() or any(parent.is_symlink() for parent in target.parents if parent!=ROOT and ROOT in parent.parents):raise ValueError('Refusing to overwrite symlink')
    if target.exists():
     saved=backup/relative;saved.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(target,saved)
    target.parent.mkdir(parents=True,exist_ok=True)
    if relative.as_posix()=='background/config/sources.json' and (target.exists() or (ROOT/'config/sources.json').exists()):
     existing=target if target.exists() else ROOT/'config/sources.json'
     merged=source_merge(json.loads(existing.read_text(encoding='utf-8')),json.loads(source.read_text(encoding='utf-8')))
     target.write_text(json.dumps(merged,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    else:shutil.copy2(source,target)
    installed.append(relative)
   for name in LEGACY_LAUNCHERS:
    obsolete=ROOT/name
    if obsolete.is_file():
     saved=backup/'legacy-launchers'/name;saved.parent.mkdir(parents=True,exist_ok=True);shutil.move(obsolete,saved)
  except Exception:
   for relative in reversed(installed):
    saved=backup/relative;target=ROOT/relative
    if saved.exists():shutil.copy2(saved,target)
    elif target.exists():target.unlink()
   raise
 print('Update installed. The main folder now contains pat-intelligence.exe and background. Double-click pat-intelligence.exe, then refresh the browser with Ctrl+F5.')
 print('Existing source activation/access settings preserved; new reference entries added.')
 print('Backup:',backup)

if __name__=='__main__':
 try:main()
 except Exception as e:
  print('Update failed:',e)
  print('Close the running PAT app and try again. If GitHub returns 404/403, check repository access.')
  sys.exit(1)
