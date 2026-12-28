CyberEmpath 4.0 — local researcher workspace
Stop the previous server, extract into a new folder, and run run-windows.cmd.
First launch prompts for a new password twice (typing is invisible). Minimum 12 characters.
Open http://127.0.0.1:8501 and click Research workspace. Sign in with that password.
Import the included CSV as Synthetic demo, then check Dataset history, logout and login again.
The SQLite database is private_data/workspace.sqlite3, generated locally. It retains analysis snapshots including individual domain scores and aggregate demographics; no raw CSV, names, or emails are intentionally stored. Use neutral filenames. Scores may still be sensitive. SQLite is NOT encrypted. Protect the folder and backups; do not upload the database or use real participant data without approved safeguards. Deletion is logical, not guaranteed secure erasure. The original file hash refers to the uploaded bytes, not proof of authenticity.
This is a single-user local prototype, not suitable for public hosting. HTTPS, production hosting, access controls, privacy and security review are still needed. The login rate limit is in memory; restarting clears it. Google Forms remains external. Synthetic data is for testing only.

Version 5: full-dataset descriptive statistics, per-domain raw Cronbach alpha, Pearson correlations, heatmaps and CSV statistical export. Older snapshots require reimport for new statistics. Last active selection persists after login/restart. Optional migration: with both servers stopped, copy the entire private_data folder from V4 into V5 before first launch; this retains password and history. Keep private and do not upload. After migration open the desired saved dataset once, or reimport for statistics. Local testing only; database is not encrypted.
