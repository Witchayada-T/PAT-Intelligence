# Local Windows architecture

PAT Intelligence uses one local Windows application package. The packaged Go executable serves the browser interface and authenticated API on `127.0.0.1:8080`. Python owns news collection, screening, quantitative imports and AI-analysis orchestration. SQLite stores evidence, accounts, approvals, action history and settings under the installation's `data` folder.

The browser never receives publisher credentials or AI keys. Go enforces authentication and roles, serializes background jobs, and invokes Python with the exact Windows interpreter selected by the launcher. One administrator manages sources, imports, reviews and accounts; ordinary users read approved information and work within their permitted actions.

`pat-intelligence.exe` is the single active launcher. It finds its installation folder, checks Windows Python, starts the local Go service, opens the browser, and exposes first-time administrator setup only through localhost. The administrator stops the application from บัญชีของฉัน. Scheduled collection runs only while the local application is running.

Each installation has an independent SQLite database. Moving or copying program files does not merge data between computers. Updates preserve the `data` folder and source configuration. Previous public-hosting and container designs are archived under `unused/hosting/` and are outside the active release.
