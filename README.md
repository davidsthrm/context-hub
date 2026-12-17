<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/hero-dark.svg">
  <img alt="context hub: can every ai chat know what i know? Obsidian, Notion and chats feed one private vault synced four times a day, and Claude, Codex, Gemini and a local model read it." src="assets/hero-light.svg">
</picture>

## context hub
**can every ai chat know what i know?**<br>
all about notes, agents and memory.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/flow-dark.svg">
  <img alt="Hand-drawn diagram of the context hub flow. Notes, tasks and chats leave append-only events, a sync runs four times a day to update one private vault, and every agent and chat reads it through MCP." src="assets/flow-light.svg">
</picture>

One private vault sits in the middle. Claude, Codex, Gemini and a local model search it through MCP, on the Mac or through a small Cloudflare Worker that only I can sign in to. Coding sessions and chats leave short append-only events, and four times a day a sync mirrors Notion, scans my repositories and files open events into the right notes: a language model drafts on a branch, and a script checks and merges what passes.

The interactive explainer page, with deeper detail on each part and rule: [davidsthrm.github.io/context-hub](https://davidsthrm.github.io/context-hub/)

**so far:** one vault, read by Claude, Codex, Gemini and a local model on my Mac, iPhone and iPad, and kept up to date four times a day.

<sub>in daily use, the vault itself stays private<br>
obsidian, notion api, ntfy, github actions, cloudflare workers, mcp, ollama, python<br>
fonts SIL OFL 1.1, see [NOTICE.md](NOTICE.md)</sub>
