# Local Windows architecture

PAT Intelligence uses one local Windows application package. The packaged Go executable serves the browser interface and local API on `127.0.0.1:8080`. Python owns news collection, screening, quantitative imports and AI-analysis orchestration. SQLite stores evidence, reviews, action history and settings under the installation's `data` folder.

The browser never receives publisher credentials or AI keys. Go restricts the service to localhost, serializes background jobs, and invokes Python with the configured Windows interpreter. The website opens directly in local reviewer mode with the editing, review and approval tools available.

`pat-intelligence.exe` is the single active launcher in the installation root. All supporting assets, tools, configuration and local data are under `background`. The executable finds that system folder, migrates the older flat layout once, checks Windows Python, starts the local Go service and opens the dashboard without account setup or sign-in. The reviewer stops the application with the separate ปิดโปรแกรม button in the main navigation. Scheduled collection runs only while the local application is running.

Each installation has an independent SQLite database. Moving or copying program files does not merge data between computers. Updates preserve the `data` folder and source configuration. Public-hosting and container files are outside the current local Windows release.
