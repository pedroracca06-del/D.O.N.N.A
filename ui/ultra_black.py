"""ui/ultra_black.py -- NOVA's final look: Ultra Black (Pedro, 2026-12-11).

Pedro compared "Ultra Black" with "Purple Undertone" side by side and picked Ultra Black as the
final design: pure black, white stars, white/silver accents, green/red kept for P&L.

Rather than editing hundreds of colour literals across the theme layers, the finished page is
passed through ultra_black() once at import time. It finds every purple-hued colour and replaces it
with a neutral grey of the same lightness (very dark purples go deeper, toward pure black). Only
colour syntax is touched:
  * #rgb / #rrggbb hex literals,
  * rgb(...) / rgba(...) calls,
  * CSS custom properties holding a bare "r,g,b" triple (e.g. --hud-core:170,120,255),
  * JS colour arrays [r,g,b] and quoted 'r,g,b' tint strings.
Greens, reds, golds and blues are left alone. Set ULTRA_BLACK = False to get the purple look back.
"""
from __future__ import annotations

import colorsys
import re

ULTRA_BLACK = True

_HUE_LO, _HUE_HI = 0.62, 0.86   # violet / purple / magenta-ish blues


def _is_purple(r: int, g: int, b: int, min_sat: float = 0.12) -> bool:
    h, _l, s = colorsys.rgb_to_hls(r / 255, g / 255, b / 255)
    return _HUE_LO <= h <= _HUE_HI and s > min_sat


def _grey(r: int, g: int, b: int) -> int:
    _h, l, _s = colorsys.rgb_to_hls(r / 255, g / 255, b / 255)
    if l < 0.14:          # backgrounds and panels: deeper, toward pure black
        l *= 0.45
    return round(l * 255)


def _valid(*xs) -> bool:
    return all(0 <= x <= 255 for x in xs)


def _hex(m: re.Match) -> str:
    text = m.group(0)
    t = text[1:]
    if len(t) == 3:
        t = ''.join(c * 2 for c in t)
    r, g, b = int(t[0:2], 16), int(t[2:4], 16), int(t[4:6], 16)
    # purple-tinted greys (text and muted colours) are neutralised too
    if _is_purple(r, g, b, min_sat=0.03):
        v = _grey(r, g, b)
        return '#%02x%02x%02x' % (v, v, v)
    return text


def _triple(m: re.Match, r: str, g: str, b: str, fmt) -> str:
    ri, gi, bi = int(r), int(g), int(b)
    if not _valid(ri, gi, bi) or not _is_purple(ri, gi, bi):
        return m.group(0)
    v = _grey(ri, gi, bi)
    return fmt(v)


_RGB = re.compile(r'(rgba?\(\s*)(\d{1,3})(\s*,\s*)(\d{1,3})(\s*,\s*)(\d{1,3})(\s*[,)])')
_HEXRE = re.compile(r'#(?:[0-9a-fA-F]{6}|[0-9a-fA-F]{3})\b')
_CSSVAR = re.compile(r'(--[\w-]+\s*:\s*)(\d{1,3})(\s*,\s*)(\d{1,3})(\s*,\s*)(\d{1,3})(\s*[;}])')
_ARRAY = re.compile(r'(\[\s*)(\d{1,3})(\s*,\s*)(\d{1,3})(\s*,\s*)(\d{1,3})(\s*\])')
_QUOTED = re.compile(r"(['\"])(\d{1,3}),(\d{1,3}),(\d{1,3})(['\"])")


def ultra_black(html: str) -> str:
    if not ULTRA_BLACK:
        return html
    out = _RGB.sub(lambda m: _triple(m, m.group(2), m.group(4), m.group(6),
                                     lambda v: f'{m.group(1)}{v}{m.group(3)}{v}{m.group(5)}{v}{m.group(7)}'), html)
    out = _CSSVAR.sub(lambda m: _triple(m, m.group(2), m.group(4), m.group(6),
                                        lambda v: f'{m.group(1)}{v}{m.group(3)}{v}{m.group(5)}{v}{m.group(7)}'), out)
    out = _ARRAY.sub(lambda m: _triple(m, m.group(2), m.group(4), m.group(6),
                                       lambda v: f'{m.group(1)}{v}{m.group(3)}{v}{m.group(5)}{v}{m.group(7)}'), out)
    out = _QUOTED.sub(lambda m: _triple(m, m.group(2), m.group(3), m.group(4),
                                        lambda v: f'{m.group(1)}{v},{v},{v}{m.group(5)}'), out)
    out = _HEXRE.sub(_hex, out)
    return out.replace('</style>', 'html,body{background:#000!important}\n</style>', 1)
