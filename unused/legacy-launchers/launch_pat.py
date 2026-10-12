"""Launch Go with the exact Python runtime and open the real server after readiness."""
import json,subprocess,sys,threading,time,urllib.request,webbrowser
from pathlib import Path

def server_ready():
 try:
  opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
  with opener.open('http://127.0.0.1:8080/api/auth/status',timeout=1) as response:data=json.load(response)
  return 'authenticated' in data and 'setup_needed' in data
 except (OSError,ValueError):return False

def server_command(root,python):
 binary=next((p for p in (root/'pat-intelligence.exe',root/'dist/pat-intelligence.exe') if p.is_file()),None)
 if binary is None:raise FileNotFoundError('Go executable missing. In a source checkout build dist/pat-intelligence.exe, or use the complete Windows app ZIP.')
 return [str(binary),'-root',str(root),'-python',python,'-collect-interval','5m']

def open_when_ready(process):
 # Only localhost: bypass external proxies for this readiness check.
 opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
 for _ in range(60):
  if process.poll() is not None:return
  try:
   with opener.open('http://127.0.0.1:8080/api/auth/status',timeout=1) as response:data=json.load(response)
   if 'authenticated' in data and 'setup_needed' in data:
    print('Backend ready. Opening http://localhost:8080',flush=True);webbrowser.open('http://localhost:8080');return
  except (OSError,ValueError):pass
  time.sleep(.5)
 print('Server readiness was not confirmed. Read the startup messages in this window.',file=sys.stderr)

def main():
 root=Path(__file__).resolve().parent
 if server_ready():
  print('PAT Intelligence is already running. Opening the website.',flush=True);webbrowser.open('http://localhost:8080');return 0
 print('Starting PAT Intelligence. Keep this window open.',flush=True)
 try:
  process=subprocess.Popen(server_command(root,sys.executable),cwd=root)
  threading.Thread(target=open_when_ready,args=(process,),daemon=True).start()
  try:code=process.wait()
  except KeyboardInterrupt:process.terminate();code=process.wait()
 except OSError as error:print('Backend could not start:',error,file=sys.stderr);code=1
 if code:print('PAT Intelligence stopped with an error. Read the message above.',file=sys.stderr)
 return code
if __name__=='__main__':raise SystemExit(main())
