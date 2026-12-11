"""NOVA's final look is Ultra Black (Pedro, 2026-12-11): no purple left on the page."""
import colorsys
import re

from ui.html import DASHBOARD_HTML as PAGE
from ui.ultra_black import ULTRA_BLACK, ultra_black


def _purple(r, g, b):
    h, _l, s = colorsys.rgb_to_hls(r / 255, g / 255, b / 255)
    return 0.62 <= h <= 0.86 and s > 0.12


def test_switch_is_on_and_page_is_black():
    assert ULTRA_BLACK is True
    assert 'html,body{background:#000!important}' in PAGE


def test_no_purple_colours_remain():
    left = []
    for m in re.finditer(r'#([0-9a-fA-F]{6})\b', PAGE):
        t = m.group(1)
        if _purple(int(t[0:2], 16), int(t[2:4], 16), int(t[4:6], 16)):
            left.append(m.group(0))
    for m in re.finditer(r'rgba?\(\s*(\d{1,3})\s*,\s*(\d{1,3})\s*,\s*(\d{1,3})', PAGE):
        if _purple(*map(int, m.groups())):
            left.append(m.group(0))
    assert not left, sorted(set(left))[:20]


def test_greens_reds_and_golds_are_kept():
    src = '#3ddc97 #ff6b6b #f0b446 rgba(61,220,151,.5) #a78bfa rgba(139,92,246,.4) --hud-core:170,120,255; [139,92,246] \'196,170,255\''
    out = ultra_black(src)
    assert '#3ddc97' in out and '#ff6b6b' in out and '#f0b446' in out and 'rgba(61,220,151,.5)' in out
    assert '#a78bfa' not in out and '139,92,246' not in out and '170,120,255' not in out and '196,170,255' not in out


def test_page_invariants():
    assert PAGE.count('setInterval(') == 7 and PAGE.count('<nav') == 1
