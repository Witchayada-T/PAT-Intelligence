# Download only PAT-Intelligence-Windows.zip

This is the only current download. It includes the application, launcher and updater. Requires Python 3.11+; no Docker.

Extract into C:\PAT and double-click pat-intelligence.exe. The browser opens the dashboard directly without administrator setup, an account or sign-in. The ZIP contains no data database; existing records are preserved. New installations import the bundled seed once. For future updates close the app from ปิดโปรแกรม and run Update-PAT.bat.

If you are upgrading from the previous BAT/VBS release, use its Stop-PAT.vbs once, then run Update-PAT.bat. The updater archives the old launch scripts. After that, use only pat-intelligence.exe.

Alternative packages and standalone exports are archived in ../unused/ and are not needed for normal use.
