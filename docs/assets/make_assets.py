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
    node("write", 0, 8, 12, 254, 132, "i write", ["Obsidian notes", "tasks in my app", "chats and sessions"])
    node("events", 1, 328, 12, 328, 102, "events", ["short lines, append-only", "never edited"])
    node("sync", 2, 328, 160, 328, 108, "sync four times a day", ["reads the app and repos", "model drafts, script merges"])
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

    # Quiet dashed branch: the app and inbox enter at sync
    EXCALI.fits("the app and inbox", 17.5, 220)
    add_edge(
        "edge-write-sync",
        *s.curved_arrow(135, 152, 135, 214, 318, 214, quiet, width=1.9, dash="8 8", split=True),
        label=EXCALI.text("the app and inbox", 145, 242, 17.5, quiet, "middle"),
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

    # Left: three inputs (Obsidian, my app, chats)
    left_x, left_w, left_h = L, 198, 50
    left_items = [("Obsidian", 384), ("my app", 456), ("chats", 528)]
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
        "context hub: can every ai chat know what i know? Obsidian, my own app and chats feed one private vault synced four times a day, and Claude, Codex, Gemini and a local model read it.",
        "text: Geist and Excalifont outlines, SIL Open Font License 1.1",
    )


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for t in THEMES:
        for stem, fn in (("flow", flow), ("hero", hero)):
            path = OUT / f"{stem}-{t.name}.svg"
            path.write_text(fn(t), encoding="utf-8")
            print(f"wrote {path.relative_to(ROOT)} ({path.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
