# Local Windows application

PAT Intelligence is distributed as one Windows application package. It runs the Go backend, Python news collector, SQLite evidence store and responsive dashboard on the same computer. No Docker, Ubuntu, VPS, domain or public server is required.

## Install once

1. Download only `downloads/PAT-Intelligence-Windows.zip`.
2. Install Windows Python 3.11 or later and select **Add Python to PATH**.
3. Extract the ZIP into `C:\PAT`.
4. The extracted folder contains `pat-intelligence.exe` and `background`. Double-click only `pat-intelligence.exe`; the application opens `http://127.0.0.1:8080` automatically.
5. The dashboard opens directly in local reviewer mode. There is no administrator setup, account or sign-in step.
6. Run `background\Install-Import-Tools.bat` once if Excel or PDF imports are needed.

## Everyday use

Double-click `pat-intelligence.exe`. It starts in the background and opens the dashboard. Repeated clicks reopen the running application. When finished, press the separate **ปิดโปรแกรม** button in the main navigation, confirm, wait for the closed message, and then close the browser tab. Closing only the tab does not stop the local application.

Collection and scheduled checks run while the application is open. Closing the application or shutting down the computer stops collection until the next launch. Each installation keeps a separate `background\data` folder containing collected news, reviews, action history and imported evidence.

## Update without losing data

Close the application and run `background\Update-PAT.bat`. The updater verifies the package checksum, backs up replaced program files, merges source settings and preserves `background\data`. The first start after upgrading the older flat layout moves existing data and settings under `background` automatically. Never replace or delete `C:\PAT\background\data` during a routine update.

For a source checkout, run `Install-PAT-Windows.bat` from Git Bash. It verifies the bundled Windows ZIP and installs or repairs `C:\PAT` without downloading a second package.

## AI connection

AI is optional. News collection, stored-news search, manual evidence export, review and approvals work without an API key. When OpenAI API access is selected, store `PAT_GPT_API_KEY` in the private Windows user environment and restart the application. A ChatGPT subscription does not supply API billing. Never enter an API key in chat, GitHub or a browser form.

## Backup and recovery

Stop the application before copying `C:\PAT\background\data` to protected backup storage. The backup can include imported organizational material, so keep access restricted. Test restoration in a separate folder before replacing a working database.

Startup errors open a local explanation page and are recorded in `C:\PAT\background\data\pat-intelligence.log`.

## Scope

The active release is local Windows only. The interface remains responsive for the computer's browser, but other devices do not receive a shared public URL. Superseded VPS, Docker, Render, Cloudflare Tunnel and Linux launcher files have been removed from the current release.
