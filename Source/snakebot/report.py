"""The best-game picture: saves the best game's final screen as a web page, terminal file,
and optional Impressionist monitor wallpaper (.svg + PNG-exporting .html)."""

import hashlib
import html
import math
import random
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
  #bar {{ position: fixed; right: 18px; bottom: 18px; display: flex; flex-wrap: wrap; gap: 8px;
          opacity: 0.22; transition: opacity .25s ease; }}
  #bar:hover {{ opacity: 0.96; }}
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
  {buttons}
  <button id="dlPng">Download PNG ({width}&times;{height})</button>
</div>
<script>
let currentStyle = "{active_style}";
const stage = document.getElementById("stage");
document.querySelectorAll("button.era").forEach((btn) => {{
  btn.addEventListener("click", () => {{
    const style = btn.dataset.style;
    const tpl = document.getElementById("tpl-" + style);
    if (!tpl) return;
    currentStyle = style;
    stage.innerHTML = tpl.innerHTML;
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
    c.getContext("2d").drawImage(img, 0, 0, {width}, {height});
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
