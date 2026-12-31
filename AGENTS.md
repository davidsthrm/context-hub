# context hub – instructions for agents

Explainer of David's personal AI and knowledge system, and the one public repo about it. `index.html` and `assets/` are deployed to GitHub Pages by `.github/workflows/pages.yml` on every push to `main`. The system itself (the vault, the app) lives in private repos; this one only describes it. The page's text follows the app's "how it works" screen: when that changes, change the page with it.

## Everything here is public: what never goes into the repo
- paths, file or folder names of the private vault, names of other private repos, URLs of private services, exact schedules beyond "four times a day", tokens or keys
- personal data: health, money, grades, family, other people's details, David's surname
- invented numbers, quotes or features: every claim is true today

## Style
- English. Lowercase for names, headings, questions, taglines, the repo description and topics; normal case in running sentences and for proper names (Obsidian, Claude, GitHub)
- no `·` or other ornamental separators, no badges, at most one emoji, no AI filler phrases
- colours: light paper `#FAFAF7`, ink `#1A1A1A`, quiet `#8A8A85`; dark `#0D1117`, `#E6EDF3`, `#8B949E`; accent `#2F6FDB` (light) and `#6EA8FE` (dark), used only in visuals
- type: the page uses the app's faces, Switzer and IBM Plex Mono (numbers only); the README images use Geist. Sketches hand-drawn (Excalidraw style, Excalifont), exported as SVG in light and dark, ink lines, accent fills at 15–25 % opacity, one idea per drawing
- README: hero image 1280×640 (light and dark via `<picture>`, also the social preview), then name, question, "all about" line, one sketch, 2–4 plain sentences, the `**so far:**` line at the bottom, status and stack in `<sub>`. 15–40 lines; no install, usage, contributing or feature sections
- page: one `index.html`, no build step. Check it rendered at 390 and 1440 px, light and dark, with `prefers-reduced-motion` respected and no horizontal scroll

## Git
- every commit as David, with this repo's local `user.name` and `user.email`; no AI author, co-author trailer or "generated with" line
- conventional commits (`feat:`, `docs:`, `fix:`); small changes go straight to `main`
- keep `docs/STATUS.md` current: its first line after the heading is the project status in one sentence
