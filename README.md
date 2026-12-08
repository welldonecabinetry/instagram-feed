# Welldone Instagram feed
Every day GitHub runs `fetch.py`, which saves the latest @welldone.cabinetry posts to `docs/`.
GitHub Pages serves them; the home page of welldonecabinetry.com reads `feed.json`.
Secrets: `IG_TOKEN` (Instagram access), `GH_PAT` (lets the job save the renewed token).
Manual update: Actions → Update Instagram feed → Run workflow.
