"""Less on Pipeline, Journal and News; deeper black, brighter purple (Pedro, 2026-12-10)."""
from ui.declutter import DECLUTTER_CSS, DECLUTTER_JS
from ui.html import DASHBOARD_HTML as PAGE


def test_pipeline_shows_summary_and_recent_decisions_only():
    assert '#page-pipeline .pl-analytics{display:none!important}' in DECLUTTER_CSS
    assert '#page-pipeline.pl-open .pl-stage{display:block}' in DECLUTTER_CSS
    assert 'function plSummaryRender' in DECLUTTER_JS and "page.classList.add('pl-open')" in DECLUTTER_JS


def test_journal_trade_log_and_charts_are_trimmed():
    for g in ('account', 'outcome', 'instrument', 'regime'):
        assert ':has(#jnfg-%s)' % g in DECLUTTER_CSS
    for hid in ('#jnRail', '.jn-mc-panel', '.jn-dec-panel', '.jn-recent-panel', '.jn-dashboard-side'):
        assert hid in DECLUTTER_CSS
    assert 'charts.appendChild(bd)' in DECLUTTER_JS


def test_news_keeps_summary_headlines_and_macro_week():
    for hid in ('#mkRail', '.mk-field-panel', '.mk-liq-panel', 'mkPulseTitle', 'mkWireTitle', '.mk-calendar-section'):
        assert hid in DECLUTTER_CSS
    assert '#page-news .mk-gx-field{grid-column:1;grid-row:1' in DECLUTTER_CSS
    for kept in ('id="novaMarketSummaryPanel"', 'id="mkTimelineWrap"', 'id="mkNewsBody"', 'id="mkGalaxy"', 'id="mkReadTitle"'):
        assert kept in PAGE


def test_invariants():
    assert chr(92) not in DECLUTTER_JS and 'setInterval(' not in DECLUTTER_JS
    assert PAGE.count('setInterval(') == 7 and PAGE.count('<nav') == 1


def test_pipeline_lives_in_the_journal():
    from ui.html import DASHBOARD_HTML as page
    from ui.declutter import DECLUTTER_JS
    assert 'id="jWorkView-pipeline" data-jview-panel="pipeline"' in page and 'id="jWorkTab-pipeline"' in page
    assert "plView.appendChild(plPage)" in DECLUTTER_JS and "switchJournalView('pipeline')" in DECLUTTER_JS
    assert "'dashboard','pipeline','plans'" in page


def test_news_rows_never_overlap_and_pipeline_never_widens_the_page():
    from ui.declutter import DECLUTTER_CSS
    assert 'grid-template-rows:auto auto!important' in DECLUTTER_CSS
    assert '#page-news .mk-gx-reader{grid-column:2;grid-row:1;height:470px;min-height:0!important;overflow:hidden}' in DECLUTTER_CSS
    assert '#jWorkView-pipeline .pl-strip-frame{overflow-x:auto!important' in DECLUTTER_CSS


def test_reset_all_trades_button_is_back_on_charts():
    from ui.declutter import DECLUTTER_CSS
    assert '#jWorkView-dashboard .jn-dashboard-toolbar{display:flex!important' in DECLUTTER_CSS
    assert '.jn-dashboard-toolbar){display:none' not in DECLUTTER_CSS
