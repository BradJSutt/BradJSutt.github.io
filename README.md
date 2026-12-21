# BradJSutt.github.io

Portfolio and project documentation for Brad Sutton: `https://bradjsutt.github.io/`.

## Structure

- `index.html`: the landing page (single file, inline CSS/JS).
- `projects/`: generated project documentation pages:
  - `/projects/`: index, including the public report library
  - `/projects/windshield/`
  - `/projects/trellis/`
  - `/projects/stage-fright/`
  - `/projects/homelab-zero-trust/`
  - `/projects/cybersec-digest/`
  - `/projects/bandito-framework/`
  - `/projects/academic-security-projects/`
- `projects/reports/`: five sanitized public-release PDFs (STAGE FRIGHT, OSINT, Malware Analysis, Nessus, Android Forensics)
- `assets/docs.css`: shared stylesheet for documentation pages.
- `build_site.py`: regenerates `projects/` and `assets/docs.css` from `../projects/*.md`.
- `build_reports.py`: regenerates the sanitized public-release PDFs in `projects/reports/`.

## Build

The markdown source for every case study lives one folder up in `../projects/`. To regenerate after editing those files:

```powershell
& "C:\Users\brad_\Desktop\Default Project\.resume-build\Scripts\python.exe" build_site.py
```

Preview locally with any static server, e.g. `python -m http.server 8777 --bind 127.0.0.1`.

## Publishing

GitHub Pages serves the `main` branch of this repository at `https://bradjsutt.github.io/`. Pushing to `main` publishes the changes.
