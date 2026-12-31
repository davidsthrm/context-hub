# dev notes

The repo describes the system; the vault and the app live in private repos.

- **Page:** one `index.html`, no build step. Its text follows the "how it works" screen of the app; when that screen changes, this page changes with it.
- **Images:** `pip install fonttools`, then `python3 docs/assets/make_assets.py` rewrites the hero and the flow sketch in `assets/`. Render `assets/hero-light.svg` to `assets/hero-light.png` at 1280×640 for the social preview.
- **Deploy:** a push to `main` that touches `index.html` or `assets/` publishes both to GitHub Pages (`.github/workflows/pages.yml`).
- **Check:** look at the page at 390 and 1440 px, light and dark, with reduced motion, and make sure nothing scrolls sideways.
