"""Generate the README hero and hand-drawn flow sketch in light and dark.

Text is drawn as SVG path outlines from Geist (titles, SIL OFL 1.1) and
Excalifont (sketches, SIL OFL 1.1), so the SVGs need no font at view time.
Needs fontTools (`pip install fonttools`).

    python3 docs/assets/make_assets.py
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass
from pathlib import Path
from xml.sax.saxutils import escape

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = ROOT / "assets"


@dataclass(frozen=True)
class Theme:
    name: str
    paper: str | None
    ink: str
    quiet: str
    accent: str
    accent_line: str
    fill_opacity: float


THEMES = [
    Theme(
        name="light",
        paper="#FAFAF7",
        ink="#1A1A1A",
        quiet="#8A8A85",
        accent="#2F6FDB",
        accent_line="#2F6FDB",
        fill_opacity=0.18,
    ),
    Theme(
        name="dark",
        paper=None,
        ink="#E6EDF3",
        quiet="#8B949E",
        accent="#6EA8FE",
        accent_line="#E6EDF3",
        fill_opacity=0.20,
    ),
]


class FontOutline:
    def __init__(self, path: Path):
        font = TTFont(path)
        self.cmap = font.getBestCmap()
        self.glyphs = font.getGlyphSet()
        self.hmtx = font["hmtx"]
        self.upm = font["head"].unitsPerEm

    def _check(self, s: str) -> None:
        missing = [c for c in s if ord(c) not in self.cmap]
        assert not missing, f"missing glyphs {missing!r} in {s!r}"

    def width(self, s: str, size: float) -> float:
        self._check(s)
        return sum(self.hmtx[self.cmap[ord(c)]][0] for c in s) * size / self.upm

    def fits(self, s: str, size: float, room: float) -> None:
        w = self.width(s, size)
        assert w <= room, f"{s!r} is {w:.1f} px wide, room {room:.1f} px"

    def text(
        self,
        s: str,
        x: float,
        y: float,
        size: float,
        color: str,
        anchor: str = "start",
        opacity: float | None = None,
    ) -> str:
        self._check(s)
        w = self.width(s, size)
        x -= {"start": 0.0, "middle": w / 2, "end": w}[anchor]
        advance = 0
        parts: list[str] = []
        for c in s:
            name = self.cmap[ord(c)]
            pen = SVGPathPen(self.glyphs)
            self.glyphs[name].draw(pen)
            cmds = pen.getCommands()
            if cmds:
                parts.append(f'<path transform="translate({advance:.0f} 0)" d="{cmds}"/>')
            advance += self.hmtx[name][0]
        k = size / self.upm
        op = f' fill-opacity="{opacity}"' if opacity is not None else ""
        return (
            f'<g fill="{color}"{op} transform="translate({x:.1f} {y:.1f}) scale({k:.5f} {-k:.5f})">'
            + "".join(parts)
            + "</g>"
        )


GEIST = FontOutline(HERE / "fonts/Geist-Regular.ttf")
EXCALI = FontOutline(HERE / "fonts/Excalifont-Regular.ttf")


def svg(w: int, h: int, body: list[str], paper: str | None, title: str, font_note: str) -> str:
    bg = f'<rect width="{w}" height="{h}" fill="{paper}"/>' if paper else ""
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">'
        f"<title>{escape(title)}</title>"
        f"<!-- {font_note} -->"
        f"{bg}{''.join(body)}</svg>\n"
    )


class Sketch:
    """Excalidraw-like hand-drawn strokes: double pass with slight bow and corner overshoot."""

    def __init__(self, seed: int):
        self.rng = random.Random(seed)

    def j(self, r: float) -> float:
        return self.rng.uniform(-r, r)

    def line(self, x1, y1, x2, y2, stroke, width=2.2, rough=1.8, dash: str = "") -> str:
        out = []
        length = math.hypot(x2 - x1, y2 - y1) or 1.0
        nx, ny = -(y2 - y1) / length, (x2 - x1) / length
        extra = f' stroke-dasharray="{dash}"' if dash else ""
        for _ in range(2):
            a = (x1 + self.j(rough), y1 + self.j(rough))
            b = (x2 + self.j(rough), y2 + self.j(rough))
            bow = self.j(min(5.0, length * 0.012))
            c = ((a[0] + b[0]) / 2 + nx * bow + self.j(1.0), (a[1] + b[1]) / 2 + ny * bow + self.j(1.0))
            out.append(
                f'<path d="M{a[0]:.1f} {a[1]:.1f} Q{c[0]:.1f} {c[1]:.1f} {b[0]:.1f} {b[1]:.1f}" '
                f'fill="none" stroke="{stroke}" stroke-width="{width}" stroke-linecap="round"{extra}/>'
            )
        return "".join(out)

    def curve(self, x1, y1, cx, cy, x2, y2, stroke, width=2.1, rough=1.6, dash: str = "") -> str:
        out = []
        extra = f' stroke-dasharray="{dash}"' if dash else ""
        for _ in range(2):
            a = (x1 + self.j(rough), y1 + self.j(rough))
            c = (cx + self.j(rough * 1.3), cy + self.j(rough * 1.3))
            b = (x2 + self.j(rough), y2 + self.j(rough))
            out.append(
                f'<path d="M{a[0]:.1f} {a[1]:.1f} Q{c[0]:.1f} {c[1]:.1f} {b[0]:.1f} {b[1]:.1f}" '
                f'fill="none" stroke="{stroke}" stroke-width="{width}" stroke-linecap="round"{extra}/>'
            )
        return "".join(out)

    def box(self, x, y, w, h, stroke, width=2.2, dash: str = "") -> str:
        o = 3.5
        return "".join([
            self.line(x - o, y, x + w + o, y, stroke, width=width, dash=dash),
            self.line(x + w, y - o, x + w, y + h + o, stroke, width=width, dash=dash),
            self.line(x + w + o, y + h, x - o, y + h, stroke, width=width, dash=dash),
            self.line(x, y + h + o, x, y - o, stroke, width=width, dash=dash),
        ])

    def arrowhead(self, x2, y2, ang, stroke, size=14.0, width=2.2) -> str:
        return "".join(
            self.line(
                x2,
                y2,
                x2 - size * math.cos(ang + s),
                y2 - size * math.sin(ang + s),
                stroke,
                width=width,
                rough=0.9,
            )
            for s in (0.44, -0.44)
        )

    def arrow(self, x1, y1, x2, y2, stroke, width=2.2, dash: str = "", split: bool = False):
        ang = math.atan2(y2 - y1, x2 - x1)
        shaft = self.line(x1, y1, x2, y2, stroke, width=width, dash=dash)
        head = self.arrowhead(x2, y2, ang, stroke, width=width)
        return (shaft, head) if split else (shaft + head)

    def curved_arrow(self, x1, y1, cx, cy, x2, y2, stroke, width=2.1, dash: str = "", split: bool = False):
        ang = math.atan2(y2 - cy, x2 - cx)
        shaft = self.curve(x1, y1, cx, cy, x2, y2, stroke, width=width, dash=dash)
        head = self.arrowhead(x2, y2, ang, stroke, size=13.5, width=width)
        return (shaft, head) if split else (shaft + head)

    def circle(self, cx, cy, r, stroke, width=1.9, rough=0.8, fill: str = "none", fill_opacity: float = 1.0) -> str:
        out = []
        if fill != "none":
            out.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="{fill}" fill-opacity="{fill_opacity}"/>')
        k = r * 1.04
        for _ in range(2):
            pts = [
                (cx + r + self.j(rough), cy + self.j(rough)),
                (cx + self.j(rough), cy + r + self.j(rough)),
                (cx - r + self.j(rough), cy + self.j(rough)),
                (cx + self.j(rough), cy - r + self.j(rough)),
            ]
            ctrls = [
                (cx + k + self.j(rough), cy + k + self.j(rough)),
                (cx - k + self.j(rough), cy + k + self.j(rough)),
                (cx - k + self.j(rough), cy - k + self.j(rough)),
                (cx + k + self.j(rough), cy - k + self.j(rough)),
            ]
            d = f"M{pts[0][0]:.1f} {pts[0][1]:.1f}"
            for i in range(4):
                p2 = pts[(i + 1) % 4]
                c = ctrls[i]
                d += f" Q{c[0]:.1f} {c[1]:.1f} {p2[0]:.1f} {p2[1]:.1f}"
            out.append(f'<path d="{d}" fill="none" stroke="{stroke}" stroke-width="{width}" stroke-linecap="round"/>')
        return "".join(out)

    def poly(self, pts, stroke, width=1.9, rough=1.0, closed=True, dash: str = "") -> str:
        out = []
        n = len(pts)
        limit = n if closed else n - 1
        for i in range(limit):
            a = pts[i]
            b = pts[(i + 1) % n]
            out.append(self.line(a[0], a[1], b[0], b[1], stroke, width=width, rough=rough, dash=dash))
        return "".join(out)

    def spark(self, cx, cy, r, stroke, width=1.8) -> str:
        d = r * 0.52
        return "".join([
            self.line(cx - r, cy, cx + r, cy, stroke, width=width, rough=0.5),
            self.line(cx, cy - r, cx, cy + r, stroke, width=width, rough=0.5),
            self.line(cx - d, cy - d, cx + d, cy + d, stroke, width=width * 0.8, rough=0.4),
            self.line(cx - d, cy + d, cx + d, cy - d, stroke, width=width * 0.8, rough=0.4),
        ])


def soft_fill(t: Theme, x: float, y: float, w: float, h: float, rx: float = 6) -> str:
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{t.accent}" fill-opacity="{t.fill_opacity}"/>'


# ---------------------------------------------------------------- 1. Flow sketch (Excalifont)
def flow(t: Theme, inline: bool = False) -> str:
    """Hand-drawn flow: I write -> events -> sync four times a day -> vault -> agents and chats read it.

    When inline=True, emits an interactive SVG wired to CSS tokens (--ink, --quiet, --accent)
    for direct embedding in index.html so it works offline and on any preview server.
    """
    W, H = 984, 434
    s = Sketch(seed=17)
    ink = "var(--ink)" if inline else t.ink
    quiet = "var(--quiet)" if inline else t.quiet
    accent = "var(--accent)" if inline else t.accent
    fill_op = "var(--vault-fill)" if inline else str(t.fill_opacity)
    body: list[str] = []

    def node(box_id, jump, x, y, w, h, title, lines, accent_fill=False):
        parts: list[str] = []
        if inline:
            parts.append(f'<rect class="node-bg" x="{x}" y="{y}" width="{w}" height="{h}" rx="8"/>')
        if accent_fill:
            parts.append(f'<rect x="{x + 2}" y="{y + 2}" width="{w - 4}" height="{h - 4}" rx="6" fill="{accent}" fill-opacity="{fill_op}"/>')
        parts.append(f'<g class="node-frame">{s.box(x, y, w, h, ink)}</g>')
        EXCALI.fits(title, 25, w - 24)
        if len(lines) == 1:
            ty = y + h * 0.43
        elif len(lines) == 2:
            ty = y + 39
        else:
            ty = y + 36
        parts.append(EXCALI.text(title, x + w / 2, ty, 25, ink, "middle"))
        sub_color = ink if accent_fill else quiet
        sub_op = 0.76 if accent_fill else None
        for idx, ln in enumerate(lines):
            EXCALI.fits(ln, 18.5, w - 24)
            parts.append(EXCALI.text(ln, x + w / 2, ty + 29 + idx * 24, 18.5, sub_color, "middle", opacity=sub_op))
        if inline:
            body.append(
                f'<g class="flow-node" data-box="{box_id}" data-jump="{jump}" tabindex="0" role="button" '
                f'aria-label="Inspect {escape(title)}">' + "".join(parts) + "</g>"
            )
        else:
            body.extend(parts)

    # Flush margins (x=8..976, y=12..422) so boxes align cleanly with page text
    node("write", 0, 8, 12, 254, 132, "i write", ["Obsidian notes", "Notion tasks", "chats and sessions"])
    node("events", 1, 328, 12, 328, 102, "events", ["short lines, append-only", "never edited"])
    node("sync", 2, 328, 160, 328, 108, "sync four times a day", ["reads Notion and repos", "model drafts, script merges"])
    node("vault", 5, 328, 314, 328, 108, "vault", ["one private git repo", "plain markdown"], accent_fill=True)
    node("agents", 6, 722, 286, 254, 136, "agents and chats", ["Claude, Codex, Gemini", "local model, phone", "all read through MCP"])

    def add_edge(edge_id, shaft, head, label=None):
        if inline:
            lbl = f'<g class="edge-label">{label}</g>' if label else ""
            body.append(
                f'<g class="flow-edge" id="{edge_id}">'
                f'<g class="edge-base">{shaft}{head}</g>'
                f'<g class="edge-active" aria-hidden="true">'
                f'<g class="edge-shaft">{shaft}</g>'
                f'<g class="edge-head">{head}</g>'
                f"</g>{lbl}</g>"
            )
        else:
            body.append(shaft + head)
            if label:
                body.append(label)

    # Main flow arrows (strictly right and down)
    add_edge("edge-write-events", *s.arrow(270, 64, 318, 64, ink, split=True))
    add_edge("edge-events-sync", *s.arrow(492, 122, 492, 150, ink, split=True))
    add_edge("edge-sync-vault", *s.arrow(492, 276, 492, 304, ink, split=True))
    add_edge("edge-vault-agents", *s.arrow(664, 368, 712, 368, ink, split=True))

    # Quiet dashed branch: Notion and inbox enter at sync
    EXCALI.fits("Notion and inbox", 17.5, 220)
    add_edge(
        "edge-write-sync",
        *s.curved_arrow(135, 152, 135, 214, 318, 214, quiet, width=1.9, dash="8 8", split=True),
        label=EXCALI.text("Notion and inbox", 145, 242, 17.5, quiet, "middle"),
    )

    # Return loop: chats and coding sessions write new events back
    EXCALI.fits("chats also log events", 17.5, 220)
    add_edge(
        "edge-agents-events",
        *s.curved_arrow(849, 276, 849, 64, 666, 64, quiet, width=1.9, dash="8 8", split=True),
        label=EXCALI.text("chats also log events", 808, 44, 17.5, quiet, "middle"),
    )

    # Subtle note: private files stay out
    EXCALI.fits("private files stay out", 17.5, 240)
    body.append(EXCALI.text("private files stay out", 135, 388, 17.5, quiet, "middle"))

    if inline:
        return (
            f'<svg class="flow-svg" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" '
            f'role="img" aria-label="Hand-drawn interactive flow of the context hub: notes, tasks and chats become append-only events, a sync runs four times a day to update one private vault, and every agent and chat reads from it through MCP.">'
            f"<!-- text: Excalifont outlines, SIL Open Font License 1.1 -->"
            f"{''.join(body)}</svg>"
        )

    return svg(
        W,
        H,
        body,
        t.paper,
        "Hand-drawn flow of the context hub: notes, tasks and chats become append-only events, a sync runs four times a day to update one private vault, and every agent and chat reads from it through MCP.",
        "text: Excalifont outlines, SIL Open Font License 1.1",
    )


# ---------------------------------------------------------------- 2. Hero (1280x640, Geist + Excalifont)
def hero(t: Theme) -> str:
    """1280x640 README hero and social preview in light and dark."""
    W, H, L, R = 1280, 640, 96, 1184
    s = Sketch(seed=29)
    ink, quiet = t.ink, t.quiet
    body: list[str] = [
        GEIST.text("context hub", L, 98, 24, quiet),
        GEIST.text("can every ai chat", L, 188, 64, ink),
        GEIST.text("know what i know?", L, 264, 64, ink),
        GEIST.text("all about notes, agents and memory.", L, 322, 26, quiet),
    ]

    # Left: three inputs (Obsidian, Notion, chats)
    left_x, left_w, left_h = L, 198, 50
    left_items = [("Obsidian", 384), ("Notion", 456), ("chats", 528)]
    for label, y in left_items:
        body.append(s.box(left_x, y, left_w, left_h, ink, width=2.0))
        EXCALI.fits(label, 22, left_w - 20)
        body.append(EXCALI.text(label, left_x + left_w / 2, y + 32, 22, ink, "middle"))

    # Center: focal vault hub in the accent
    vx, vy, vw, vh = 456, 412, 344, 138
    body.append(soft_fill(t, vx + 2, vy + 2, vw - 4, vh - 4, rx=8))
    body.append(s.box(vx, vy, vw, vh, t.accent_line, width=2.4))
    EXCALI.fits("one private vault", 30, vw - 28)
    EXCALI.fits("synced four times a day", 19, vw - 28)
    body.append(EXCALI.text("one private vault", vx + vw / 2, vy + 62, 30, ink, "middle"))
    body.append(EXCALI.text("synced four times a day", vx + vw / 2, vy + 100, 19, ink, "middle", opacity=0.72))

    # Converging hand-drawn arrows: left -> vault
    left_targets = [vy + 34, vy + vh / 2, vy + vh - 34]
    for (_, y), ty in zip(left_items, left_targets):
        sy = y + left_h / 2
        cx = (left_x + left_w + vx) / 2
        body.append(s.curved_arrow(left_x + left_w + 10, sy, cx, (sy + ty) / 2, vx - 12, ty, ink, width=2.0))

    # Right: four agents and chats reading it
    right_x, right_w, right_h = 958, R - 958, 40
    right_items = [("Claude", 376), ("Codex", 432), ("Gemini", 488), ("local model", 544)]
    for label, y in right_items:
        body.append(s.box(right_x, y, right_w, right_h, ink, width=2.0))
        EXCALI.fits(label, 20.5, right_w - 20)
        body.append(EXCALI.text(label, right_x + right_w / 2, y + 27, 20.5, ink, "middle"))

    # Fanning hand-drawn arrows: vault -> right (accent in light, ink in dark)
    right_starts = [vy + 24, vy + 54, vy + 84, vy + 114]
    for (_, y), sy in zip(right_items, right_starts):
        ty = y + right_h / 2
        cx = (vx + vw + right_x) / 2
        body.append(s.curved_arrow(vx + vw + 10, sy, cx, (sy + ty) / 2, right_x - 12, ty, t.accent_line, width=2.0))

    return svg(
        W,
        H,
        body,
        t.paper,
        "context hub: can every ai chat know what i know? Obsidian, Notion and chats feed one private vault synced four times a day, and Claude, Codex, Gemini and a local model read it.",
        "text: Geist and Excalifont outlines, SIL Open Font License 1.1",
    )


# ---------------------------------------------------------------- 3. Inline supporting sketches for index.html
def ntfy_sketch() -> str:
    """Interactive left sketch under 'in daily life': 1 calm morning ntfy push -> interactive Notion Today page."""
    W, H = 560, 196
    s = Sketch(seed=41)
    ink, quiet, accent = "var(--ink)", "var(--quiet)", "var(--accent)"
    body: list[str] = [EXCALI.text("one calm morning push via ntfy", 6, 22, 18.5, quiet)]

    # Single calm briefing box (flush left x=6)
    px, py, pw, ph = 6, 38, 286, 150
    body.append(f'<rect x="{px + 2}" y="{py + 2}" width="{pw - 4}" height="{ph - 4}" rx="8" fill="{accent}" fill-opacity="var(--vault-fill)"/>')
    body.append(s.box(px, py, pw, ph, ink))
    EXCALI.fits("today’s focus", 22, pw - 24)
    body.append(EXCALI.text("today’s focus", px + 20, py + 38, 22, ink))
    EXCALI.fits("1 push, no alert flood", 17, pw - 24)
    body.append(EXCALI.text("1 push, no alert flood", px + 20, py + 68, 17, ink, opacity=0.76))

    # Interactive view chips: Today view vs collapsed Backlog
    body.append(
        f'<g class="sketch-btn active" data-ntfy="today" tabindex="0" role="button" aria-pressed="true" aria-label="Show Today view">'
        f'<rect class="chip-bg" x="{px + 20}" y="{py + 94}" width="106" height="36" rx="6"/>'
        f'<g class="chip-frame">{s.box(px + 20, py + 94, 106, 36, ink, width=1.8)}</g>'
        f'{EXCALI.text("today", px + 73, py + 118, 17, ink, "middle")}</g>'
    )
    body.append(
        f'<g class="sketch-btn" data-ntfy="backlog" tabindex="0" role="button" aria-pressed="false" aria-label="Show collapsed Backlog view">'
        f'<rect class="chip-bg" x="{px + 142}" y="{py + 94}" width="122" height="36" rx="6"/>'
        f'<g class="chip-frame">{s.box(px + 142, py + 94, 122, 36, ink, width=1.8)}</g>'
        f'{EXCALI.text("backlog", px + 203, py + 118, 17, ink, "middle")}</g>'
    )

    # Interactive arrow -> Notion Today page (flush right x=554)
    shaft, head = s.arrow(302, 113, 398, 113, ink, split=True)
    EXCALI.fits("1 tap", 15.5, 84)
    body.append(
        f'<g class="flow-edge active" id="ntfy-edge">'
        f'<g class="edge-base">{shaft}{head}</g>'
        f'<g class="edge-active" aria-hidden="true"><g class="edge-shaft">{shaft}</g><g class="edge-head">{head}</g></g>'
        f'<g class="edge-label">{EXCALI.text("1 tap", 350, 97, 15.5, quiet, "middle")}</g></g>'
    )
    body.append(
        f'<g class="ntfy-target">'
        f'<g class="node-frame">{s.box(406, 65, 148, 96, ink)}</g>'
        f'{EXCALI.text("Notion", 480, 106, 22, ink, "middle")}'
        f'<g class="ntfy-state" data-state="today">{EXCALI.text("live Today", 480, 136, 16.5, accent, "middle")}</g>'
        f'<g class="ntfy-state" data-state="backlog" style="opacity:0">{EXCALI.text("tucked away", 480, 136, 16.5, accent, "middle")}</g>'
        f"</g>"
    )

    return (
        f'<svg class="support-svg" id="ntfy-sketch" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" '
        f'role="img" aria-label="Interactive hand-drawn sketch: one calm morning ntfy push opens a Notion Today page with live Today tasks and a collapsed backlog.">'
        f"<!-- text: Excalifont outlines, SIL Open Font License 1.1 -->"
        f"{''.join(body)}</svg>"
    )


def models_sketch() -> str:
    """Interactive right sketch under 'in daily life': click either model to switch while the vault stays solid."""
    W, H = 560, 196
    s = Sketch(seed=47)
    ink, quiet, accent = "var(--ink)", "var(--quiet)", "var(--accent)"
    body: list[str] = [EXCALI.text("switch models, keep context", 6, 22, 18.5, quiet)]

    # Top row: Claude <-> Gemini / Codex (flush x=6..554)
    body.append(
        f'<g class="model-node active" data-model="claude" tabindex="0" role="button" aria-pressed="true" aria-label="Switch to Claude">'
        f'<rect class="node-bg" x="6" y="38" width="214" height="58" rx="6"/>'
        f'<g class="node-frame">{s.box(6, 38, 214, 58, ink, width=2.0)}</g>'
        f'{EXCALI.text("Claude", 113, 74, 21, ink, "middle")}</g>'
    )
    shaft_h, head_h = s.arrow(228, 67, 322, 67, quiet, width=1.9, dash="7 7", split=True)
    body.append(
        f'<g class="flow-edge" id="model-hop">'
        f'<g class="edge-base">{shaft_h}{head_h}</g>'
        f'<g class="edge-active" aria-hidden="true"><g class="edge-shaft">{shaft_h}</g><g class="edge-head">{head_h}</g></g>'
        f'<g class="edge-label">{EXCALI.text("limit hit", 275, 53, 15.5, quiet, "middle")}</g></g>'
    )
    body.append(
        f'<g class="model-node" data-model="next" tabindex="0" role="button" aria-pressed="false" aria-label="Switch to Gemini or Codex">'
        f'<rect class="node-bg" x="330" y="38" width="224" height="58" rx="6"/>'
        f'<g class="node-frame">{s.box(330, 38, 224, 58, ink, width=2.0)}</g>'
        f'{EXCALI.text("Gemini / Codex", 442, 74, 20.5, ink, "middle")}</g>'
    )

    # Shared foundation below (flush x=6..554)
    fx, fy, fw, fh = 6, 126, 548, 62
    body.append(f'<rect x="{fx + 2}" y="{fy + 2}" width="{fw - 4}" height="{fh - 4}" rx="6" fill="{accent}" fill-opacity="var(--vault-fill)"/>')
    body.append(s.box(fx, fy, fw, fh, ink))
    EXCALI.fits("same vault, rules and skills", 21.5, fw - 24)
    body.append(EXCALI.text("same vault, rules and skills", fx + fw / 2, fy + 38, 21.5, ink, "middle"))

    # Two arrows up from shared foundation into both models
    s1, h1 = s.arrow(113, 122, 113, 102, ink, width=1.9, split=True)
    s2, h2 = s.arrow(442, 122, 442, 102, ink, width=1.9, split=True)
    body.append(
        f'<g class="flow-edge active" id="model-edge-claude">'
        f'<g class="edge-base">{s1}{h1}</g>'
        f'<g class="edge-active" aria-hidden="true"><g class="edge-shaft">{s1}</g><g class="edge-head">{h1}</g></g></g>'
    )
    body.append(
        f'<g class="flow-edge" id="model-edge-next">'
        f'<g class="edge-base">{s2}{h2}</g>'
        f'<g class="edge-active" aria-hidden="true"><g class="edge-shaft">{s2}</g><g class="edge-head">{h2}</g></g></g>'
    )

    return (
        f'<svg class="support-svg" id="models-sketch" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" '
        f'role="img" aria-label="Interactive hand-drawn sketch: switch between Claude and Gemini or Codex while keeping the same vault, rules and skills.">'
        f"<!-- text: Excalifont outlines, SIL Open Font License 1.1 -->"
        f"{''.join(body)}</svg>"
    )


def gate_sketch() -> str:
    """Interactive full-width landing gate sketch under 'rules it runs on': click pass or fail outcome."""
    W, H = 1160, 178
    s = Sketch(seed=53)
    ink, quiet, accent = "var(--ink)", "var(--quiet)", "var(--accent)"
    body: list[str] = []

    # 1. Model drafts on branch (flush left x=6)
    body.append(s.box(6, 36, 268, 106, ink))
    EXCALI.fits("model drafts", 23, 240)
    body.append(EXCALI.text("model drafts", 140, 80, 23, ink, "middle"))
    body.append(EXCALI.text("separate branch", 140, 110, 17.5, quiet, "middle"))
    body.append(s.arrow(284, 89, 366, 89, ink))

    # 2. Deterministic script gate (centered, accent fill)
    gx, gy, gw, gh = 376, 16, 408, 146
    body.append(f'<rect x="{gx + 2}" y="{gy + 2}" width="{gw - 4}" height="{gh - 4}" rx="6" fill="{accent}" fill-opacity="var(--vault-fill)"/>')
    body.append(s.box(gx, gy, gw, gh, ink))
    EXCALI.fits("script gate decides", 24, gw - 24)
    body.append(EXCALI.text("script gate decides", gx + gw / 2, gy + 42, 24, ink, "middle"))
    body.append(EXCALI.text("secrets and privacy filters", gx + gw / 2, gy + 74, 17.5, ink, "middle", opacity=0.76))
    body.append(EXCALI.text("numbers match sources", gx + gw / 2, gy + 100, 17.5, ink, "middle", opacity=0.76))
    body.append(EXCALI.text("links and protected notes", gx + gw / 2, gy + 126, 17.5, ink, "middle", opacity=0.76))

    # 3a. Pass -> squash to main (flush right x=1154)
    sp, hp = s.arrow(794, 56, 892, 42, ink, split=True)
    body.append(
        f'<g class="flow-edge active" data-gate-edge="pass">'
        f'<g class="edge-base">{sp}{hp}</g>'
        f'<g class="edge-active" aria-hidden="true"><g class="edge-shaft">{sp}</g><g class="edge-head">{hp}</g></g>'
        f'<g class="edge-label">{EXCALI.text("pass", 842, 34, 16, quiet, "middle")}</g></g>'
    )
    body.append(
        f'<g class="gate-out active" data-gate="pass" tabindex="0" role="button" aria-pressed="true" aria-label="Show pass path: squash onto main">'
        f'<rect class="node-bg" x="902" y="8" width="252" height="66" rx="6"/>'
        f'<g class="node-frame">{s.box(902, 8, 252, 66, ink)}</g>'
        f'{EXCALI.text("squash onto main", 1028, 48, 20.5, ink, "middle")}</g>'
    )

    # 3b. Fail -> revert and hold (flush right x=1154)
    sf, hf = s.arrow(794, 122, 892, 136, quiet, width=1.9, dash="7 7", split=True)
    body.append(
        f'<g class="flow-edge" data-gate-edge="fail">'
        f'<g class="edge-base">{sf}{hf}</g>'
        f'<g class="edge-active" aria-hidden="true"><g class="edge-shaft">{sf}</g><g class="edge-head">{hf}</g></g>'
        f'<g class="edge-label">{EXCALI.text("fail", 842, 156, 16, quiet, "middle")}</g></g>'
    )
    body.append(
        f'<g class="gate-out" data-gate="fail" tabindex="0" role="button" aria-pressed="false" aria-label="Show fail path: revert and hold">'
        f'<rect class="node-bg" x="902" y="104" width="252" height="66" rx="6"/>'
        f'<g class="node-frame">{s.box(902, 104, 252, 66, quiet, width=1.9, dash="7 7")}</g>'
        f'{EXCALI.text("revert and hold", 1028, 144, 20.5, quiet, "middle")}</g>'
    )

    return (
        f'<svg class="support-svg gate-desktop" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" '
        f'role="img" aria-label="Interactive hand-drawn gate flow: click squash onto main or revert and hold to see both outcomes of the script gate.">'
        f"<!-- text: Excalifont outlines, SIL Open Font License 1.1 -->"
        f"{''.join(body)}</svg>"
    )


def gate_mobile_sketch() -> str:
    """Compact vertical hand-drawn landing gate for phones (<= 640 px), fully legible at 390 px."""
    W, H = 380, 412
    s = Sketch(seed=59)
    ink, quiet, accent = "var(--ink)", "var(--quiet)", "var(--accent)"
    body: list[str] = []

    # 1. Model drafts
    body.append(s.box(24, 10, 332, 74, ink))
    body.append(EXCALI.text("model drafts", 190, 44, 22, ink, "middle"))
    body.append(EXCALI.text("separate branch", 190, 70, 16.5, quiet, "middle"))
    body.append(s.arrow(190, 90, 190, 118, ink))

    # 2. Script gate decides (accent fill)
    gx, gy, gw, gh = 10, 126, 360, 142
    body.append(f'<rect x="{gx + 2}" y="{gy + 2}" width="{gw - 4}" height="{gh - 4}" rx="6" fill="{accent}" fill-opacity="var(--vault-fill)"/>')
    body.append(s.box(gx, gy, gw, gh, ink))
    body.append(EXCALI.text("script gate decides", 190, gy + 38, 22.5, ink, "middle"))
    body.append(EXCALI.text("secrets and privacy filters", 190, gy + 70, 17, ink, "middle", opacity=0.78))
    body.append(EXCALI.text("numbers match sources", 190, gy + 96, 17, ink, "middle", opacity=0.78))
    body.append(EXCALI.text("links and protected notes", 190, gy + 122, 17, ink, "middle", opacity=0.78))

    # 3. Pass / Fail side by side at bottom
    sp, hp = s.arrow(102, 274, 102, 322, ink, split=True)
    body.append(
        f'<g class="flow-edge active" data-gate-edge="pass">'
        f'<g class="edge-base">{sp}{hp}</g>'
        f'<g class="edge-active" aria-hidden="true"><g class="edge-shaft">{sp}</g><g class="edge-head">{hp}</g></g>'
        f'<g class="edge-label">{EXCALI.text("pass", 74, 304, 15.5, quiet, "end")}</g></g>'
    )
    sf, hf = s.arrow(278, 274, 278, 322, quiet, width=1.9, dash="7 7", split=True)
    body.append(
        f'<g class="flow-edge" data-gate-edge="fail">'
        f'<g class="edge-base">{sf}{hf}</g>'
        f'<g class="edge-active" aria-hidden="true"><g class="edge-shaft">{sf}</g><g class="edge-head">{hf}</g></g>'
        f'<g class="edge-label">{EXCALI.text("fail", 306, 304, 15.5, quiet, "start")}</g></g>'
    )

    body.append(
        f'<g class="gate-out active" data-gate="pass" tabindex="0" role="button" aria-pressed="true" aria-label="Show pass path">'
        f'<rect class="node-bg" x="10" y="330" width="172" height="72" rx="6"/>'
        f'<g class="node-frame">{s.box(10, 330, 172, 72, ink)}</g>'
        f'{EXCALI.text("squash", 96, 362, 18.5, ink, "middle")}'
        f'{EXCALI.text("onto main", 96, 386, 17, quiet, "middle")}</g>'
    )
    body.append(
        f'<g class="gate-out" data-gate="fail" tabindex="0" role="button" aria-pressed="false" aria-label="Show fail path">'
        f'<rect class="node-bg" x="198" y="330" width="172" height="72" rx="6"/>'
        f'<g class="node-frame">{s.box(198, 330, 172, 72, quiet, width=1.9, dash="7 7")}</g>'
        f'{EXCALI.text("revert", 284, 362, 18.5, quiet, "middle")}'
        f'{EXCALI.text("and hold", 284, 386, 17, quiet, "middle")}</g>'
    )

    return (
        f'<svg class="support-svg gate-mobile" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" '
        f'role="img" aria-label="Mobile hand-drawn gate flow: model drafts on a branch, script gate checks it, then either squashes onto main or reverts and holds.">'
        f"<!-- text: Excalifont outlines, SIL Open Font License 1.1 -->"
        f"{''.join(body)}</svg>"
    )


def calm_day_sketch() -> str:
    """Horizontal full-width Excalifont timeline of one calm day (no clock times)."""
    W, H = 1160, 148
    s = Sketch(seed=67)
    ink, quiet, accent = "var(--ink)", "var(--quiet)", "var(--accent)"
    body: list[str] = []

    stages = [
        ("morning", "one ntfy preview", "only what is due", True),
        ("during the day", "switch models freely", "context stays put", False),
        ("evening", "stays silent", "if nothing is open", False),
        ("overnight", "vault stays tidy", "in the background", False),
    ]
    bw, bh, gap = 248, 124, 52
    y = 12
    for i, (title, l1, l2, fill_accent) in enumerate(stages):
        x = 6 + i * (bw + gap)
        if fill_accent:
            body.append(f'<rect x="{x + 2}" y="{y + 2}" width="{bw - 4}" height="{bh - 4}" rx="6" fill="{accent}" fill-opacity="var(--vault-fill)"/>')
        body.append(s.box(x, y, bw, bh, ink))
        EXCALI.fits(title, 22, bw - 24)
        EXCALI.fits(l1, 17, bw - 24)
        EXCALI.fits(l2, 17, bw - 24)
        sub_c = ink if fill_accent else quiet
        sub_op = 0.78 if fill_accent else None
        body.append(EXCALI.text(title, x + bw / 2, y + 38, 22, ink, "middle"))
        body.append(EXCALI.text(l1, x + bw / 2, y + 72, 17, sub_c, "middle", opacity=sub_op))
        body.append(EXCALI.text(l2, x + bw / 2, y + 98, 17, sub_c, "middle", opacity=sub_op))
        if i < len(stages) - 1:
            ax1 = x + bw + 8
            ax2 = x + bw + gap - 8
            body.append(s.arrow(ax1, y + bh / 2, ax2, y + bh / 2, quiet, width=1.9))

    return (
        f'<svg class="support-svg day-desktop" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" '
        f'role="img" aria-label="Hand-drawn timeline of one calm day: morning ntfy preview of only what is due, switching models freely during the day, silent evenings when nothing is open, and overnight vault upkeep in the background.">'
        f"<!-- text: Excalifont outlines, SIL Open Font License 1.1 -->"
        f"{''.join(body)}</svg>"
    )


def calm_day_mobile_sketch() -> str:
    """Compact vertical Excalifont timeline of one calm day for phones (<= 640 px)."""
    W, H = 380, 396
    s = Sketch(seed=71)
    ink, quiet, accent = "var(--ink)", "var(--quiet)", "var(--accent)"
    body: list[str] = []

    stages = [
        ("morning", "one ntfy preview, only what is due", True),
        ("during the day", "switch models freely, context stays put", False),
        ("evening", "stays silent if nothing is open", False),
        ("overnight", "vault stays tidy in the background", False),
    ]
    bw, bh, gap = 360, 74, 26
    x = 10
    for i, (title, sub, fill_accent) in enumerate(stages):
        y = 10 + i * (bh + gap)
        if fill_accent:
            body.append(f'<rect x="{x + 2}" y="{y + 2}" width="{bw - 4}" height="{bh - 4}" rx="6" fill="{accent}" fill-opacity="var(--vault-fill)"/>')
        body.append(s.box(x, y, bw, bh, ink))
        EXCALI.fits(title, 21, bw - 24)
        EXCALI.fits(sub, 16, bw - 24)
        sub_c = ink if fill_accent else quiet
        sub_op = 0.78 if fill_accent else None
        body.append(EXCALI.text(title, x + bw / 2, y + 32, 21, ink, "middle"))
        body.append(EXCALI.text(sub, x + bw / 2, y + 58, 16, sub_c, "middle", opacity=sub_op))
        if i < len(stages) - 1:
            body.append(s.arrow(x + bw / 2, y + bh + 4, x + bw / 2, y + bh + gap - 4, quiet, width=1.9))

    return (
        f'<svg class="support-svg day-mobile" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" '
        f'role="img" aria-label="Vertical hand-drawn timeline of one calm day: morning ntfy preview, switching models freely during the day, silent evenings when nothing is open, and overnight vault upkeep.">'
        f"<!-- text: Excalifont outlines, SIL Open Font License 1.1 -->"
        f"{''.join(body)}</svg>"
    )


def roles_sketch() -> str:
    """Interactive hand-drawn roster: 5 specialized roles feeding into the central vault."""
    W, H = 680, 398
    s = Sketch(seed=73)
    ink, quiet, accent = "var(--ink)", "var(--quiet)", "var(--accent)"
    body: list[str] = []

    roles = [
        ("chief", "chief of staff", "plain script, zero LLM", 12, 141),
        ("librarian", "librarian", "cloud model + script gate", 90, 170),
        ("bridge", "local privacy bridge", "on-device model, Mac only", 168, 199),
        ("scout", "portfolio scout", "script drift + weekly brief", 246, 228),
        ("coach", "study coach", "on-demand skill, review-gated", 324, 257),
    ]

    rx, rw, rh = 6, 354, 62
    vx, vy, vw, vh = 486, 125, 188, 148

    # Central vault hub on the right (flush right x=674)
    body.append(
        f'<rect x="{vx + 2}" y="{vy + 2}" width="{vw - 4}" height="{vh - 4}" rx="8" '
        f'fill="{accent}" fill-opacity="var(--vault-fill)"/>'
    )
    body.append(s.box(vx, vy, vw, vh, ink))
    EXCALI.fits("vault", 25, vw - 24)
    body.append(EXCALI.text("vault", vx + vw / 2, vy + 52, 25, ink, "middle"))
    EXCALI.fits("plain markdown", 17, vw - 24)
    body.append(EXCALI.text("plain markdown", vx + vw / 2, vy + 86, 17, ink, "middle", opacity=0.76))
    EXCALI.fits("one source of truth", 16, vw - 20)
    body.append(EXCALI.text("one source of truth", vx + vw / 2, vy + 112, 16, quiet, "middle"))

    # Five clickable hand-drawn role nodes + animated hand-drawn curved arrows
    for idx, (rid, title, sub, y, ty) in enumerate(roles):
        active = " active" if idx == 0 else ""
        pressed = "true" if idx == 0 else "false"
        cy = y + rh / 2
        cx = (rx + rw + vx) / 2
        shaft, head = s.curved_arrow(rx + rw + 10, cy, cx, (cy + ty) / 2, vx - 12, ty, quiet, width=2.0, split=True)
        body.append(
            f'<g class="flow-edge{active}" data-role-edge="{rid}">'
            f'<g class="edge-base">{shaft}{head}</g>'
            f'<g class="edge-active" aria-hidden="true"><g class="edge-shaft">{shaft}</g><g class="edge-head">{head}</g></g></g>'
        )
        EXCALI.fits(title, 20.5, rw - 28)
        EXCALI.fits(sub, 15.5, rw - 28)
        body.append(
            f'<g class="role-node{active}" data-role="{rid}" tabindex="0" role="tab" '
            f'aria-selected="{pressed}" aria-label="Inspect {title}">'
            f'<rect class="node-bg" x="{rx}" y="{y}" width="{rw}" height="{rh}" rx="7"/>'
            f'<g class="node-frame">{s.box(rx, y, rw, rh, ink, width=2.0)}</g>'
            f'{EXCALI.text(title, rx + 20, y + 30, 20.5, ink)}'
            f'{EXCALI.text(sub, rx + 20, y + 51, 15.5, quiet)}</g>'
        )

    return (
        f'<svg class="support-svg" id="roles-sketch" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" '
        f'role="tablist" aria-label="Five specialized roles around the vault. Select any role to read its responsibilities.">'
        f"<!-- text: Excalifont outlines, SIL Open Font License 1.1 -->"
        f"{''.join(body)}</svg>"
    )


def _rotated_rect(cx, cy, w, h, deg):
    rad = math.radians(deg)
    ca, sa = math.cos(rad), math.sin(rad)
    hw, hh = w / 2, h / 2
    return [
        (cx + dx * ca - dy * sa, cy + dx * sa + dy * ca)
        for dx, dy in ((-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh))
    ]


def role_vignettes() -> str:
    """Five minimal hand-drawn visual metaphors (one per role) displayed inside the role dossier."""
    W, H = 420, 116
    ink, quiet, accent = "var(--ink)", "var(--quiet)", "var(--accent)"
    svgs: list[str] = []

    # 1. Chief of Staff: calm bell (1 ripple) -> open Today checklist page + collapsed backlog
    s = Sketch(seed=81)
    b = []
    # Bell dome & rim
    b.append(s.circle(52, 24, 4.2, ink, width=1.7, rough=0.4))
    b.append(s.curve(52, 28, 35, 34, 30, 68, ink, width=2.0, rough=0.9))
    b.append(s.curve(52, 28, 69, 34, 74, 68, ink, width=2.0, rough=0.9))
    b.append(s.line(25, 68, 79, 68, ink, width=2.1, rough=0.8))
    b.append(s.circle(52, 74, 4.5, accent, width=1.7, rough=0.4, fill=accent, fill_opacity=0.22))
    # One calm ripple arc
    b.append(s.curve(82, 40, 92, 52, 82, 64, accent, width=1.9, rough=0.6))
    b.append(EXCALI.text("1 push", 52, 102, 14, quiet, "middle"))
    # Flow arrow
    b.append(s.curved_arrow(102, 52, 130, 44, 158, 52, quiet, width=1.8))
    # Open Today page
    b.append(s.poly([(172, 10), (398, 10), (398, 104), (172, 104)], ink, width=1.9, rough=1.0))
    b.append(f'<rect x="184" y="20" width="202" height="16" rx="3" fill="{accent}" fill-opacity="var(--vault-fill)"/>')
    b.append(s.line(192, 28, 286, 28, accent, width=2.0, rough=0.6))
    # Row 1 checked
    b.append(s.poly([(186, 44), (196, 44), (196, 54), (186, 54)], accent, width=1.6, rough=0.4))
    b.append(s.poly([(188, 49), (191, 52), (197, 45)], accent, width=1.8, rough=0.3, closed=False))
    b.append(s.line(206, 49, 348, 49, ink, width=1.8, rough=0.7))
    # Row 2 open
    b.append(s.poly([(186, 62), (196, 62), (196, 72), (186, 72)], quiet, width=1.6, rough=0.4))
    b.append(s.line(206, 67, 322, 67, quiet, width=1.8, rough=0.7))
    # Collapsed backlog triangle + label
    b.append(s.poly([(187, 84), (195, 88.5), (187, 93)], quiet, width=1.5, rough=0.3))
    b.append(EXCALI.text("backlog collapsed", 204, 93, 13.5, quiet))
    svgs.append(
        f'<svg class="role-vignette active" data-vignette="chief" xmlns="http://www.w3.org/2000/svg" '
        f'viewBox="0 0 {W} {H}" role="img" aria-label="Hand-drawn sketch of one calm bell push opening a single Today checklist page with a collapsed backlog.">'
        f"{''.join(b)}</svg>"
    )

    # 2. Librarian: tilted loose slips -> gate arch -> one living markdown page
    s = Sketch(seed=83)
    b = []
    for cx, cy, deg in ((36, 28, -9), (60, 56, 7), (34, 80, -5)):
        pts = _rotated_rect(cx, cy, 38, 24, deg)
        b.append(s.poly(pts, quiet, width=1.7, rough=0.6))
        b.append(s.line(cx - 10, cy - 3, cx + 10, cy - 3, quiet, width=1.3, rough=0.4))
        b.append(s.line(cx - 10, cy + 4, cx + 6, cy + 4, quiet, width=1.3, rough=0.4))
    b.append(EXCALI.text("events", 48, 108, 13.5, quiet, "middle"))
    # Converging flow into small gate arch
    b.append(s.curve(68, 30, 114, 34, 146, 52, quiet, width=1.6, rough=0.7))
    b.append(s.curve(84, 56, 116, 56, 146, 56, quiet, width=1.6, rough=0.7))
    b.append(s.curve(66, 80, 114, 78, 146, 60, quiet, width=1.6, rough=0.7))
    # Gate arch + checkmark
    b.append(s.curve(156, 78, 156, 30, 178, 30, accent, width=2.0, rough=0.6))
    b.append(s.curve(178, 30, 200, 30, 200, 78, accent, width=2.0, rough=0.6))
    b.append(s.line(152, 78, 204, 78, accent, width=1.8, rough=0.6))
    b.append(s.poly([(170, 56), (176, 62), (187, 48)], accent, width=2.1, rough=0.4, closed=False))
    b.append(EXCALI.text("gate", 178, 100, 13.5, accent, "middle"))
    b.append(s.arrow(208, 55, 240, 55, accent, width=1.9))
    # Living page on right
    b.append(s.poly([(250, 10), (404, 10), (404, 104), (250, 104)], ink, width=1.9, rough=1.0))
    b.append(f'<rect x="260" y="20" width="134" height="24" rx="4" fill="{accent}" fill-opacity="var(--vault-fill)"/>')
    b.append(s.poly([(260, 20), (394, 20), (394, 44), (260, 44)], accent, width=1.6, rough=0.5))
    b.append(EXCALI.text("1 live block", 327, 36, 13.5, accent, "middle"))
    b.append(s.line(264, 60, 384, 60, quiet, width=1.7, rough=0.7))
    b.append(s.line(264, 74, 362, 74, quiet, width=1.7, rough=0.7))
    b.append(s.line(264, 88, 340, 88, quiet, width=1.7, rough=0.7))
    svgs.append(
        f'<svg class="role-vignette" data-vignette="librarian" xmlns="http://www.w3.org/2000/svg" '
        f'viewBox="0 0 {W} {H}" role="img" aria-label="Hand-drawn sketch of loose event slips passing a checked gate arch into one living project note.">'
        f"{''.join(b)}</svg>"
    )

    # 3. Local Privacy Bridge: Mac laptop + padlock + dashed privacy wall -> scrubbed bullets
    s = Sketch(seed=89)
    b = []
    # Laptop screen + soft tint
    b.append(f'<rect x="34" y="12" width="144" height="72" rx="4" fill="{accent}" fill-opacity="var(--vault-fill)"/>')
    b.append(s.poly([(34, 12), (178, 12), (178, 84), (34, 84)], ink, width=2.0, rough=0.9))
    # Laptop angled base
    b.append(s.poly([(16, 94), (34, 84), (178, 84), (196, 94)], ink, width=2.0, rough=0.9))
    # Tiny journal + code mark inside screen
    b.append(s.poly([(50, 24), (78, 24), (78, 56), (50, 56)], ink, width=1.5, rough=0.5))
    b.append(s.line(56, 34, 72, 34, quiet, width=1.3, rough=0.4))
    b.append(s.line(56, 44, 68, 44, quiet, width=1.3, rough=0.4))
    b.append(s.poly([(124, 32), (114, 40), (124, 48)], ink, width=1.6, rough=0.4, closed=False))
    b.append(s.line(134, 49, 140, 31, ink, width=1.5, rough=0.4))
    b.append(s.poly([(148, 32), (158, 40), (148, 48)], ink, width=1.6, rough=0.4, closed=False))
    b.append(EXCALI.text("Ollama on demand", 106, 74, 13, accent, "middle"))
    b.append(EXCALI.text("Mac only", 106, 111, 13.5, quiet, "middle"))
    # Padlock on Mac side of wall
    b.append(s.curve(202, 74, 202, 62, 210, 62, ink, width=1.6, rough=0.4))
    b.append(s.curve(210, 62, 218, 62, 218, 74, ink, width=1.6, rough=0.4))
    b.append(s.poly([(198, 74), (222, 74), (222, 92), (198, 92)], ink, width=1.6, rough=0.5))
    # Dashed privacy wall
    b.append(s.line(238, 8, 238, 108, ink, width=1.9, rough=0.7, dash="6 6"))
    # Clean scrubbed arrow crossing wall
    b.append(s.arrow(194, 44, 286, 44, accent, width=2.0))
    # Scrubbed lines on cloud side
    for yy, endx in ((32, 396), (48, 382), (64, 366)):
        b.append(s.circle(300, yy, 2.8, accent, width=1.5, rough=0.3, fill=accent, fill_opacity=0.35))
        b.append(s.line(312, yy, endx, yy, quiet, width=1.8, rough=0.6))
    b.append(EXCALI.text("scrubbed only", 348, 92, 13.5, accent, "middle"))
    svgs.append(
        f'<svg class="role-vignette" data-vignette="bridge" xmlns="http://www.w3.org/2000/svg" '
        f'viewBox="0 0 {W} {H}" role="img" aria-label="Hand-drawn sketch of a Mac laptop running Ollama on demand behind a dashed privacy wall with only scrubbed lines crossing.">'
        f"{''.join(b)}</svg>"
    )

    # 4. Portfolio Scout: diverging git commit tracks (private ahead) -> 3 hand-drawn idea sparks
    s = Sketch(seed=97)
    b = []
    # Public branch track
    b.append(s.line(20, 76, 152, 76, quiet, width=1.9, rough=0.8))
    for cx in (36, 82, 128):
        b.append(s.circle(cx, 76, 6.2, ink, width=1.8, rough=0.4, fill="var(--paper)", fill_opacity=1.0))
    b.append(EXCALI.text("public", 82, 102, 13.5, quiet, "middle"))
    # Forking private branch pulling ahead
    b.append(s.curve(128, 70, 140, 36, 162, 36, accent, width=2.0, rough=0.7))
    b.append(s.line(162, 36, 240, 36, accent, width=2.0, rough=0.7))
    for cx in (166, 198, 230):
        b.append(s.circle(cx, 36, 6.2, accent, width=1.9, rough=0.4, fill=accent, fill_opacity=0.25))
    b.append(EXCALI.text("private ahead", 192, 18, 13.5, accent, "middle"))
    # Gentle arrow to 3 sparks
    b.append(s.curved_arrow(244, 52, 266, 56, 286, 56, quiet, width=1.7))
    for cy, lbl in ((26, "personal itch"), (58, "portfolio gap"), (90, "tech trend")):
        b.append(s.spark(302, cy, 6.5, accent, width=1.7))
        b.append(EXCALI.text(lbl, 318, cy + 5, 13.5, ink))
    svgs.append(
        f'<svg class="role-vignette" data-vignette="scout" xmlns="http://www.w3.org/2000/svg" '
        f'viewBox="0 0 {W} {H}" role="img" aria-label="Hand-drawn sketch of a private git branch ahead of a public branch feeding three weekend project idea sparks.">'
        f"{''.join(b)}</svg>"
    )

    # 5. Study Coach: open book <-> review seal <-> skewed stack of flashcards
    s = Sketch(seed=101)
    b = []
    # Open book (left and right curved pages)
    b.append(s.line(74, 24, 74, 82, ink, width=1.9, rough=0.5))
    b.append(s.curve(20, 20, 48, 16, 74, 24, ink, width=1.9, rough=0.7))
    b.append(s.curve(20, 78, 48, 74, 74, 82, ink, width=1.9, rough=0.7))
    b.append(s.line(20, 20, 20, 78, ink, width=1.9, rough=0.7))
    b.append(s.curve(74, 24, 100, 16, 128, 20, ink, width=1.9, rough=0.7))
    b.append(s.curve(74, 82, 100, 74, 128, 78, ink, width=1.9, rough=0.7))
    b.append(s.line(128, 20, 128, 78, ink, width=1.9, rough=0.7))
    for yy in (38, 52, 64):
        b.append(s.line(30, yy, 64, yy + 2, quiet, width=1.4, rough=0.5))
        b.append(s.line(84, yy + 2, 118, yy, quiet, width=1.4, rough=0.5))
    b.append(EXCALI.text("study notes", 74, 104, 13.5, quiet, "middle"))
    # Bidirectional arcs + central review seal
    b.append(s.curved_arrow(144, 34, 204, 18, 264, 34, quiet, width=1.7))
    b.append(s.curved_arrow(264, 72, 204, 88, 144, 72, quiet, width=1.7))
    b.append(s.circle(204, 53, 13.5, accent, width=1.9, rough=0.5, fill=accent, fill_opacity=0.16))
    b.append(s.poly([(197, 53), (202, 58), (212, 47)], accent, width=2.0, rough=0.4, closed=False))
    b.append(EXCALI.text("review", 204, 104, 13.5, accent, "middle"))
    # Stacked tilted flashcards
    b.append(s.poly(_rotated_rect(344, 52, 98, 58, 6), quiet, width=1.5, rough=0.7))
    b.append(s.poly(_rotated_rect(340, 52, 98, 58, -4), quiet, width=1.6, rough=0.7))
    b.append(f'<rect x="288" y="22" width="98" height="58" rx="5" fill="{accent}" fill-opacity="var(--vault-fill)"/>')
    b.append(s.poly([(288, 22), (386, 22), (386, 80), (288, 80)], ink, width=2.0, rough=0.8))
    b.append(EXCALI.text("?", 337, 61, 28, accent, "middle"))
    b.append(EXCALI.text("quiz cards", 338, 104, 13.5, quiet, "middle"))
    svgs.append(
        f'<svg class="role-vignette" data-vignette="coach" xmlns="http://www.w3.org/2000/svg" '
        f'viewBox="0 0 {W} {H}" role="img" aria-label="Hand-drawn sketch of an open study notebook bridged to a stack of quiz flashcards through a review seal.">'
        f"{''.join(b)}</svg>"
    )

    return "\n        ".join(svgs)


def inject_inline_svgs() -> None:
    index_path = ROOT / "index.html"
    if not index_path.exists():
        return
    html = index_path.read_text(encoding="utf-8")
    replacements = [
        ("flow-svg", flow(THEMES[0], inline=True)),
        ("roles-svg", roles_sketch()),
        ("role-vignettes", role_vignettes()),
        ("ntfy-svg", ntfy_sketch()),
        ("models-svg", models_sketch()),
        ("gate-svg", gate_sketch()),
        ("gate-mobile-svg", gate_mobile_sketch()),
        ("day-svg", calm_day_sketch()),
        ("day-mobile-svg", calm_day_mobile_sketch()),
    ]
    for name, content in replacements:
        start_marker = f"<!-- {name}:start -->"
        end_marker = f"<!-- {name}:end -->"
        if start_marker in html and end_marker in html:
            before = html.split(start_marker, 1)[0]
            after = html.split(end_marker, 1)[1]
            html = f"{before}{start_marker}\n        {content}\n        {end_marker}{after}"
            print(f"updated {name} in {index_path.relative_to(ROOT)} ({len(content) // 1024} KB)")
    index_path.write_text(html, encoding="utf-8")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for t in THEMES:
        for stem, fn in (("flow", flow), ("hero", hero)):
            path = OUT / f"{stem}-{t.name}.svg"
            path.write_text(fn(t), encoding="utf-8")
            print(f"wrote {path.relative_to(ROOT)} ({path.stat().st_size // 1024} KB)")
    inject_inline_svgs()


if __name__ == "__main__":
    main()
