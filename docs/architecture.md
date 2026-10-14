# Local Windows architecture

PAT Intelligence uses one local Windows application package. The packaged Go executable serves the browser interface and local API on `127.0.0.1:8080`. Python owns news collection, screening, quantitative imports and AI-analysis orchestration. SQLite stores evidence, reviews, action history and settings under the installation's `data` folder.

The browser never receives publisher credentials or AI keys. Go restricts the service to localhost, serializes background jobs, and invokes Python with the configured Windows interpreter. The website opens directly in local reviewer mode with the editing, review and approval tools available.

`pat-intelligence.exe` is the single active launcher. It finds its installation folder, checks Windows Python, starts the local Go service and opens the dashboard without account setup or sign-in. The reviewer stops the application from ปิดโปรแกรม. Scheduled collection runs only while the local application is running.

Each installation has an independent SQLite database. Moving or copying program files does not merge data between computers. Updates preserve the `data` folder and source configuration. Previous public-hosting and container designs are archived under `unused/hosting/` and are outside the active release.
