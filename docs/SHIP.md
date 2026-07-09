# Ship checklist — TourMind

Use this when publishing or refreshing the public demo.

## Local

```bash
cd tourmind
python3 -m venv .venv
make install
make demo
make ui          # http://127.0.0.1:8505
make test && make lint
```

## GitHub

```bash
git status
git push origin main
```

Repo: https://github.com/stephencox1026/tourmind

## Streamlit Cloud

1. Open [share.streamlit.io](https://share.streamlit.io) → **New app**
2. Repository: `stephencox1026/tourmind`
3. Branch: `main`
4. Main file path: `ui/cloud_app.py`
5. Python version: 3.11+ (default is fine)
6. Advanced → confirm `requirements.txt` is detected
7. Deploy — first boot runs `make demo` equivalent (1–2 minutes)
8. Live URL: _paste after deploy_

No secrets required for the offline demo (`TOURMIND_OFFLINE=true` is set by the Cloud entrypoint).

## Screenshots + Loom

1. Capture stills into `docs/screenshots/` (KPIs, Approvals inbox, Investigations queue, Evidence)
2. Record ~3 min walkthrough with [docs/DEMO.md](DEMO.md)
3. Paste the Loom URL into README under **Demo video**

## Done when

- [ ] Public repo loads
- [ ] Live Cloud URL opens the command center
- [ ] README has live link + screenshots + Loom link
- [ ] `make demo && make ui` still works offline
