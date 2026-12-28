CyberEmpath 3.0 — local prototype
1. Stop the previous server (Ctrl+C), extract this ZIP into its own folder.
2. Double-click run-windows.cmd. If Flask is missing, run python -m pip install -r requirements.txt in this folder.
3. Visit http://127.0.0.1:8501/ for the homepage.
4. Participant portal opens the existing Google Form; no new response storage or consent workflow is implemented here.
5. Research workspace is at /researcher. Import the bundled synthetic CSV as Synthetic demo to test demographics.
6. Keep local only: no researcher authentication or production security has been implemented. Never expose this development server publicly. Synthetic responses are not research evidence.
