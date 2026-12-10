"""The midnight sky is alive: drifting, twinkling stars (Pedro, 2026-12-10)."""
from ui.html import DASHBOARD_HTML as PAGE
from ui.live_sky import LIVE_SKY_CSS, LIVE_SKY_JS


def test_one_sky_canvas_behind_everything():
    assert PAGE.count('id="nvSky"') == 1
    assert PAGE.index('id="nvSky"') < PAGE.index('class="app-shell"')
    assert 'pointer-events:none' in LIVE_SKY_CSS and 'z-index:0' in LIVE_SKY_CSS


def test_moves_with_raf_only_and_pauses_when_hidden():
    assert 'requestAnimationFrame(frame)' in LIVE_SKY_JS and 'setInterval(' not in LIVE_SKY_JS and 'setTimeout(' not in LIVE_SKY_JS
    assert 'document.hidden' in LIVE_SKY_JS and 'visibilitychange' in LIVE_SKY_JS


def test_drift_twinkle_parallax_and_shooting_stars():
    assert 's.x -= LAYERS[s.li].speed * dt' in LIVE_SKY_JS
    assert 'Math.sin(t * s.tw + s.ph)' in LIVE_SKY_JS
    assert "addEventListener('mousemove'" in LIVE_SKY_JS and 'drawShoot' in LIVE_SKY_JS


def test_reduced_motion_gets_a_still_sky_and_static_tiles_hide():
    assert 'prefers-reduced-motion' in LIVE_SKY_JS
    assert 'html.nv-sky-on body::before{display:none' in LIVE_SKY_CSS


def test_page_invariants():
    assert chr(92) not in LIVE_SKY_JS
    assert PAGE.count('setInterval(') == 7 and PAGE.count('<nav') == 1
