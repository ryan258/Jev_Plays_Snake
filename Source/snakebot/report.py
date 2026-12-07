"""The best-game picture: saves the best game's final screen as a web page, terminal file,
and optional Impressionist monitor wallpaper (.svg + PNG-exporting .html)."""

import hashlib
import html
import json
import math
import random
import re
from pathlib import Path

from .config import DEFAULT_WALLPAPER_STYLE, WALLPAPER_STYLES
from .screen import SGR, new_style, read_screen, sgr_style

# Colours for the web page copy (close to a typical dark terminal).
HTML_COLOURS = ["#000000", "#cc0000", "#4e9a06", "#c4a000", "#3465a4", "#75507b", "#06989a", "#d3d7cf",
                "#555753", "#ef2929", "#8ae234", "#fce94f", "#729fcf", "#ad7fa8", "#34e2e2", "#eeeeec"]

HTML_FG, HTML_BG = "#d3d7cf", "#1e1e1e"


def screen_to_html(text, title, caption):
    """Turn a captured screen (text with colour codes) into a web page you can open in a browser."""
    st = new_style()
    out = []
    for line in text.split("\n"):
        pos = 0
        for m in SGR.finditer(line + "\x1b[m"):
            chunk = line[pos:m.start()]
            if chunk:  # wrap this stretch of text in a <span> with the right colours
                fg = HTML_COLOURS[st["fg"]] if st["fg"] is not None else HTML_FG
                bg = HTML_COLOURS[st["bg"]] if st["bg"] is not None else None
                if st["rev"]:  # "reverse video" swaps text and background colours
                    fg, bg = bg or HTML_BG, fg
                css = [f"color:{fg}"]
                if bg:
                    css.append(f"background:{bg}")
                if st["bold"]:
                    css.append("font-weight:bold")
                if st["dim"]:
                    css.append("opacity:0.6")
                out.append(f'<span style="{";".join(css)}">{html.escape(chunk)}</span>')
            pos = m.end()
            st = sgr_style(m.group(1), st)
        out.append("\n")
    return (f"<!DOCTYPE html>\n<html><head><meta charset=\"utf-8\">"
            f"<title>{html.escape(title)}</title>\n<style>\n"
            f"body {{ background:{HTML_BG}; color:{HTML_FG}; font-family:sans-serif; margin:2em; }}\n"
            f"h1 {{ font-size:1.2em; margin:0 0 .3em; }}\n"
            f"p {{ margin:0 0 1em; color:#aaa; }}\n"
            f"pre {{ font-family:'DejaVu Sans Mono','Liberation Mono',monospace; font-size:15px; "
            f"line-height:1.15; margin:0; }}\n"
            f"</style></head>\n<body>\n<h1>{html.escape(title)}</h1>\n<p>{html.escape(caption)}</p>\n"
            f"<pre>{''.join(out).rstrip()}</pre>\n</body></html>\n")


def save_best_screen(base, shot, player_name):
    """Save the best game's screen as base_best.html and base_best.ans. Returns both paths."""
    lines = shot["text"].split("\n")
    while lines and not SGR.sub("", lines[-1]).strip():
        lines.pop()  # drop the empty rows under the game
    text = "\n".join(lines)
    title = f"Snake: best game of the run ({player_name})"
    caption = (f"Game {shot['game']} of {shot['games']}: score {shot['score']}, "
               f"ended by {shot['cause']} after {shot['moves']} moves, {shot['time']}")
    html_path = Path(f"{base}_best.html")
    ans_path = Path(f"{base}_best.ans")
    html_path.parent.mkdir(parents=True, exist_ok=True)
    html_path.write_text(screen_to_html(text, title, caption))
    ans_path.write_text(f"{title}\n{caption}\n\n{text}\x1b[0m\n")
    return html_path, ans_path


# ---- Relaxing Art-Era Prize Wallpapers --------------------------------------------

WALLPAPER_W, WALLPAPER_H = 2560, 1440

STYLE_LABELS = {
    "impressionist": "Impressionist",
    "ukiyoe": "Ukiyo-e",
    "sumie": "Sumi-e",
    "bauhaus": "Bauhaus",
    "rothko": "Rothko",
    "artnouveau": "Art Nouveau",
    "pointillism": "Pointillism",
    "stainedglass": "Stained Glass",
    "watercolor": "Watercolor",
    "vaporcalm": "Hiroshi Nagai",
}

# Impressionist pigment palettes (Monet twilight garden + Van Gogh impasto accents).
_BG_PIGMENTS = ("#16243a", "#1d314a", "#233c54", "#1b3644", "#2a4458", "#314c5e", "#2b3856", "#3d4a66")
_LIGHT_DABS = ("#c9b583", "#e2c88a", "#8fb3b8", "#7da0a8", "#a89bb8")
_FIELD_PIGMENTS = ("#1c2e3a", "#213642", "#263d47", "#1e333c", "#2a4249")
_SNAKE_PALETTES = {
    "body": ("#245c47", "#2f7859", "#46966e", "#76b888", "#a8d5a2"),
    "neck": ("#1f7a7a", "#2a9d8f", "#56b8a8", "#94d2bd"),
    "tail": ("#234766", "#35648a", "#588bae", "#9ec5db"),
    "head_win": ("#d4a024", "#e9c46a", "#f4d58d", "#fff3b0"),
    "head_crash": ("#7b3f77", "#b55d86", "#e07a5f", "#f2cc8f"),
    "food": ("#b8292f", "#d94538", "#ee6c4d", "#ffd166"),
}


def _stroke(cx, cy, rx, ry, angle, color, opacity):
    return (f'<ellipse cx="{cx:.1f}" cy="{cy:.1f}" rx="{rx:.1f}" ry="{ry:.1f}" '
            f'fill="{color}" fill-opacity="{opacity:.2f}" '
            f'transform="rotate({angle:.1f} {cx:.1f} {cy:.1f})"/>')


def _dab_cluster(rng, cx, cy, cell_size, palette, count=7, base_angle=None):
    """Paint a cell as overlapping Impressionist oil dabs."""
    out = []
    for i in range(count):
        ox = rng.uniform(-0.28, 0.28) * cell_size
        oy = rng.uniform(-0.28, 0.28) * cell_size
        rx = rng.uniform(0.24, 0.44) * cell_size
        ry = rng.uniform(0.14, 0.28) * cell_size
        angle = (base_angle if base_angle is not None else rng.uniform(-45, 45)) + rng.uniform(-22, 22)
        color = palette[min(i * len(palette) // count, len(palette) - 1)]
        opacity = rng.uniform(0.62, 0.92)
        out.append(_stroke(cx + ox, cy + oy, rx, ry, angle, color, opacity))
    return out


def _board_rng(s, salt=""):
    seed_src = f"{s.cols}x{s.rows}:{s.head}:{s.tail}:{s.food}:{len(s.body)}:{s.score}:{salt}"
    return random.Random(int(hashlib.sha256(seed_src.encode()).hexdigest()[:12], 16))


def _cell_kind(s, x, y):
    if (x, y) == s.head:
        return "head"
    if (x, y) == s.food:
        return "food"
    if (x, y) == s.neck:
        return "neck"
    if (x, y) == s.tail:
        return "tail"
    if (x, y) in s.body:
        return "body"
    return "empty"


def _render_impressionist(s, rng, won, width, height):
    cell_w, cell_h = width / max(s.cols, 1), height / max(s.rows, 1)
    cell = min(cell_w, cell_h)
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}">',
        "<defs>",
        '  <radialGradient id="canvasBase" cx="50%" cy="48%" r="72%">',
        '    <stop offset="0%" stop-color="#223747"/><stop offset="60%" stop-color="#182a38"/><stop offset="100%" stop-color="#101c28"/>',
        "  </radialGradient>",
        '  <radialGradient id="foodGlow" cx="50%" cy="50%" r="50%">',
        '    <stop offset="0%" stop-color="#ffd166" stop-opacity="0.72"/><stop offset="58%" stop-color="#ee6c4d" stop-opacity="0.30"/><stop offset="100%" stop-color="#ee6c4d" stop-opacity="0"/>',
        "  </radialGradient>",
        '  <radialGradient id="headGlow" cx="50%" cy="50%" r="50%">',
        f'    <stop offset="0%" stop-color="{"#fff3b0" if won else "#f4a261"}" stop-opacity="0.58"/><stop offset="100%" stop-color="#e9c46a" stop-opacity="0"/>',
        "  </radialGradient>",
        '  <filter id="impasto" x="-5%" y="-5%" width="110%" height="110%">',
        '    <feTurbulence type="fractalNoise" baseFrequency="0.018" numOctaves="3" seed="7" result="noise"/>',
        '    <feDisplacementMap in="SourceGraphic" in2="noise" scale="5" xChannelSelector="R" yChannelSelector="G"/>',
        "  </filter>",
        "</defs>",
        f'<rect width="{width}" height="{height}" fill="url(#canvasBase)"/>',
        '<g filter="url(#impasto)">',
    ]
    for y in range(s.rows):
        for x in range(s.cols):
            cx, cy = (x + 0.5) * cell_w, (y + 0.5) * cell_h
            for _ in range(3):
                color = rng.choice(_LIGHT_DABS) if rng.random() < 0.08 else rng.choice(_FIELD_PIGMENTS + _BG_PIGMENTS)
                opacity = rng.uniform(0.08, 0.18) if color in _LIGHT_DABS else rng.uniform(0.38, 0.70)
                parts.append(_stroke(
                    cx + rng.uniform(-0.32, 0.32) * cell_w,
                    cy + rng.uniform(-0.32, 0.32) * cell_h,
                    rng.uniform(0.38, 0.64) * cell_w,
                    rng.uniform(0.22, 0.42) * cell_h,
                    math.degrees(math.atan2(cy - height * 0.5, cx - width * 0.5)) * 0.12 + rng.uniform(-28, 28),
                    color, opacity,
                ))
    if s.food is not None:
        fx, fy = (s.food[0] + 0.5) * cell_w, (s.food[1] + 0.5) * cell_h
        parts.append(f'<circle cx="{fx:.1f}" cy="{fy:.1f}" r="{cell * 0.95:.1f}" fill="url(#foodGlow)"/>')
        parts.extend(_dab_cluster(rng, fx, fy, cell, _SNAKE_PALETTES["food"], count=8))
    for x, y in sorted(s.body):
        if (x, y) not in (s.neck, s.tail):
            parts.extend(_dab_cluster(rng, (x + 0.5) * cell_w, (y + 0.5) * cell_h, cell, _SNAKE_PALETTES["body"], count=7))
    if s.tail is not None:
        parts.extend(_dab_cluster(rng, (s.tail[0] + 0.5) * cell_w, (s.tail[1] + 0.5) * cell_h, cell, _SNAKE_PALETTES["tail"], count=7))
    if s.neck is not None:
        parts.extend(_dab_cluster(rng, (s.neck[0] + 0.5) * cell_w, (s.neck[1] + 0.5) * cell_h, cell, _SNAKE_PALETTES["neck"], count=7))
    if s.head is not None:
        hx, hy = (s.head[0] + 0.5) * cell_w, (s.head[1] + 0.5) * cell_h
        parts.append(f'<circle cx="{hx:.1f}" cy="{hy:.1f}" r="{cell * 1.05:.1f}" fill="url(#headGlow)"/>')
        parts.extend(_dab_cluster(rng, hx, hy, cell, _SNAKE_PALETTES["head_win" if won else "head_crash"], count=9))
    parts.append("</g></svg>\n")
    return "\n".join(parts)


def _render_ukiyoe(s, rng, won, width, height):
    """Edo woodblock print: tranquil Prussian indigo, warm washi cream, mineral pine, vermilion seal."""
    cell_w, cell_h = width / max(s.cols, 1), height / max(s.rows, 1)
    cell = min(cell_w, cell_h)
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}">',
        "<defs>",
        '  <linearGradient id="washi" x1="0%" y1="0%" x2="0%" y2="100%">',
        '    <stop offset="0%" stop-color="#e8dec7"/><stop offset="45%" stop-color="#dfd2b4"/><stop offset="100%" stop-color="#c9bc9c"/>',
        "  </linearGradient>",
        '  <filter id="woodgrain" x="0%" y="0%" width="100%" height="100%">',
        '    <feTurbulence type="fractalNoise" baseFrequency="0.004 0.045" numOctaves="2" seed="11" result="grain"/>',
        '    <feDisplacementMap in="SourceGraphic" in2="grain" scale="3" xChannelSelector="R" yChannelSelector="G"/>',
        "  </filter>",
        "</defs>",
        f'<rect width="{width}" height="{height}" fill="url(#washi)"/>',
        '<g filter="url(#woodgrain)">',
    ]
    # Gentle Edo wave bands & horizontal bokashi indigo mist.
    for i in range(18):
        y0 = (i + 0.5) * (height / 18)
        amp = rng.uniform(14, 34)
        col = "#365470" if i % 3 == 0 else ("#58748a" if i % 3 == 1 else "#b8a888")
        op = 0.11 if col != "#b8a888" else 0.16
        d = f"M -40 {y0:.1f} Q {width * 0.25:.1f} {y0 - amp:.1f} {width * 0.5:.1f} {y0:.1f} T {width + 40:.1f} {y0:.1f}"
        parts.append(f'<path d="{d}" fill="none" stroke="{col}" stroke-width="{rng.uniform(22, 54):.1f}" stroke-opacity="{op:.2f}"/>')

    # Seigaiha (tranquil concentric ocean arcs) on empty water cells.
    for y in range(s.rows):
        for x in range(s.cols):
            if _cell_kind(s, x, y) != "empty":
                continue
            cx, cy = (x + 0.5) * cell_w, (y + 0.65) * cell_h
            for r_mul in (0.48, 0.34, 0.20):
                r = cell * r_mul
                parts.append(f'<path d="M {cx - r:.1f} {cy:.1f} A {r:.1f} {r:.1f} 0 0 1 {cx + r:.1f} {cy:.1f}" '
                             f'fill="none" stroke="#2f4d68" stroke-width="2" stroke-opacity="0.16"/>')

    fills = {
        "body": ("#2f5d50", "#1f3d36"),
        "neck": ("#3a7275", "#204447"),
        "tail": ("#2b4c6f", "#1a314a"),
        "head": ("#c9933b" if won else "#9e4747", "#4a2c1d"),
        "food": ("#b83a2d", "#5e1c15"),
    }
    for y in range(s.rows):
        for x in range(s.cols):
            kind = _cell_kind(s, x, y)
            if kind == "empty":
                continue
            cx, cy = (x + 0.5) * cell_w, (y + 0.5) * cell_h
            fill, ink = fills[kind]
            if kind == "food":
                parts.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{cell * 0.36:.1f}" fill="{fill}" stroke="{ink}" stroke-width="3.5"/>')
                parts.append(f'<circle cx="{cx - cell * 0.09:.1f}" cy="{cy - cell * 0.09:.1f}" r="{cell * 0.11:.1f}" fill="#f2dfba" fill-opacity="0.55"/>')
            else:
                pad = cell * 0.10
                parts.append(f'<rect x="{x * cell_w + pad:.1f}" y="{y * cell_h + pad:.1f}" '
                             f'width="{cell_w - 2 * pad:.1f}" height="{cell_h - 2 * pad:.1f}" '
                             f'rx="{cell * 0.24:.1f}" fill="{fill}" stroke="{ink}" stroke-width="3.5" fill-opacity="0.92"/>')
                parts.append(f'<rect x="{x * cell_w + pad * 2.1:.1f}" y="{y * cell_h + pad * 2.1:.1f}" '
                             f'width="{cell_w - 4.2 * pad:.1f}" height="{cell_h - 4.2 * pad:.1f}" '
                             f'rx="{cell * 0.14:.1f}" fill="none" stroke="#efe5ce" stroke-width="1.5" stroke-opacity="0.32"/>')
    parts.append("</g></svg>\n")
    return "\n".join(parts)


def _render_sumie(s, rng, won, width, height):
    """Zen sumi-e ink wash: soft rice-paper mist, wet charcoal ink blooms, one cinnabar seal."""
    cell_w, cell_h = width / max(s.cols, 1), height / max(s.rows, 1)
    cell = min(cell_w, cell_h)
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}">',
        "<defs>",
        '  <radialGradient id="ricePaper" cx="50%" cy="45%" r="75%">',
        '    <stop offset="0%" stop-color="#f2eee4"/><stop offset="65%" stop-color="#e5dfd2"/><stop offset="100%" stop-color="#d5cebe"/>',
        "  </radialGradient>",
        '  <filter id="inkWash" x="-15%" y="-15%" width="130%" height="130%">',
        '    <feTurbulence type="fractalNoise" baseFrequency="0.015" numOctaves="3" seed="19" result="n"/>',
        '    <feDisplacementMap in="SourceGraphic" in2="n" scale="9" xChannelSelector="R" yChannelSelector="G" result="d"/>',
        '    <feGaussianBlur in="d" stdDeviation="2.5"/>',
        "  </filter>",
        '  <filter id="mistBlur" x="-20%" y="-20%" width="140%" height="140%">',
        '    <feGaussianBlur stdDeviation="38"/>',
        "  </filter>",
        "</defs>",
        f'<rect width="{width}" height="{height}" fill="url(#ricePaper)"/>',
        '<g filter="url(#mistBlur)">',
    ]
    # Distant misty mountain ink washes.
    for _ in range(9):
        parts.append(_stroke(
            rng.uniform(0, width), rng.uniform(0, height),
            rng.uniform(220, 520), rng.uniform(70, 180),
            rng.uniform(-12, 12), "#8c8a82", rng.uniform(0.06, 0.14),
        ))
    parts.append('</g><g filter="url(#inkWash)">')

    ink_tones = {
        "body": ("#2b2d2f", "#45484a", "#636668"),
        "neck": ("#1f2123", "#383b3d"),
        "tail": ("#6e7070", "#8f9190", "#a9aba8"),
        "head": ("#151618", "#2d2f31") if not won else ("#26241e", "#8f7236"),
    }
    for y in range(s.rows):
        for x in range(s.cols):
            kind = _cell_kind(s, x, y)
            if kind == "empty":
                continue
            cx, cy = (x + 0.5) * cell_w, (y + 0.5) * cell_h
            if kind == "food":
                # Quiet cinnabar hanko-stamp accent.
                r = cell * 0.34
                parts.append(f'<rect x="{cx - r:.1f}" y="{cy - r:.1f}" width="{2 * r:.1f}" height="{2 * r:.1f}" '
                             f'rx="{cell * 0.08:.1f}" fill="#b3392c" fill-opacity="0.88" '
                             f'transform="rotate({rng.uniform(-5, 5):.1f} {cx:.1f} {cy:.1f})"/>')
            else:
                tones = ink_tones[kind]
                parts.append(_stroke(cx, cy, cell * 0.46, cell * 0.38, rng.uniform(-30, 30), tones[-1], 0.30))
                parts.extend(_dab_cluster(rng, cx, cy, cell, tones, count=5))
    parts.append("</g></svg>\n")
    return "\n".join(parts)


def _render_bauhaus(s, rng, won, width, height):
    """Calm Mid-Century Modernism (Paul Klee / Agnes Martin): warm linen, serene geometric harmony."""
    cell_w, cell_h = width / max(s.cols, 1), height / max(s.rows, 1)
    cell = min(cell_w, cell_h)
    linen_cells = ("#ebe4d6", "#e6decb", "#eee8dc", "#e2d9c6")
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}">',
        f'<rect width="{width}" height="{height}" fill="#e8e1d3"/>',
    ]
    for y in range(s.rows):
        for x in range(s.cols):
            x0, y0 = x * cell_w, y * cell_h
            cx, cy = x0 + cell_w * 0.5, y0 + cell_h * 0.5
            parts.append(f'<rect x="{x0:.1f}" y="{y0:.1f}" width="{cell_w:.1f}" height="{cell_h:.1f}" '
                         f'fill="{rng.choice(linen_cells)}" stroke="#cfc5b2" stroke-width="1"/>')
            kind = _cell_kind(s, x, y)
            if kind == "empty":
                if rng.random() < 0.18:
                    parts.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{cell * 0.06:.1f}" fill="#c4b9a3" fill-opacity="0.55"/>')
                continue
            pad = cell * 0.12
            if kind == "body":
                parts.append(f'<rect x="{x0 + pad:.1f}" y="{y0 + pad:.1f}" width="{cell_w - 2 * pad:.1f}" '
                             f'height="{cell_h - 2 * pad:.1f}" rx="{cell * 0.16:.1f}" fill="#5b7c6d"/>')
                parts.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{cell * 0.16:.1f}" fill="#84a393" fill-opacity="0.55"/>')
            elif kind == "neck":
                parts.append(f'<rect x="{x0 + pad:.1f}" y="{y0 + pad:.1f}" width="{cell_w - 2 * pad:.1f}" '
                             f'height="{cell_h - 2 * pad:.1f}" rx="{cell * 0.28:.1f}" fill="#4a7482"/>')
            elif kind == "tail":
                parts.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{cell * 0.34:.1f}" fill="#6e8ca0"/>')
            elif kind == "head":
                col = "#d4a448" if won else "#c97b5d"
                parts.append(f'<rect x="{x0 + pad:.1f}" y="{y0 + pad:.1f}" width="{cell_w - 2 * pad:.1f}" '
                             f'height="{cell_h - 2 * pad:.1f}" rx="{cell * 0.34:.1f}" fill="{col}"/>')
                parts.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{cell * 0.14:.1f}" fill="#f5efe2" fill-opacity="0.75"/>')
            elif kind == "food":
                parts.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{cell * 0.34:.1f}" fill="#c65947"/>')
                parts.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{cell * 0.15:.1f}" fill="#e6b873"/>')
    parts.append("</svg>\n")
    return "\n".join(parts)


def _render_rothko(s, rng, won, width, height):
    """Contemplative Color Field (Mark Rothko): velvety feathered dusk bands and floating luminous forms."""
    cell_w, cell_h = width / max(s.cols, 1), height / max(s.rows, 1)
    cell = min(cell_w, cell_h)
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}">',
        "<defs>",
        '  <linearGradient id="duskField" x1="0%" y1="0%" x2="0%" y2="100%">',
        '    <stop offset="0%" stop-color="#2a1f32"/><stop offset="48%" stop-color="#3d293b"/><stop offset="100%" stop-color="#1e2233"/>',
        "  </linearGradient>",
        '  <filter id="velvet" x="-25%" y="-25%" width="150%" height="150%">',
        '    <feGaussianBlur stdDeviation="24"/>',
        "  </filter>",
        '  <filter id="bandBlur" x="-15%" y="-15%" width="130%" height="130%">',
        '    <feGaussianBlur stdDeviation="55"/>',
        "  </filter>",
        "</defs>",
        f'<rect width="{width}" height="{height}" fill="url(#duskField)"/>',
        '<g filter="url(#bandBlur)">',
        f'  <rect x="-80" y="{height * 0.06:.1f}" width="{width + 160}" height="{height * 0.34:.1f}" fill="#6e3c4b" fill-opacity="0.55"/>',
        f'  <rect x="-80" y="{height * 0.44:.1f}" width="{width + 160}" height="{height * 0.22:.1f}" fill="#9c6449" fill-opacity="0.42"/>',
        f'  <rect x="-80" y="{height * 0.68:.1f}" width="{width + 160}" height="{height * 0.28:.1f}" fill="#263b52" fill-opacity="0.62"/>',
        "</g>",
        '<g filter="url(#velvet)">',
    ]
    glow_colors = {
        "body": ("#4c8577", 0.72),
        "neck": ("#68a39c", 0.78),
        "tail": ("#4a6f94", 0.72),
        "head": ("#f0c96e" if won else "#d9826c", 0.88),
        "food": ("#e86f51", 0.92),
    }
    for y in range(s.rows):
        for x in range(s.cols):
            kind = _cell_kind(s, x, y)
            if kind == "empty":
                continue
            cx, cy = (x + 0.5) * cell_w, (y + 0.5) * cell_h
            col, op = glow_colors[kind]
            rx = cell_w * (0.58 if kind in ("head", "food") else 0.52)
            ry = cell_h * (0.58 if kind in ("head", "food") else 0.52)
            parts.append(f'<ellipse cx="{cx:.1f}" cy="{cy:.1f}" rx="{rx:.1f}" ry="{ry:.1f}" fill="{col}" fill-opacity="{op:.2f}"/>')
            if kind in ("head", "food"):
                parts.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{cell * 0.26:.1f}" fill="#fff1cc" fill-opacity="0.52"/>')
    parts.append("</g></svg>\n")
    return "\n".join(parts)


def _render_artnouveau(s, rng, won, width, height):
    """Art Nouveau (Mucha / Klimt): antique parchment-olive, flowing botanical curves, gold filigree."""
    cell_w, cell_h = width / max(s.cols, 1), height / max(s.rows, 1)
    cell = min(cell_w, cell_h)
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}">',
        "<defs>",
        '  <radialGradient id="parchment" cx="50%" cy="45%" r="72%">',
        '    <stop offset="0%" stop-color="#efe6cf"/><stop offset="65%" stop-color="#dfd3b6"/><stop offset="100%" stop-color="#c4b592"/>',
        "  </radialGradient>",
        "</defs>",
        f'<rect width="{width}" height="{height}" fill="url(#parchment)"/>',
    ]
    # Gentle S-curve whiplash botanical vines in antique gold & sage.
    for i in range(12):
        y0 = (i + 0.5) * (height / 12)
        c1, c2 = rng.uniform(-70, 70), rng.uniform(-70, 70)
        col = "#9e8a5c" if i % 2 == 0 else "#75896e"
        d = f"M -40 {y0:.1f} C {width * 0.33:.1f} {y0 + c1:.1f} {width * 0.66:.1f} {y0 + c2:.1f} {width + 40:.1f} {y0:.1f}"
        parts.append(f'<path d="{d}" fill="none" stroke="{col}" stroke-width="2.5" stroke-opacity="0.22"/>')

    fills = {
        "body": ("#5c7c65", "#c8a962"),
        "neck": ("#4c7f7c", "#d6b872"),
        "tail": ("#63788f", "#c8a962"),
        "head": ("#d4a644" if won else "#b86b63", "#8c6d32"),
        "food": ("#c45d54", "#e3c06f"),
    }
    for y in range(s.rows):
        for x in range(s.cols):
            cx, cy = (x + 0.5) * cell_w, (y + 0.5) * cell_h
            kind = _cell_kind(s, x, y)
            if kind == "empty":
                if rng.random() < 0.35:
                    parts.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{cell * 0.22:.1f}" '
                                 f'fill="none" stroke="#b59e6b" stroke-width="1.2" stroke-opacity="0.22"/>')
                continue
            fill, gold = fills[kind]
            r = cell * 0.40
            # Botanical medallion with Klimt gold filigree halo.
            parts.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r * 1.08:.1f}" fill="none" stroke="{gold}" stroke-width="2.5" stroke-opacity="0.72"/>')
            parts.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="{fill}" fill-opacity="0.88" stroke="#4f432b" stroke-width="1.8"/>')
            for a in range(0, 360, 60):
                px = cx + math.cos(math.radians(a)) * r * 0.42
                py = cy + math.sin(math.radians(a)) * r * 0.42
                parts.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="{r * 0.16:.1f}" fill="{gold}" fill-opacity="0.48"/>')
            parts.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r * 0.18:.1f}" fill="#f7eed7" fill-opacity="0.72"/>')
    parts.append("</svg>\n")
    return "\n".join(parts)


def _render_pointillism(s, rng, won, width, height):
    """Post-Impressionist Pointillism (Seurat): sunlit Mediterranean morning air in optical pigment dots."""
    cell_w, cell_h = width / max(s.cols, 1), height / max(s.rows, 1)
    cell = min(cell_w, cell_h)
    air = ("#dce7ee", "#cfe0eb", "#e6e4d8", "#d7e3d9", "#e8dfcf", "#c7d8e6")
    palettes = {
        "body": ("#3a7d5c", "#5ea177", "#8ec499", "#b7d9a7", "#2e6352"),
        "neck": ("#2f8282", "#58a8a3", "#8ec9c2", "#c2e0d4"),
        "tail": ("#3c6b94", "#6493ba", "#95bad6", "#bfd5e8"),
        "head": ("#e0ae38", "#f2cf66", "#fae49c", "#d98d3b") if won else ("#a85678", "#d47c74", "#ebb37a", "#f5d79c"),
        "food": ("#d6453a", "#eb7554", "#f5a962", "#ffe082"),
    }
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}">',
        f'<rect width="{width}" height="{height}" fill="#e3e7e2"/>',
    ]
    for y in range(s.rows):
        for x in range(s.cols):
            x0, y0 = x * cell_w, y * cell_h
            kind = _cell_kind(s, x, y)
            # Soft sunlit background stippling in every cell.
            for _ in range(14):
                px = x0 + rng.uniform(0.05, 0.95) * cell_w
                py = y0 + rng.uniform(0.05, 0.95) * cell_h
                parts.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="{rng.uniform(0.04, 0.085) * cell:.1f}" '
                             f'fill="{rng.choice(air)}" fill-opacity="{rng.uniform(0.55, 0.88):.2f}"/>')
            if kind == "empty":
                continue
            pal = palettes[kind]
            cx, cy = x0 + cell_w * 0.5, y0 + cell_h * 0.5
            for _ in range(28):
                ang = rng.uniform(0, math.tau)
                dist = math.sqrt(rng.random()) * cell * 0.44
                px = cx + math.cos(ang) * dist
                py = cy + math.sin(ang) * dist
                parts.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="{rng.uniform(0.045, 0.095) * cell:.1f}" '
                             f'fill="{rng.choice(pal)}" fill-opacity="{rng.uniform(0.75, 0.96):.2f}"/>')
    parts.append("</svg>\n")
    return "\n".join(parts)


def _render_stainedglass(s, rng, won, width, height):
    """Cathedral Stained Glass: quiet leaded twilight with glowing translucent jewel panes."""
    cell_w, cell_h = width / max(s.cols, 1), height / max(s.rows, 1)
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}">',
        "<defs>",
        '  <radialGradient id="paneGlow" cx="42%" cy="38%" r="65%">',
        '    <stop offset="0%" stop-color="#ffffff" stop-opacity="0.30"/>',
        '    <stop offset="100%" stop-color="#000000" stop-opacity="0.22"/>',
        "  </radialGradient>",
        "</defs>",
        f'<rect width="{width}" height="{height}" fill="#0c0e14"/>',
    ]
    twilight = ("#1a2b4c", "#1f355c", "#26284f", "#18364a", "#243b5e")
    jewels = {
        "body": ("#1f7a58", "#2fa072", "#165c45"),
        "neck": ("#1c828c", "#32a8b0"),
        "tail": ("#275c9c", "#3e7cc2"),
        "head": ("#e0a82e", "#f7cc54") if won else ("#8c3870", "#ba5088"),
        "food": ("#c42838", "#e84a4a"),
    }
    for y in range(s.rows):
        for x in range(s.cols):
            x0, y0 = x * cell_w, y * cell_h
            cx, cy = x0 + cell_w * 0.5, y0 + cell_h * 0.5
            kind = _cell_kind(s, x, y)
            col = rng.choice(twilight) if kind == "empty" else rng.choice(jewels[kind])
            # Subdivide each cell into a leaded cathedral diamond + four corner triangles.
            parts.append(f'<rect x="{x0:.1f}" y="{y0:.1f}" width="{cell_w:.1f}" height="{cell_h:.1f}" '
                         f'fill="{col}" stroke="#12141a" stroke-width="4.5"/>')
            pts = f"{cx:.1f},{y0 + 3:.1f} {x0 + cell_w - 3:.1f},{cy:.1f} {cx:.1f},{y0 + cell_h - 3:.1f} {x0 + 3:.1f},{cy:.1f}"
            inner_op = "0.28" if kind == "empty" else "0.45"
            parts.append(f'<polygon points="{pts}" fill="url(#paneGlow)" fill-opacity="{inner_op}" '
                         f'stroke="#12141a" stroke-width="2.5"/>')
    parts.append("</svg>\n")
    return "\n".join(parts)


def _render_watercolor(s, rng, won, width, height):
    """Botanical Watercolor (Turner / O'Keeffe): cold-press paper, wet-on-wet translucent blooms."""
    cell_w, cell_h = width / max(s.cols, 1), height / max(s.rows, 1)
    cell = min(cell_w, cell_h)
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}">',
        "<defs>",
        '  <radialGradient id="coldPress" cx="50%" cy="48%" r="75%">',
        '    <stop offset="0%" stop-color="#f7f3eb"/><stop offset="70%" stop-color="#eee8dc"/><stop offset="100%" stop-color="#e2dacb"/>',
        "  </radialGradient>",
        '  <filter id="wetEdge" x="-15%" y="-15%" width="130%" height="130%">',
        '    <feTurbulence type="fractalNoise" baseFrequency="0.022" numOctaves="3" seed="29" result="n"/>',
        '    <feDisplacementMap in="SourceGraphic" in2="n" scale="12" xChannelSelector="R" yChannelSelector="G" result="d"/>',
        '    <feGaussianBlur in="d" stdDeviation="3.5"/>',
        "  </filter>",
        "</defs>",
        f'<rect width="{width}" height="{height}" fill="url(#coldPress)"/>',
        '<g filter="url(#wetEdge)">',
    ]
    # Gentle sky-and-meadow watercolor under-washes.
    for col, cx, cy, rx, ry in (
        ("#b8d4dc", width * 0.28, height * 0.26, width * 0.36, height * 0.28),
        ("#d8e2cf", width * 0.72, height * 0.68, width * 0.38, height * 0.30),
        ("#e8d5c8", width * 0.68, height * 0.24, width * 0.30, height * 0.24),
    ):
        parts.append(f'<ellipse cx="{cx:.1f}" cy="{cy:.1f}" rx="{rx:.1f}" ry="{ry:.1f}" fill="{col}" fill-opacity="0.28"/>')

    washes = {
        "body": ("#6ba388", "#4d8a70"),
        "neck": ("#5fa3a8", "#3f828a"),
        "tail": ("#7b9ec2", "#5b7ea6"),
        "head": ("#e6b85c", "#c99638") if won else ("#c9848c", "#a35e6b"),
        "food": ("#e07a64", "#c45443"),
    }
    for y in range(s.rows):
        for x in range(s.cols):
            kind = _cell_kind(s, x, y)
            if kind == "empty":
                continue
            cx, cy = (x + 0.5) * cell_w, (y + 0.5) * cell_h
            light, edge = washes[kind]
            for i in range(3):
                ox = rng.uniform(-0.14, 0.14) * cell
                oy = rng.uniform(-0.14, 0.14) * cell
                rx = rng.uniform(0.36, 0.50) * cell
                ry = rng.uniform(0.32, 0.46) * cell
                parts.append(f'<ellipse cx="{cx + ox:.1f}" cy="{cy + oy:.1f}" rx="{rx:.1f}" ry="{ry:.1f}" '
                             f'fill="{light}" fill-opacity="0.34" stroke="{edge}" stroke-width="2.5" stroke-opacity="0.28"/>')
    parts.append("</g></svg>\n")
    return "\n".join(parts)


def _render_vaporcalm(s, rng, won, width, height):
    """Hiroshi Nagai / Soft Pastel Ambient: serene sunset horizon, calm turquoise pool reflection."""
    cell_w, cell_h = width / max(s.cols, 1), height / max(s.rows, 1)
    cell = min(cell_w, cell_h)
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}">',
        "<defs>",
        '  <linearGradient id="nagaiSky" x1="0%" y1="0%" x2="0%" y2="100%">',
        '    <stop offset="0%" stop-color="#3c4c7a"/><stop offset="38%" stop-color="#8b7ba8"/>'
        '    <stop offset="62%" stop-color="#e3a89b"/><stop offset="64%" stop-color="#5ca4a9"/><stop offset="100%" stop-color="#2c6e7f"/>',
        "  </linearGradient>",
        '  <filter id="softGlow" x="-20%" y="-20%" width="140%" height="140%">',
        '    <feGaussianBlur stdDeviation="10"/>',
        "  </filter>",
        "</defs>",
        f'<rect width="{width}" height="{height}" fill="url(#nagaiSky)"/>',
        f'<line x1="0" y1="{height * 0.63:.1f}" x2="{width}" y2="{height * 0.63:.1f}" stroke="#fce6cf" stroke-width="2" stroke-opacity="0.55"/>',
    ]
    # Gentle horizontal pool-surface shimmer lines in the lower third.
    for i in range(14):
        ly = height * (0.66 + i * 0.024)
        parts.append(f'<line x1="{rng.uniform(0, width * 0.3):.1f}" y1="{ly:.1f}" '
                     f'x2="{rng.uniform(width * 0.65, width):.1f}" y2="{ly:.1f}" '
                     f'stroke="#d9f2f0" stroke-width="1.5" stroke-opacity="0.18"/>')

    fills = {
        "body": ("#74c6b8", "#b9ebe0"),
        "neck": ("#8dd4d8", "#d4f5f5"),
        "tail": ("#7e9fd4", "#bed4f5"),
        "head": ("#ffe08a" if won else "#f2a69c", "#fff5d6"),
        "food": ("#f28482", "#ffd6ba"),
    }
    for y in range(s.rows):
        for x in range(s.cols):
            kind = _cell_kind(s, x, y)
            if kind == "empty":
                continue
            x0, y0 = x * cell_w, y * cell_h
            cx, cy = x0 + cell_w * 0.5, y0 + cell_h * 0.5
            fill, rim = fills[kind]
            pad = cell * 0.13
            parts.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{cell * 0.48:.1f}" fill="{rim}" fill-opacity="0.24" filter="url(#softGlow)"/>')
            if kind == "food":
                parts.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{cell * 0.33:.1f}" fill="{fill}" stroke="{rim}" stroke-width="2.5"/>')
            else:
                parts.append(f'<rect x="{x0 + pad:.1f}" y="{y0 + pad:.1f}" width="{cell_w - 2 * pad:.1f}" '
                             f'height="{cell_h - 2 * pad:.1f}" rx="{cell * 0.24:.1f}" fill="{fill}" '
                             f'fill-opacity="0.90" stroke="{rim}" stroke-width="2"/>')
    parts.append("</svg>\n")
    return "\n".join(parts)


_STYLE_RENDERERS = {
    "impressionist": _render_impressionist,
    "ukiyoe": _render_ukiyoe,
    "sumie": _render_sumie,
    "bauhaus": _render_bauhaus,
    "rothko": _render_rothko,
    "artnouveau": _render_artnouveau,
    "pointillism": _render_pointillism,
    "stainedglass": _render_stainedglass,
    "watercolor": _render_watercolor,
    "vaporcalm": _render_vaporcalm,
}


def screen_to_art_svg(s, style=DEFAULT_WALLPAPER_STYLE, won=False, width=WALLPAPER_W, height=WALLPAPER_H):
    """Render a finalized Screen as a pure full-bleed 16:9 wallpaper in the chosen art-era style."""
    if style not in _STYLE_RENDERERS:
        raise ValueError(f"unknown wallpaper style {style!r}; expected one of {WALLPAPER_STYLES}")
    rng = _board_rng(s, salt=style)
    return _STYLE_RENDERERS[style](s, rng, won, width, height)


def screen_to_impressionist_svg(s, title="", caption="", won=False, width=WALLPAPER_W, height=WALLPAPER_H):
    """Backwards-compatible helper for the Impressionist wallpaper style."""
    return screen_to_art_svg(s, style="impressionist", won=won, width=width, height=height)


def wallpaper_viewer_html(svgs_by_style, active_style, title, stem, width=WALLPAPER_W, height=WALLPAPER_H):
    """Full-bleed gallery page with instant art-era switcher and 1-click PNG download."""
    safe_title = html.escape(title)
    safe_stem = html.escape(stem)
    buttons = "\n  ".join(
        f'<button class="era{" active" if k == active_style else ""}" data-style="{k}">{STYLE_LABELS[k]}</button>'
        for k in WALLPAPER_STYLES if k in svgs_by_style
    )
    templates = "\n".join(
        f'<template id="tpl-{k}">{svgs_by_style[k]}</template>'
        for k in WALLPAPER_STYLES if k in svgs_by_style
    )
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>{safe_title}</title>
<style>
  html, body {{ margin: 0; padding: 0; width: 100%; height: 100%; background: #0b1320; overflow: hidden; }}
  #stage {{ width: 100vw; height: 100vh; display: flex; align-items: center; justify-content: center; }}
  #stage svg {{ width: 100%; height: 100%; object-fit: cover; display: block; }}
  #bar {{ position: fixed; right: 18px; bottom: 18px; display: flex; flex-direction: column; align-items: flex-end; gap: 8px;
          opacity: 0.22; transition: opacity .25s ease; max-width: calc(100vw - 36px); }}
  #bar:hover, #bar:focus-within {{ opacity: 0.96; }}
  .row {{ display: flex; flex-wrap: wrap; justify-content: flex-end; gap: 8px; align-items: center; }}
  .tone-row {{ background: rgba(15, 25, 40, 0.88); border: 1px solid rgba(200, 176, 122, 0.40);
               border-radius: 8px; padding: 8px 12px; color: #e9e2d0; font-family: -apple-system, system-ui, sans-serif;
               font-size: 12px; display: flex; flex-wrap: wrap; gap: 12px; align-items: center; }}
  .tone-row label {{ display: inline-flex; align-items: center; gap: 6px; }}
  .tone-row input[type="range"] {{ width: 84px; accent-color: #f4d58d; cursor: pointer; }}
  .tone-row output {{ min-width: 36px; text-align: right; color: #f4d58d; font-variant-numeric: tabular-nums; }}
  button {{ background: rgba(15, 25, 40, 0.84); color: #e9e2d0; border: 1px solid rgba(200, 176, 122, 0.45);
            border-radius: 6px; padding: 7px 12px; font-family: Georgia, serif; font-size: 13px; cursor: pointer; }}
  button:hover {{ background: rgba(34, 54, 77, 0.95); }}
  button.active {{ border-color: #f4d58d; color: #fff3b0; background: rgba(45, 70, 96, 0.95); }}
</style>
</head>
<body>
<div id="stage">{svgs_by_style[active_style]}</div>
{templates}
<div id="bar">
  <div class="tone-row" role="group" aria-label="Tonal adjustments">
    <label>Bright <input type="range" data-tone="brightness" min="50" max="150" value="100"><output data-tone-out="brightness">100%</output></label>
    <label>Contrast <input type="range" data-tone="contrast" min="50" max="175" value="100"><output data-tone-out="contrast">100%</output></label>
    <label>Sat <input type="range" data-tone="saturation" min="0" max="200" value="100"><output data-tone-out="saturation">100%</output></label>
    <label>Warmth <input type="range" data-tone="warmth" min="0" max="100" value="0"><output data-tone-out="warmth">0%</output></label>
    <label>Hue <input type="range" data-tone="hue" min="-180" max="180" value="0"><output data-tone-out="hue">0&deg;</output></label>
    <button id="toneReset" type="button">Reset</button>
  </div>
  <div class="row">
    {buttons}
    <button id="dlPng" type="button">Download PNG ({width}&times;{height})</button>
  </div>
</div>
<script>
let currentStyle = "{active_style}";
const stage = document.getElementById("stage");
const TONE_DEFAULTS = {{ brightness: 100, contrast: 100, saturation: 100, warmth: 0, hue: 0 }};
const tone = Object.assign({{}}, TONE_DEFAULTS);

function toneFilter() {{
  return `brightness(${{tone.brightness}}%) contrast(${{tone.contrast}}%) saturate(${{tone.saturation}}%) sepia(${{tone.warmth}}%) hue-rotate(${{tone.hue}}deg)`;
}}
function applyTone() {{
  const f = toneFilter();
  const svg = stage.querySelector("svg");
  if (svg) svg.style.filter = f;
  for (const [k, v] of Object.entries(tone)) {{
    const inp = document.querySelector(`input[data-tone="${{k}}"]`);
    const out = document.querySelector(`output[data-tone-out="${{k}}"]`);
    if (inp) inp.value = String(v);
    if (out) out.textContent = k === "hue" ? `${{v}}\u00b0` : `${{v}}%`;
  }}
}}
document.querySelectorAll("input[data-tone]").forEach((inp) => {{
  inp.addEventListener("input", () => {{
    tone[inp.dataset.tone] = Number(inp.value);
    applyTone();
  }});
}});
document.getElementById("toneReset").addEventListener("click", () => {{
  Object.assign(tone, TONE_DEFAULTS);
  applyTone();
}});
applyTone();

document.querySelectorAll("button.era").forEach((btn) => {{
  btn.addEventListener("click", () => {{
    const style = btn.dataset.style;
    const tpl = document.getElementById("tpl-" + style);
    if (!tpl) return;
    currentStyle = style;
    stage.innerHTML = tpl.innerHTML;
    applyTone();
    document.querySelectorAll("button.era").forEach((b) => b.classList.toggle("active", b === btn));
  }});
}});
document.getElementById("dlPng").addEventListener("click", () => {{
  const svg = stage.querySelector("svg");
  const blob = new Blob([new XMLSerializer().serializeToString(svg)], {{ type: "image/svg+xml;charset=utf-8" }});
  const url = URL.createObjectURL(blob);
  const img = new Image();
  img.onload = () => {{
    const c = document.createElement("canvas");
    c.width = {width}; c.height = {height};
    const ctx = c.getContext("2d");
    ctx.filter = toneFilter();
    ctx.drawImage(img, 0, 0, {width}, {height});
    URL.revokeObjectURL(url);
    const a = document.createElement("a");
    a.download = "{safe_stem}_" + currentStyle + ".png";
    a.href = c.toDataURL("image/png");
    a.click();
  }};
  img.src = url;
}});
</script>
</body>
</html>
"""


def save_wallpaper(base, shot, player_name, style=DEFAULT_WALLPAPER_STYLE, width=WALLPAPER_W, height=WALLPAPER_H):
    """Save the finalized board as a full-bleed art-era wallpaper (.svg + multi-era PNG-export .html).
    Returns (svg_path, html_path), or None if the board could not be parsed."""
    s = read_screen(shot["text"])
    if s is None or s.cols <= 0 or s.rows <= 0:
        return None
    won = shot.get("cause") == "won"
    title = f"Jev Plays Snake — Score {shot['score']} ({player_name})"
    svgs = {k: screen_to_art_svg(s, style=k, won=won, width=width, height=height) for k in WALLPAPER_STYLES}
    svg_path = Path(f"{base}_wallpaper.svg")
    html_path = Path(f"{base}_wallpaper.html")
    svg_path.parent.mkdir(parents=True, exist_ok=True)
    svg_path.write_text(svgs[style])
    html_path.write_text(wallpaper_viewer_html(svgs, style, title, svg_path.stem, width=width, height=height))
    return svg_path, html_path


def rerender_wallpaper(ans_path, style=DEFAULT_WALLPAPER_STYLE, width=WALLPAPER_W, height=WALLPAPER_H):
    """Re-render a saved *_best.ans screen into a new art-era wallpaper (.svg + multi-era .html)."""
    src = Path(ans_path).expanduser().resolve()
    text = src.read_text()
    s = read_screen(text)
    if s is None:
        raise ValueError(f"no Snake board found in {src}")
    stem = src.stem[:-5] if src.stem.endswith("_best") else src.stem
    base = src.parent / stem
    shot = {
        "text": text,
        "score": s.score,
        "cause": "won" if "YOU WIN" in text else "finished",
    }
    return save_wallpaper(base, shot, "Snake", style=style, width=width, height=height)


# ---- Lightweight Outputs Gallery Browser ------------------------------------------

_TITLE_PLAYER_RE = re.compile(r"\(([^)]+)\)\s*$")
_CAPTION_RE = re.compile(
    r"Game\s+(?P<game>\d+)\s+of\s+(?P<games>\d+):\s+score\s+(?P<score>\d+),\s+"
    r"ended by\s+(?P<cause>[^,]+?)\s+after\s+(?P<moves>\d+)\s+moves,\s+(?P<time>.+)$"
)


def _parse_ans_meta(ans_path, text, s):
    """Extract display metadata from a saved *_best.ans file and its parsed Screen."""
    lines = text.splitlines()
    title_line = lines[0].strip() if lines else ""
    caption_line = lines[1].strip() if len(lines) > 1 else ""
    m_player = _TITLE_PLAYER_RE.search(title_line)
    m_cap = _CAPTION_RE.search(caption_line)
    stem = ans_path.stem[:-5] if ans_path.stem.endswith("_best") else ans_path.stem
    player = m_player.group(1) if m_player else stem.split("_", 1)[0]
    cause = m_cap.group("cause") if m_cap else ("won" if "YOU WIN" in text else "finished")
    won = cause == "won" or "YOU WIN" in text
    score = int(m_cap.group("score")) if m_cap else (s.score or 0)
    return {
        "stem": stem,
        "player": player,
        "score": score,
        "board": f"{s.cols}x{s.rows}",
        "cols": s.cols,
        "rows": s.rows,
        "won": won,
        "cause": cause,
        "game": int(m_cap.group("game")) if m_cap else None,
        "games": int(m_cap.group("games")) if m_cap else None,
        "moves": int(m_cap.group("moves")) if m_cap else None,
        "time": m_cap.group("time").strip() if m_cap else "",
        "caption": caption_line or f"Score {score} on {s.cols}×{s.rows}",
        "mtime": ans_path.stat().st_mtime,
    }


def gallery_html(items, default_style=DEFAULT_WALLPAPER_STYLE):
    """Build a lightweight, self-contained HTML browser for Outputs/ with 10 aesthetic previews."""
    styles_payload = [{"id": k, "label": STYLE_LABELS[k]} for k in WALLPAPER_STYLES]
    data_json = json.dumps(
        {"defaultStyle": default_style, "styles": styles_payload, "items": items},
        ensure_ascii=False,
    ).replace("</", "<\\/")
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light dark">
<title>Jev Plays Snake — Outputs Gallery</title>
<style>
  :root {{
    color-scheme: light dark;
    --bg-light: #f4f2ec;
    --bg-dark: #11161f;
    --surface-light: #ffffff;
    --surface-dark: #1a2230;
    --border-light: #d8d2c5;
    --border-dark: #2c384d;
    --text-light: #1e2430;
    --text-dark: #e8ecf2;
    --muted-light: #5c6675;
    --muted-dark: #98a6bb;
    --accent-light: #2b6b58;
    --accent-dark: #74c6b8;
    --accent-text-light: #ffffff;
    --accent-text-dark: #0e1a18;
    --gold-light: #a87414;
    --gold-dark: #f4d58d;

    --bg: var(--bg-light);
    --surface: var(--surface-light);
    --border: var(--border-light);
    --text: var(--text-light);
    --muted: var(--muted-light);
    --accent: var(--accent-light);
    --accent-text: var(--accent-text-light);
    --gold: var(--gold-light);
    --tone-filter: none;
  }}
  @media (prefers-color-scheme: dark) {{
    :root {{
      --bg: var(--bg-dark);
      --surface: var(--surface-dark);
      --border: var(--border-dark);
      --text: var(--text-dark);
      --muted: var(--muted-dark);
      --accent: var(--accent-dark);
      --accent-text: var(--accent-text-dark);
      --gold: var(--gold-dark);
    }}
  }}
  @supports (color: light-dark(white, black)) {{
    :root {{
      --bg: light-dark(var(--bg-light), var(--bg-dark));
      --surface: light-dark(var(--surface-light), var(--surface-dark));
      --border: light-dark(var(--border-light), var(--border-dark));
      --text: light-dark(var(--text-light), var(--text-dark));
      --muted: light-dark(var(--muted-light), var(--muted-dark));
      --accent: light-dark(var(--accent-light), var(--accent-dark));
      --accent-text: light-dark(var(--accent-text-light), var(--accent-text-dark));
      --gold: light-dark(var(--gold-light), var(--gold-dark));
    }}
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0;
    background: var(--bg);
    color: var(--text);
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", system-ui, sans-serif;
    line-height: 1.45;
  }}
  header {{
    position: sticky;
    top: 0;
    z-index: 10;
    background: color-mix(in srgb, var(--surface) 92%, transparent);
    backdrop-filter: blur(10px);
    border-bottom: 1px solid var(--border);
    padding: 14px 20px;
  }}
  .top-row {{
    max-width: 1440px;
    margin: 0 auto 10px;
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
  }}
  h1 {{ margin: 0; font-size: 1.15rem; font-weight: 650; }}
  .summary {{ color: var(--muted); font-size: 0.9rem; margin-left: 10px; font-weight: 400; }}
  .controls {{ display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }}
  input[type="search"], select {{
    background: var(--bg);
    color: var(--text);
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 6px 10px;
    font: inherit;
    font-size: 0.88rem;
  }}
  .era-bar {{
    max-width: 1440px;
    margin: 0 auto;
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
  }}
  .tone-bar {{
    max-width: 1440px;
    margin: 10px auto 0;
    padding-top: 10px;
    border-top: 1px solid var(--border);
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 14px;
    font-size: 0.82rem;
    color: var(--muted);
  }}
  .tone-bar label {{
    display: inline-flex;
    align-items: center;
    gap: 6px;
  }}
  .tone-bar input[type="range"] {{
    width: 92px;
    accent-color: var(--accent);
    cursor: pointer;
  }}
  .tone-bar output {{
    min-width: 38px;
    text-align: right;
    color: var(--text);
    font-variant-numeric: tabular-nums;
  }}
  .lb-foot .tone-bar {{ margin: 0; padding-top: 8px; }}
  button.era, .btn {{
    background: var(--bg);
    color: var(--text);
    border: 1px solid var(--border);
    border-radius: 999px;
    padding: 5px 12px;
    font: inherit;
    font-size: 0.84rem;
    cursor: pointer;
    text-decoration: none;
    display: inline-flex;
    align-items: center;
    gap: 5px;
  }}
  button.era:hover, .btn:hover {{ border-color: var(--accent); }}
  button.era[aria-pressed="true"] {{
    background: var(--accent);
    color: var(--accent-text);
    border-color: var(--accent);
    font-weight: 600;
  }}
  main {{
    max-width: 1440px;
    margin: 0 auto;
    padding: 20px;
  }}
  .grid {{
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(320px, 1fr));
    gap: 18px;
  }}
  .card {{
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 12px;
    overflow: hidden;
    display: flex;
    flex-direction: column;
  }}
  .thumb-btn {{
    padding: 0;
    border: 0;
    background: #0c131e;
    cursor: pointer;
    aspect-ratio: 16 / 9;
    width: 100%;
    overflow: hidden;
    display: block;
  }}
  .thumb-btn img {{
    width: 100%;
    height: 100%;
    object-fit: cover;
    display: block;
    filter: var(--tone-filter);
    transition: transform 0.2s ease;
  }}
  .thumb-btn:hover img, .thumb-btn:focus-visible img {{ transform: scale(1.02); }}
  .meta {{ padding: 12px 14px; display: flex; flex-direction: column; gap: 6px; }}
  .meta-top {{ display: flex; justify-content: space-between; align-items: baseline; gap: 8px; }}
  .score {{ font-weight: 700; font-size: 1rem; }}
  .score.won {{ color: var(--gold); }}
  .pill {{
    font-size: 0.78rem;
    color: var(--muted);
    border: 1px solid var(--border);
    border-radius: 6px;
    padding: 1px 7px;
  }}
  .sub {{ font-size: 0.82rem; color: var(--muted); }}
  .links {{ display: flex; flex-wrap: wrap; gap: 6px; margin-top: 4px; }}
  .links .btn {{ border-radius: 7px; padding: 3px 9px; font-size: 0.78rem; }}
  .empty {{
    text-align: center;
    padding: 60px 20px;
    color: var(--muted);
    background: var(--surface);
    border: 1px dashed var(--border);
    border-radius: 12px;
  }}
  dialog {{
    padding: 0;
    border: 1px solid var(--border);
    border-radius: 14px;
    background: var(--surface);
    color: var(--text);
    max-width: min(94vw, 1280px);
    width: 100%;
    max-height: 92vh;
  }}
  dialog[open] {{ display: flex; flex-direction: column; }}
  dialog:modal {{ overscroll-behavior: contain; }}
  dialog::backdrop {{
    background: rgba(8, 12, 20, 0.78);
    backdrop-filter: blur(4px);
    overflow: hidden;
    overscroll-behavior: contain;
  }}
  .lb-head {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 12px;
    padding: 12px 16px;
    border-bottom: 1px solid var(--border);
  }}
  .lb-head h1 {{ font-size: 1rem; }}
  .lb-stage {{
    background: #0b111c;
    display: flex;
    align-items: center;
    justify-content: center;
    overflow: hidden;
    aspect-ratio: 16 / 9;
    max-height: 64vh;
  }}
  .lb-stage img {{ width: 100%; height: 100%; object-fit: contain; display: block; filter: var(--tone-filter); }}
  .lb-foot {{
    padding: 12px 16px;
    border-top: 1px solid var(--border);
    display: flex;
    flex-direction: column;
    gap: 10px;
  }}
  .lb-actions {{
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: center;
    gap: 8px;
  }}
  .lb-group {{ display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }}
  .hint {{ font-size: 0.78rem; color: var(--muted); }}
</style>
</head>
<body>
<header>
  <div class="top-row">
    <div>
      <h1 style="display:inline">Jev Plays Snake — Outputs</h1>
      <span id="summary" class="summary"></span>
    </div>
    <div class="controls">
      <input id="filter" type="search" placeholder="Filter (score, 16x9, won, player…)" aria-label="Filter runs">
      <select id="sort" aria-label="Sort runs">
        <option value="newest">Newest first</option>
        <option value="score">Highest score</option>
        <option value="oldest">Oldest first</option>
      </select>
    </div>
  </div>
  <div id="globalEras" class="era-bar" role="group" aria-label="Preview aesthetic"></div>
  <div id="globalTone" class="tone-bar" role="group" aria-label="Tonal adjustments"></div>
</header>
<main>
  <div id="grid" class="grid"></div>
  <div id="empty" class="empty" hidden>No matching runs found in Outputs/.</div>
</main>

<dialog id="lightbox" closedby="any" aria-labelledby="lb-title">
  <div class="lb-head">
    <h1 id="lb-title">Run Preview</h1>
    <form method="dialog">
      <button type="submit" class="btn" autofocus>Close</button>
    </form>
  </div>
  <div class="lb-stage">
    <img id="lb-img" alt="Snake board artwork preview">
  </div>
  <div class="lb-foot">
    <div id="lbEras" class="era-bar" role="group" aria-label="Lightbox aesthetic"></div>
    <div id="lbTone" class="tone-bar" role="group" aria-label="Lightbox tonal adjustments"></div>
    <div class="lb-actions">
      <div class="lb-group">
        <button id="lb-prev" type="button" class="btn">&larr; Prev</button>
        <button id="lb-next" type="button" class="btn">Next &rarr;</button>
        <span class="hint">Keys: &larr;/&rarr; navigate · 1–9/0 switch aesthetic · Esc close</span>
      </div>
      <div id="lb-links" class="lb-group"></div>
    </div>
  </div>
</dialog>

<script type="application/json" id="gallery-data">{data_json}</script>
<script>
const DATA = JSON.parse(document.getElementById("gallery-data").textContent);
const STYLES = DATA.styles;
const PNG_W = {WALLPAPER_W}, PNG_H = {WALLPAPER_H};
const svgCache = new Map();
const svgWaiters = new Map();
window.__snakeSvgReady = (key, svgText) => {{
  svgCache.set(key, svgText);
  const list = svgWaiters.get(key) || [];
  svgWaiters.delete(key);
  list.forEach((fn) => fn(svgText));
}};

function loadSvgText(item, style) {{
  const key = item.stem + "_" + style;
  if (svgCache.has(key)) return Promise.resolve(svgCache.get(key));
  return new Promise((resolve, reject) => {{
    const existing = svgWaiters.get(key);
    if (existing) {{
      existing.push(resolve);
      return;
    }}
    svgWaiters.set(key, [resolve]);
    const sc = document.createElement("script");
    sc.src = "_gallery/" + encodeURIComponent(item.stem) + "_" + encodeURIComponent(style) + ".svg.js";
    sc.onload = () => sc.remove();
    sc.onerror = () => {{
      svgWaiters.delete(key);
      sc.remove();
      reject(new Error("Could not load SVG payload for " + key));
    }};
    document.head.appendChild(sc);
  }});
}}

function currentToneFilter() {{
  const isDefault = TONE_SPECS.every((s) => tone[s.key] === s.def);
  return isDefault
    ? "none"
    : `brightness(${{tone.brightness}}%) contrast(${{tone.contrast}}%) saturate(${{tone.saturation}}%) sepia(${{tone.warmth}}%) hue-rotate(${{tone.hue}}deg)`;
}}

async function downloadPng(item, style, btn) {{
  const prev = btn ? btn.textContent : "";
  if (btn) {{ btn.disabled = true; btn.textContent = "Rendering…"; }}
  try {{
    const svgText = await loadSvgText(item, style);
    const blob = new Blob([svgText], {{ type: "image/svg+xml;charset=utf-8" }});
    const url = URL.createObjectURL(blob);
    await new Promise((resolve, reject) => {{
      const img = new Image();
      img.onload = () => {{
        const c = document.createElement("canvas");
        c.width = PNG_W; c.height = PNG_H;
        const ctx = c.getContext("2d");
        ctx.filter = currentToneFilter();
        ctx.drawImage(img, 0, 0, PNG_W, PNG_H);
        URL.revokeObjectURL(url);
        const a = document.createElement("a");
        a.download = `${{item.stem}}_${{style}}.png`;
        a.href = c.toDataURL("image/png");
        a.click();
        resolve();
      }};
      img.onerror = () => {{
        URL.revokeObjectURL(url);
        reject(new Error("Could not rasterize SVG"));
      }};
      img.src = url;
    }});
  }} finally {{
    if (btn) {{ btn.disabled = false; btn.textContent = prev; }}
  }}
}}
const STORAGE_KEY = "jev-snake-gallery-style";
const TONE_STORAGE_KEY = "jev-snake-gallery-tone";
const TONE_SPECS = [
  {{ key: "brightness", label: "Brightness", min: 50, max: 150, def: 100, unit: "%" }},
  {{ key: "contrast",   label: "Contrast",   min: 50, max: 175, def: 100, unit: "%" }},
  {{ key: "saturation", label: "Saturation", min: 0,  max: 200, def: 100, unit: "%" }},
  {{ key: "warmth",     label: "Warmth",     min: 0,  max: 100, def: 0,   unit: "%" }},
  {{ key: "hue",        label: "Hue",        min: -180, max: 180, def: 0, unit: "\u00b0" }},
];
let tone = Object.fromEntries(TONE_SPECS.map((s) => [s.key, s.def]));
try {{
  const savedTone = JSON.parse(localStorage.getItem(TONE_STORAGE_KEY) || "null");
  if (savedTone && typeof savedTone === "object") {{
    for (const s of TONE_SPECS) {{
      if (typeof savedTone[s.key] === "number" && Number.isFinite(savedTone[s.key])) {{
        tone[s.key] = Math.min(s.max, Math.max(s.min, savedTone[s.key]));
      }}
    }}
  }}
}} catch (_) {{}}
let activeStyle = localStorage.getItem(STORAGE_KEY) || DATA.defaultStyle;
if (!STYLES.some((s) => s.id === activeStyle)) activeStyle = DATA.defaultStyle;
let visibleItems = [];
let lbIndex = -1;

const gridEl = document.getElementById("grid");
const emptyEl = document.getElementById("empty");
const summaryEl = document.getElementById("summary");
const filterEl = document.getElementById("filter");
const sortEl = document.getElementById("sort");
const dialog = document.getElementById("lightbox");
const lbTitle = document.getElementById("lb-title");
const lbImg = document.getElementById("lb-img");
const lbLinks = document.getElementById("lb-links");

function svgPath(item, style) {{
  return "_gallery/" + encodeURIComponent(item.stem) + "_" + encodeURIComponent(style) + ".svg";
}}

function makeEraButtons(container) {{
  container.textContent = "";
  STYLES.forEach((st, idx) => {{
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "era";
    btn.dataset.style = st.id;
    btn.setAttribute("aria-pressed", String(st.id === activeStyle));
    btn.textContent = st.label;
    btn.title = "Shortcut key: " + ((idx + 1) % 10);
    btn.addEventListener("click", () => setStyle(st.id));
    container.appendChild(btn);
  }});
}}

function setStyle(style) {{
  activeStyle = style;
  localStorage.setItem(STORAGE_KEY, style);
  document.querySelectorAll("button.era").forEach((b) => {{
    b.setAttribute("aria-pressed", String(b.dataset.style === style));
  }});
  document.querySelectorAll("img[data-stem]").forEach((img) => {{
    const item = DATA.items.find((x) => x.stem === img.dataset.stem);
    if (item) img.src = svgPath(item, style);
  }});
  document.querySelectorAll("a[data-svg-stem]").forEach((a) => {{
    const item = DATA.items.find((x) => x.stem === a.dataset.svgStem);
    if (item) {{
      a.href = svgPath(item, style);
      a.download = item.stem + "_" + style + ".svg";
    }}
  }});
  if (dialog.open && lbIndex >= 0) renderLightbox();
}}

function makeLink(label, href, downloadName) {{
  const a = document.createElement("a");
  a.className = "btn";
  a.textContent = label;
  a.href = href;
  if (downloadName) {{
    a.download = downloadName;
  }} else {{
    a.target = "_blank";
    a.rel = "noopener";
  }}
  return a;
}}

function renderGrid() {{
  const q = filterEl.value.trim().toLowerCase();
  const mode = sortEl.value;
  visibleItems = DATA.items.filter((it) => {{
    if (!q) return true;
    const hay = `${{it.stem}} ${{it.player}} ${{it.board}} score:${{it.score}} ${{it.cause}} ${{it.time}} ${{it.won ? "won" : ""}}`.toLowerCase();
    return hay.includes(q);
  }});
  visibleItems.sort((a, b) => {{
    if (mode === "score") return (b.score - a.score) || (b.mtime - a.mtime);
    if (mode === "oldest") return a.mtime - b.mtime;
    return b.mtime - a.mtime;
  }});

  summaryEl.textContent = `${{visibleItems.length}} of ${{DATA.items.length}} runs · ${{STYLES.length}} aesthetics`;
  gridEl.textContent = "";
  emptyEl.hidden = visibleItems.length > 0;

  visibleItems.forEach((item, idx) => {{
    const card = document.createElement("article");
    card.className = "card";

    const thumbBtn = document.createElement("button");
    thumbBtn.type = "button";
    thumbBtn.className = "thumb-btn";
    thumbBtn.setAttribute("aria-label", `Preview ${{item.stem}} (score ${{item.score}})`);
    thumbBtn.addEventListener("click", () => openLightbox(idx));

    const img = document.createElement("img");
    img.loading = "lazy";
    img.dataset.stem = item.stem;
    img.src = svgPath(item, activeStyle);
    img.alt = `${{item.player}} score ${{item.score}} on ${{item.board}}`;
    thumbBtn.appendChild(img);
    card.appendChild(thumbBtn);

    const meta = document.createElement("div");
    meta.className = "meta";

    const top = document.createElement("div");
    top.className = "meta-top";
    const score = document.createElement("span");
    score.className = "score" + (item.won ? " won" : "");
    score.textContent = item.won ? `Score ${{item.score}} ★ WIN` : `Score ${{item.score}}`;
    const board = document.createElement("span");
    board.className = "pill";
    board.textContent = `${{item.board}} · ${{item.player}}`;
    top.append(score, board);

    const sub = document.createElement("div");
    sub.className = "sub";
    sub.textContent = item.caption;

    const links = document.createElement("div");
    links.className = "links";
    const pngBtn = document.createElement("button");
    pngBtn.type = "button";
    pngBtn.className = "btn";
    pngBtn.textContent = "PNG";
    pngBtn.addEventListener("click", () => downloadPng(item, activeStyle, pngBtn));
    links.appendChild(pngBtn);
    const svgDl = makeLink("SVG", svgPath(item, activeStyle), `${{item.stem}}_${{activeStyle}}.svg`);
    svgDl.dataset.svgStem = item.stem;
    links.appendChild(svgDl);
    if (item.wallpaperHtml) links.appendChild(makeLink("PNG Studio", item.wallpaperHtml));
    if (item.bestHtml) links.appendChild(makeLink("Terminal", item.bestHtml));
    if (item.logTxt) links.appendChild(makeLink("Log", item.logTxt));

    meta.append(top, sub, links);
    card.appendChild(meta);
    gridEl.appendChild(card);
  }});
}}

function openLightbox(index) {{
  lbIndex = index;
  renderLightbox();
  if (!dialog.open) dialog.showModal();
}}

function renderLightbox() {{
  const item = visibleItems[lbIndex];
  if (!item) return;
  lbTitle.textContent = `${{item.player}} — Score ${{item.score}} (${{item.board}}) · ${{item.time || item.stem}}`;
  lbImg.src = svgPath(item, activeStyle);
  lbImg.alt = `${{item.stem}} in ${{activeStyle}} style`;
  lbLinks.textContent = "";
  const lbPng = document.createElement("button");
  lbPng.type = "button";
  lbPng.className = "btn";
  lbPng.textContent = `Download PNG (${{PNG_W}}×${{PNG_H}})`;
  lbPng.addEventListener("click", () => downloadPng(item, activeStyle, lbPng));
  lbLinks.appendChild(lbPng);
  lbLinks.appendChild(makeLink("Download SVG", svgPath(item, activeStyle), `${{item.stem}}_${{activeStyle}}.svg`));
  if (item.wallpaperHtml) lbLinks.appendChild(makeLink("PNG Export Studio", item.wallpaperHtml));
  if (item.bestHtml) lbLinks.appendChild(makeLink("Terminal Screen", item.bestHtml));
  if (item.logTxt) lbLinks.appendChild(makeLink("Run Log", item.logTxt));
}}

document.getElementById("lb-prev").addEventListener("click", () => {{
  if (!visibleItems.length) return;
  lbIndex = (lbIndex - 1 + visibleItems.length) % visibleItems.length;
  renderLightbox();
}});
document.getElementById("lb-next").addEventListener("click", () => {{
  if (!visibleItems.length) return;
  lbIndex = (lbIndex + 1) % visibleItems.length;
  renderLightbox();
}});

// Fallback light-dismiss for browsers without native closedby="any" (e.g., Safari)
if (!("closedBy" in HTMLDialogElement.prototype)) {{
  const outside = (e) => {{
    const r = dialog.getBoundingClientRect();
    return e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom;
  }};
  let pressedOutside = false;
  dialog.addEventListener("pointerdown", (e) => {{ pressedOutside = outside(e); }});
  dialog.addEventListener("pointerup", (e) => {{ if (pressedOutside && outside(e)) dialog.close(); }});
}}

document.addEventListener("keydown", (e) => {{
  if (!dialog.open || e.metaKey || e.ctrlKey || e.altKey) return;
  if (e.key === "ArrowLeft") {{
    e.preventDefault();
    document.getElementById("lb-prev").click();
  }} else if (e.key === "ArrowRight") {{
    e.preventDefault();
    document.getElementById("lb-next").click();
  }} else if (e.key >= "0" && e.key <= "9") {{
    const idx = e.key === "0" ? 9 : Number(e.key) - 1;
    if (STYLES[idx]) setStyle(STYLES[idx].id);
  }}
}});

filterEl.addEventListener("input", renderGrid);
sortEl.addEventListener("change", renderGrid);

function makeToneBar(container) {{
  container.textContent = "";
  TONE_SPECS.forEach((spec) => {{
    const label = document.createElement("label");
    label.append(spec.label + " ");
    const inp = document.createElement("input");
    inp.type = "range";
    inp.min = String(spec.min);
    inp.max = String(spec.max);
    inp.value = String(tone[spec.key]);
    inp.dataset.tone = spec.key;
    inp.addEventListener("input", () => {{
      tone[spec.key] = Number(inp.value);
      applyTone();
    }});
    const out = document.createElement("output");
    out.dataset.toneOut = spec.key;
    out.textContent = tone[spec.key] + spec.unit;
    label.append(inp, out);
    container.appendChild(label);
  }});
  const reset = document.createElement("button");
  reset.type = "button";
  reset.className = "btn";
  reset.textContent = "Reset tone";
  reset.addEventListener("click", () => {{
    for (const spec of TONE_SPECS) tone[spec.key] = spec.def;
    applyTone();
  }});
  container.appendChild(reset);
}}

function applyTone() {{
  document.documentElement.style.setProperty("--tone-filter", currentToneFilter());
  localStorage.setItem(TONE_STORAGE_KEY, JSON.stringify(tone));
  for (const spec of TONE_SPECS) {{
    document.querySelectorAll(`input[data-tone="${{spec.key}}"]`).forEach((el) => {{
      el.value = String(tone[spec.key]);
    }});
    document.querySelectorAll(`output[data-tone-out="${{spec.key}}"]`).forEach((el) => {{
      el.textContent = tone[spec.key] + spec.unit;
    }});
  }}
}}

makeEraButtons(document.getElementById("globalEras"));
makeEraButtons(document.getElementById("lbEras"));
makeToneBar(document.getElementById("globalTone"));
makeToneBar(document.getElementById("lbTone"));
applyTone();
renderGrid();
</script>
</body>
</html>
"""


def build_gallery(outputs_dir, default_style=DEFAULT_WALLPAPER_STYLE, width=WALLPAPER_W, height=WALLPAPER_H):
    """Build a lightweight HTML outputs browser (index.html + cached _gallery/*.svg) for outputs_dir.

    Returns (index_path, count_of_runs)."""
    root = Path(outputs_dir).expanduser().resolve()
    root.mkdir(parents=True, exist_ok=True)
    cache_dir = root / "_gallery"
    cache_dir.mkdir(parents=True, exist_ok=True)

    items = []
    ans_files = sorted(root.glob("*_best.ans"), key=lambda p: p.stat().st_mtime, reverse=True)
    for ans_path in ans_files:
        try:
            text = ans_path.read_text()
        except OSError:
            continue
        s = read_screen(text)
        if s is None or s.cols <= 0 or s.rows <= 0:
            continue
        meta = _parse_ans_meta(ans_path, text, s)
        stem = meta["stem"]
        src_mtime = meta["mtime"]
        for era in WALLPAPER_STYLES:
            svg_file = cache_dir / f"{stem}_{era}.svg"
            js_file = cache_dir / f"{stem}_{era}.svg.js"
            need_svg = not svg_file.exists() or svg_file.stat().st_mtime < src_mtime
            need_js = need_svg or not js_file.exists() or js_file.stat().st_mtime < src_mtime
            if need_svg:
                svg_text = screen_to_art_svg(s, style=era, won=meta["won"], width=width, height=height)
                svg_file.write_text(svg_text)
            elif need_js:
                svg_text = svg_file.read_text()
            if need_js:
                js_file.write_text(f"window.__snakeSvgReady({json.dumps(f'{stem}_{era}')},{json.dumps(svg_text)});\n")
        meta["bestHtml"] = f"{stem}_best.html" if (root / f"{stem}_best.html").exists() else None
        meta["wallpaperHtml"] = f"{stem}_wallpaper.html" if (root / f"{stem}_wallpaper.html").exists() else None
        meta["logTxt"] = f"{stem}.txt" if (root / f"{stem}.txt").exists() else None
        items.append(meta)

    index_path = root / "index.html"
    index_path.write_text(gallery_html(items, default_style=default_style))
    return index_path, len(items)
