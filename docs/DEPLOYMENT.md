# Local Windows application

PAT Intelligence is distributed as one Windows application package. It runs the Go backend, Python news collector, SQLite evidence store and responsive dashboard on the same computer. No Docker, Ubuntu, VPS, domain or public server is required.

## Install once

1. Download only `downloads/PAT-Intelligence-Windows.zip`.
2. Install Windows Python 3.11 or later and select **Add Python to PATH**.
3. Extract the ZIP into `C:\PAT`.
4. Run `Start-PAT.bat` once. Create the sole administrator account privately when prompted.
5. The application opens `http://127.0.0.1:8080`. Sign in and create ordinary user accounts if other people will use this computer.
6. Run `Install-Import-Tools.bat` once if Excel or PDF imports are needed.

## Everyday use

Double-click `Open-PAT.vbs`. It starts the packaged Go application in the background and opens the dashboard. Double-click `Stop-PAT.vbs` when finished. Use `Start-PAT.bat` only when setup is incomplete or a detailed startup error is needed.

Collection and scheduled checks run while the application is open. Closing the application or shutting down the computer stops collection until the next launch. Each installation keeps a separate `data` folder containing its accounts, collected news, approvals, action history and imported evidence.

## Update without losing data

Close the application and run `Update-PAT.bat`. The updater verifies the package checksum, backs up replaced program files, merges source settings and preserves the local `data` folder. Never replace or delete `C:\PAT\data` during a routine update.

For a source checkout, run `Install-PAT-Windows.bat` from Git Bash. It verifies the bundled Windows ZIP and installs or repairs `C:\PAT` without downloading a second package.

## AI connection

AI is optional. News collection, stored-news search, manual evidence export, review and approvals work without an API key. When OpenAI API access is selected, store `PAT_GPT_API_KEY` in the private Windows user environment and restart the application. A ChatGPT subscription does not supply API billing. Never enter an API key in chat, GitHub or a browser form.

## Backup and recovery

Stop the application before copying `C:\PAT\data` to protected backup storage. The backup can include password hashes and imported organizational material, so keep access restricted. Test restoration in a separate folder before replacing a working database.

Local administrator recovery: close the application, open a terminal in `C:\PAT`, run `python setup_admin.py --reset`, then reopen PAT Intelligence. Sessions are invalidated when the application restarts.

## Scope

The active release is local Windows only. The interface remains responsive for the computer's browser, but other devices do not receive a shared public URL. Previous VPS, Docker, Render, Cloudflare Tunnel and Linux launcher material is retained under `unused/` for historical reference and is not required by this release.
