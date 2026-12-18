"""The NOVA Companion TradingView indicator: display and notifications only."""
import re

from fastapi.testclient import TestClient

import main
from services.companion_pine import companion_pine


def test_route_serves_the_indicator(monkeypatch):
    monkeypatch.setattr('ui.stats_api.load_journal', lambda: [])
    r = TestClient(main.app).get('/companion/indicator.pine')
    assert r.status_code == 200 and 'indicator("NOVA Companion"' in r.text


def _sample_trades():
    out = []
    for i in range(30):
        out.append({'outcome': 'WIN' if i % 3 else 'LOSS', 'realized_pnl': 200 if i % 3 else -100, 'trade_mode': 'LIVE',
                    'trade_date': '2026-12-%02d' % (1 + i % 9), 'entry_time': '10:%02d' % (i * 3 % 60),
                    'setup_type': 'IFVG' if i % 2 else 'POWELL_10AM', 'direction': 'LONG' if i % 4 else 'SHORT',
                    'confluence_tags': ['LIQUIDITY_SWEEP'] if i % 5 else ['FVG'],
                    'target_reached': 'T1' if i % 3 else 'STOP'})
    return out


def test_odds_panel_is_baked_from_the_journal():
    from services.journal_stats import compute_journal_stats
    stats = compute_journal_stats(_sample_trades(), today='2026-12-10')
    src = companion_pine(stats)
    assert 'your odds ' in src and 'showOdds' in src and 'if barstate.islast and showCard and showStats' in src
    assert '"All trades"' in src and '__CARD' not in src
    assert 'oddsAll = 30' in src and 'oIF_n = 15' in src and 'o10_n = 15' in src
    assert 'var array<float> oIF_slot = array.from(' in src and '__ODDS__' not in src
    assert '(rough, ' in src
    # the stats table sections can each be switched off
    for toggle in ('if showStConf', 'if showStTgt'):
        assert toggle in src, toggle


def test_odds_with_an_empty_journal_say_so():
    src = companion_pine({'as_of': '2026-12-10', 'book': 'LIVE'})
    assert 'oddsAll = 0' in src and 'float oIF_avgW = na' in src and '(noData ? "" : ' in src
    assert 'No closed trades with a setup yet' in src


def test_odds_model_shrinks_small_samples():
    from services.journal_stats import compute_journal_stats
    one = [{'outcome': 'WIN', 'realized_pnl': 100, 'trade_mode': 'LIVE', 'trade_date': '2026-12-01', 'entry_time': '10:05',
            'setup_type': 'IFVG', 'direction': 'LONG'}] + [
           {'outcome': 'LOSS', 'realized_pnl': -100, 'trade_mode': 'LIVE', 'trade_date': '2026-12-02', 'entry_time': '10:05',
            'setup_type': 'OTE', 'direction': 'LONG'} for _ in range(9)]
    o = compute_journal_stats(one)['odds']['setups']['IFVG']
    # 1 win in 1 trade is pulled toward the 10% overall rate, not shown as 100%
    assert o['n'] == 1 and o['p'] < 0.25


def test_htf_bias_and_against_bias_warning():
    src = companion_pine({'as_of': '2026-12-10', 'book': 'LIVE'})
    assert '"4H BULLISH ▲"' in src and '"4H BEARISH ▼"' in src and 'flips below ' in src and 'flips above ' in src
    assert 'evAgainst := htfB != 0 and evDir != htfB' in src and 'against 4H' in src
    # Pedro 2026-12-11: against the 4H is a quiet note, not a ban (scalps need not follow the 4H)
    assert 'your rule: no trade against the 4H' not in src and 'alertcondition(biasFlipped' in src


def test_indicator_is_display_only_and_has_every_part():
    src = companion_pine({'as_of': '2026-12-10', 'book': 'LIVE', 'setups': []})
    assert src.startswith('//@version=6') and 'indicator("NOVA Companion"' in src
    for banned in ('strategy(', 'strategy.entry', 'strategy.order', 'strategy.exit'):
        assert banned not in src
    # two security calls, both non-repainting: the 4H structure and the setup engine
    # 4H bias, the engine, the SMT pair inside the engine, and the 15m ATR for the OTE chop filter
    assert src.count('request.security(') == 8
    assert '"240", f_htf(htfLen), lookahead = barmerge.lookahead_on' in src
    assert 'engEff, f_engine(), lookahead = barmerge.lookahead_on' in src and '[swId[1], swIdx[1]' in src
    for part in ('o10', 'IFVG', 'swept', '4H BULLISH', 'var table card', 'alertcondition('):
        assert part in src, part
    # ta.* calls stay at global scope or in a function body (never inside an if), so they run on every bar
    in_func = False
    for line in src.splitlines():
        if re.match(r'^[A-Za-z_][A-Za-z_0-9]*\(.*\) =>\s*$', line):
            in_func = True
            continue
        if in_func and not line.startswith(' '):
            in_func = False
        if re.search(r'\bta\.', line):
            assert in_func or not line.startswith(' '), line
            if in_func:
                assert not line.startswith('        '), line


def test_same_answer_on_every_timeframe():
    src = companion_pine({'as_of': '2026-12-11', 'book': 'LIVE'})
    # sweeps and setups come from one engine on a fixed timeframe, drawn by time, not by chart bar
    assert 'input.timeframe("5", "Setups and sweeps are read on"' in src
    assert 'xloc = xloc.bar_time' in src
    # the chart-timeframe FVG boxes never create setups
    chart_part = src[src.index('// ---------- FVG and inverse FVG boxes on this chart'):]
    assert 'evCode :=' not in chart_part and 'evDir :=' not in chart_part


def test_sweeps_cover_key_levels_and_1h_swings():
    src = companion_pine({'as_of': '2026-12-11', 'book': 'LIVE'})
    assert 'input.int(3, "Sweep: candles allowed to close back"' in src
    assert 'else if bar_index - kTaken.get(i) >= sweepBars' in src
    for name in ('"PDH"', '"PDL"', '"Asia high"', '"Asia low"', '"London high"', '"London low"',
                 '"NY PM high"', '"NY PM low"', '"1H high"', '"1H low"'):
        assert name in src, name
    assert 'nm + " swept"' in src and 'f_swDraw(sw2Idx, sw2Lvl, sw2Ext, sw2FromT)' in src and 'ta.pivothigh(high, 12, 12)' in src


def test_position_tool_setup_with_tp1_to_tp3():
    src = companion_pine({'as_of': '2026-12-11', 'book': 'LIVE'})
    assert 'f_nm(int i) => kCode.get(i) == 3 ? "OTE" : kCode.get(i) == 2 ? "IFVG" : evName' in src
    assert 'evHits := 2' in src and 'evHits := 3' in src and '\u2713 ' in src
    assert 'riskBox' not in src and 'kT2 = array.from(hAT2, hBT2, hCT2, hDT2, lAT2, lBT2, lCT2, lDT2, evT2)' in src
    assert 'evStop := rbStop' in src
    # setups only in the 08:00-11:30 window; only today's shows on the card
    assert 'inWin' not in src and 'engToday = evCode != 0 and (evDay == etDay or time - evT < 43200000)' in src
    # one card, bigger text by default, adjustable
    assert src.count('table.new(') == 2 and 'var table motto = table.new(mottoAt,' in src and 'input.string("Normal", "Text size"' in src


def test_fvg_boxes_follow_nephew_sam_settings():
    src = companion_pine({'as_of': '2026-12-10', 'book': 'LIVE'})
    assert 'input.int(20, "Length of boxes (bars)"' in src and 'input.int(300, "Max bars back to keep FVGs"' in src
    assert 'extend.right' not in src and 'text_halign = text.align_right' in src
    assert '"FVG"' in src and '"iFVG"' in src and 'g.dead := true' in src and 'gaps.remove(k)' in src


def test_targets_are_unswept_internal_levels_at_least_half_r_away():
    src = companion_pine({'as_of': '2026-12-11', 'book': 'LIVE'})
    assert 'if high > swHs.get(j)' in src and 'if low < swLs.get(j)' in src and 'while swHs.size() > 150' in src
    assert src.index('if high > swHs.get(j)') < src.index('while swHs.size() > 150')
    assert 'minGap = math.abs(ePx - evStop) * 0.5' in src


def test_targets_are_structure_not_a_fixed_r():
    src = companion_pine({'as_of': '2026-12-11', 'book': 'LIVE'})
    # Pedro: "my trading is not a mandatory 2/1 RR, it's based off structure"
    assert 'tg.unshift(close + evDir * 2 * riskE)' not in src and '2 * riskE' not in src
    assert 'if evDir == 1 and not gBull.get(j)' in src and 'pool.push(gBot.get(j))' in src
    assert 'gone = age > 1000' in src and 'ifDir' not in src


def test_setup_box_width_follows_the_chart_timeframe():
    src = companion_pine({'as_of': '2026-12-11', 'book': 'LIVE'})
    # Pedro: "make the tp box tf appropriate" -- fixed width in chart bars, not stretched to the trade's end
    assert 'posLen    = input.int(30, "Length of the setup box (chart bars)"' in src
    assert 'x2 = math.max(x1 + posLen * tfMs, time + 5 * tfMs)' in src
    assert 'x2Now' not in src and 'box.set_right(riskBox' not in src


def test_live_setup_waits_and_finished_setups_stay_faded():
    src = companion_pine({'as_of': '2026-12-11', 'book': 'LIVE'})
    # Pedro (2026-12-11): a live setup stays until its stop or TP1; new signals wait
    assert 'canNew = na(evEntry) or evState != 0' in src
    assert 'if (tenUp or tenDn) and canNew' in src
    # 2026-12-13: IFVG left the 5m engine for the chart's own timeframe (f_ifvLeg)
    assert 'ifClear' not in src and 'evCode := 2' not in src
    # a setup that never reached its stop or TP1 ends the day with no result
    assert 'evState := 4' in src and 'cSt == 4 ? "scratch"' in src
    # finished setups are not deleted: they fade and carry their result, so past days can be judged
    # 2026-12-14: one setup at a time -- gone at the stop / TP1 unless "Keep finished setups" is on
    assert 'for b in nvB' in src and 'label.delete(fTg)' in src and 'oneAtATime = input.bool(true' in src
    assert 'mSt == 1 ? "✗ stopped" : mSt == 4 ? "scratch (BE / no result)"' in src
    assert 'max_labels_count = 500' in src


def test_major_break_against_the_setup_is_a_warning():
    src = companion_pine({'as_of': '2026-12-11', 'book': 'LIVE'})
    # his words: a major high/low taken against the trade flips the bias -> flag it, do not block it
    assert 'if i < 2 or i == 8 or i == 9' in src and 'brkDir := isHi ? 1 : -1' in src
    assert 'evBrk := brkDir == -evDir and not na(brkT) and time - brkT <= 3600000' in src
    assert 'just broke against this trade' in src and 'broke against' in src
    assert 'evAgainst ? cRed' not in src


def test_smt_filter_and_lean_finished_setups():
    src = companion_pine({'as_of': '2026-12-11', 'book': 'LIVE'})
    # Pedro 2026-12-11: "run the bot with a smt filter on" -> setups need SMT against the pair (default MES1!)
    # Pedro 2026-12-11: the filter hid nearly every setup; it is OFF by default, SMT stays a note on the tag
    assert 'smtOn     = input.bool(false' in src and 'input.symbol("CME_MINI:MES1!"' in src
    assert 'smtBull = not na(bL1) and bar_index - bL1 <= 12 and nqL1 < nqL2 and esL1 > esL2' in src
    assert 'smtBear = not na(bH1) and bar_index - bH1 <= 12 and nqH1 > nqH2 and esH1 < esH2' in src
    assert '(not smtOn or (tenUp ? smtBull : smtBear))' in src
    # finished setups keep only the faded boxes and the result tag
    assert 'entLbl' not in src and 'entLine' not in src


def test_asia_session_setups():
    src = companion_pine({'as_of': '2026-12-11', 'book': 'LIVE'})
    # Pedro 2026-12-11: he trades Asia too -> setups also 20:00-02:00 New York (input, on by default)
    assert 'asiaOn    = input.bool(true' in src
    assert 'kzAsia    = input.session("2000-0000", "Asia"' in src and '(asiaOn and not na(time(timeframe.period, kzAsia, tz)))' in src
    # a setup that crosses midnight is not cut off at midnight: 6 hours or the 18:00 session change
    assert 'else if newSess or time - evT >= 21600000' in src


def test_under_one_r_setups_hidden_and_stopped_setups_leave():
    src = companion_pine({'as_of': '2026-12-11', 'book': 'LIVE'})
    # Pedro 2026-12-11: "dont show trade that produce less than a 1/1"
    assert 'rrMin     = input.float(1.0' in src
    assert 'if evCode != 1 and evCode != 4 and (tg.size() == 0 or math.abs(tg.get(0) - ePx) < rrMin * math.abs(ePx - evStop))' in src
    # 2026-12-14: a finished setup stays (marked) until a newer one takes the screen
    assert 'hideEng' not in src and 'keyNow = fI >= 0 ? str.tostring(fI)' in src
    assert 'focusT' not in src
    # the SMT filter is for the shadow bot, off on the chart
    assert 'smtOn     = input.bool(false, "SMT filter (for the shadow bot' in src


def test_nova_keeps_its_own_record_of_every_setup():
    src = companion_pine({'as_of': '2026-12-11', 'book': 'LIVE'})
    # Pedro 2026-12-11: stopped setups leave the chart but stay in NOVA's record on the card
    assert 'rL += 1' in src and 'rR -= 1.0' in src and 'rR += rr1' in src   # each tracker still scores itself
    assert 'Tested 2019-26:' not in src   # removed from the card (Pedro 2026-12-18, clutter)
    assert ' + 2, bgcolor' in src   # two extra card rows: NOVA's record and the OTE record


def test_setup_drawing_starts_at_the_real_entry():
    src = companion_pine({'as_of': '2026-12-11', 'book': 'LIVE'})
    # Pedro 2026-12-11: the box starts when the setup could really be taken (bar after the setup candle)
    assert 'x1 = kT.get(fIdx) + srcMs' in src and 'cShowT = isEng ? entT : selT' in src and 'str.format_time(cShowT, "HH:mm", tz)' in src
    assert 'entT = na(evT) ? na : evT + engMs' in src


def test_ote_runs_on_the_chart_timeframe_on_its_own_track():
    # Pedro 2026-12-12: "ote works on all time frames ... 1 m - 15min" and IFVGs vanished behind OTEs
    src = companion_pine({'as_of': '2026-12-12', 'book': 'PAPER'})
    assert 'oteOn     = input.bool(true' in src and 'oteMin    = input.int(60' in src
    # chart timeframe (not the 5m engine): the "last hour" is 60 minutes on any timeframe
    assert 'oteBars = math.max(2, math.round(oteMin * 60 / timeframe.in_seconds()))' in src
    assert 'f_oteLeg(1)' in src and 'f_oteLeg(-1)' in src and 'f_ote(' not in src
    # OTE no longer takes NOVA's setup slot: the engine only calls IFVG and 10 AM
    assert 'evCode := 3' not in src and 'evName = evCode == 1 ? "10 AM RB" : evCode == 4 ? "RB" : evCode == 2 ? "IFVG" : "none yet"' in src
    # "its the sweep": the 1 takes the low/high of the last hour; no minimum size, no break of structure
    assert 'priorLo = ta.lowest(low, oteBars)[1]' in src and 'dir == 1 ? low < priorLo : high > priorHi' in src
    assert 'if not na(A) and (dir == 1 ? low < A : high > A)' in src
    # entry: into 0.62, closed back between 0.79 and 0.5, in Asia, London or New York
    assert 'held = dir == 1 ? close > l79 and close <= l5 : close < l79 and close >= l5' in src
    # Pedro 2026-12-12: only inside the kill zones, and only off a clear move, not chop -- 2026-12-13: a clear move
    # breaks the last swing before the sweep ("took out swing high", CISD) and is >= 1.5 x the 15m ATR
    assert 'oteWin = f_inKz()' in src and 'rng >= oteDisp * nz(atr15) and mss' in src
    assert 'oteDisp   = input.float(1.5' in src and 'mss = not na(brk) and (dir == 1 ? B > brk : B < brk)' in src
    # a fresh sweep replaces a leg whose own sweep is more than 3 x oteMin old
    assert 'if not na(A) and not sig and newGrab and bar_index - idx > 3 * oteBars' in src
    assert 'kzLon     = input.session("0200-0500"' in src and 'kzNyAm    = input.session("0930-1100"' in src and 'kzNyPm    = input.session("1330-1600"' in src
    # stop never inside the zone; TP1 = the first swing back toward the 0, TP2 = the 0, TP3 = next unswept swing
    assert 'prot = dir == 1 ? math.min(low, l79) : math.max(high, l79)' in src and 'float t2 = B' in src
    # longs and shorts each get their own trade, drawing and record; the card shows the latest
    assert 'f_trk(1, olSig, olStp, olA, olB2, olC3, olIfz, bL or tTr == -1, cL, na, na)' in src and 'f_trk(-1, osSig, osStp, osA, osB2, osC3, osIfz, bS or tTr == 1, cS, na, na)' in src
    assert 'CARD_TOP_ROWS' not in src
    assert 'alertcondition(oteNew, "NOVA: new OTE setup"' in src
    # colours: IFVG / 10 AM black and green like Pedro's position tool; OTE light green and red
    # 2026-12-14 "a bit more noticeable": solid borders, stronger fill
    assert 'border_width = ote ? 1 : 2, bgcolor = ote ? color.new(#f23645, 70) : color.new(#787b86, 78))' in src
    assert 'bgcolor = ote ? color.new(#f23645, 70) : color.new(#787b86, 78)' in src and 'color = color.new(d == 1 ? #089981 : #f23645, 0), textcolor = color.white, size = szSub' in src


def test_ote_stop_choice_and_aval_filters():
    # Pedro 2026-12-12: "Sure" to a stop setting (his protected spot / Aval's beyond 1) and tagging Aval's filters
    src = companion_pine({'as_of': '2026-12-12', 'book': 'PAPER'})
    assert 'oteStop   = input.string("Protected spot", "OTE stop", options = ["Protected spot", "Beyond 1 (Aval)"]' in src
    assert 'stp := deep or oteStop == "Beyond 1 (Aval)" ? A - dir * syminfo.mintick' in src
    # IFVG entries inside the leg that sit in the OTE zone (their break-even gets run), and with the 4H
    assert 'ifv.push(close)' in src and 'ifz := true' in src and 'fz := ifz' in src
    assert 'w4 := htfB == 0 ? 0 : htfB == dir ? 1 : -1' in src
    # its own record row, with the A+ ones (with the 4H + IFVG break-even in the zone) split out
    assert 'rW += 1' in src


def test_ifvg_runs_on_the_chart_like_pedros_model():
    # Pedro 2026-12-13 (screenshots + DodgysDD's inversion videos): sweep, the leg's main FVG closed through,
    # price moves away, retraces into the gap and rejects -> entry; stop beyond the retrace low; kill zones only
    src = companion_pine({'as_of': '2026-12-13', 'book': 'PAPER'})
    assert 'f_ifvLeg(1)' in src and 'f_ifvLeg(-1)' in src
    assert 'ifvOn     = input.bool(true' in src and 'ifvAway   = input.float(2.0' in src
    # the main FVG of the leg into the sweep: the open one nearest the sweep by default, the largest with "Biggest"
    assert 'ifvGap    = input.string("Nearest"' in src and 'options = ["Nearest", "Biggest"]' in src
    assert 'if gT.get(j) - gB.get(j) > best' in src and 'else if na(dT) or (dir == 1 ? gB.get(j) < dB : gT.get(j) > dT)' in src
    assert 'startBar = usePv ? pvBar : bar_index - oteBars' in src
    # inversion = a body close through it; then away, touch, reject
    assert 'if bar_index > aBar and (dir == 1 ? close > dT : close < dB)' in src
    assert 'awayD = math.min(ifvAway * (dT - dB), ifvAwayMx * nz(atr15, 1e9))' in src
    assert 'ent := close' in src   # 2026-12-16: market entry on the tap candle's close, no rejection needed
    assert 'else if ifvOn and touch and oteWin' in src and 'far1 = dir == 1 ? math.min(far0, low) : math.max(far0, high)' in src and 'stp := far1 - dir * syminfo.mintick' in src
    # TP1 = the first swing that pays at least rrMin x the risk
    assert 'math.abs(v - ent) >= rrMin * rk' in src
    # drawn black and green, its own trades, counted in NOVA's record, shown in the setup row
    assert 'f_trk(1, ilSig, ilStp, ilA, ilB2, ilC3, inOteL, bL or tTr == -1, cL, ilBe, ilEnt)' in src and 'f_planLbl(f_nm(fIdx)' in src
    assert 'cName = cCode == 3 ? "OTE" : cCode == 2 ? "IFVG" : evName' in src
    assert 'alertcondition(ifNew, "NOVA: new IFVG setup"' in src
    # odds line plural fixed
    assert '(n == 1 ? " trade)" : " trades)")' in src


def test_chart_stays_clean_by_default():
    # Pedro 2026-12-14: "wayy too messy ... I can barely see the chart with all those Fvg"
    src = companion_pine({'as_of': '2026-12-14', 'book': 'PAPER'})
    # ... "it's not about turning off Fvg ... it's us figuring out a solution to see better": gaps stay, lighter;
    # the card moves out of the newest candles (where setups print) and drops the stats block by default
    assert 'fvgDraw   = input.string("All (like Nephew Sam)"' in src and 'color.new(#089981, 88)' in src
    assert 'cardPos    = input.string("Top right"' in src  # Pedro 2026-12-15: back to the top right and 'showStats  = input.bool(false' in src  # off by default since 2026-12-18 (Pedro: clutter, 7 trades)


def test_live_setup_labels_sit_at_the_entry_candle():
    # Pedro 2026-12-14 "can't even see the set up": price labels were drawn 30 bars ahead, off the right edge
    src = companion_pine({'as_of': '2026-12-14', 'book': 'PAPER'})
    # 2026-12-14 (one setup at a time): one label per setup with entry / stop / TP, at the entry candle
    assert 'fTg := label.new(x1, d == 1 ? math.min(sp, e) : math.max(sp, e), f_planLbl(' in src
    # scored the moment TP1 (success) or the stop is hit; the card shows one setup and one record
    assert 'if tp1Now' in src and 'recOpen' not in src
    assert 'recW' not in src and '"OTE record: "' not in src


def test_one_answer_on_every_chart_and_5m_wins():
    # Pedro 2026-12-14: 3m said OTE short, 1m IFVG long, 5m nothing -> "if 1min tf says short and 5min says long
    # 5m should win"; then "still see different set ups in 15 30min". Setups are read AND scored on 1m and 5m
    # candles whatever chart is open; the 5m one wins.
    src = companion_pine({'as_of': '2026-12-14', 'book': 'PAPER'})
    assert 'tfLo      = input.timeframe("",' in src and 'tfHi      = input.timeframe("5"' in src
    assert 'request.security(syminfo.tickerid, eHi, f_core(false, false, false, false), lookahead = barmerge.lookahead_on)' in src
    assert 'request.security(syminfo.tickerid, eLo, f_loCore(), lookahead = barmerge.lookahead_on)' in src
    # the 1m read asks the 5m read what is live / new: blocks and cancels happen on 1m candles
    assert 'request.security(syminfo.tickerid, eHi, f_hiSay(), lookahead = barmerge.lookahead_on)' in src
    assert 'f_core(hiWins and hLiveS, hiWins and hLiveL, hiWins and hNewS, hiWins and hNewL)' in src
    # 2026-12-14 check: blocking hid his best London OTE longs -> off by default, tagged instead
    assert 'hiWins    = input.bool(false' in src and '⚠ against ' in src
    assert 'if sig and not blocked' in src and '(took or cancel) and not na(E)' in src
    # finished source candles only
    assert '[aSt[1], aH[1], aT0[1]' in src
    # the chart shows the newest live 5m setup, else the newest live 1m one; one drawing
    assert '(hiWins and kP.get(i) > kP.get(fI))' in src and 'if keyNow != fKey' in src
    assert '"  ·  " + cTf' in src


def test_focus_drawing_sits_at_the_setups_own_candle():
    # Pedro 2026-12-14 "why is it not showing": the drawing was placed where the chart noticed the setup
    src = companion_pine({'as_of': '2026-12-14', 'book': 'PAPER'})
    assert 'x1 = kT.get(fIdx) + srcMs' in src and 'box.set_right(fRb, math.max(box.get_right(fRb), time + 5 * tfMs))' in src


def test_hover_tooltips_on_sweeps_and_stopped_setups():
    # Pedro 2026-12-14: "if i hover over it see what set up got sl"
    src = companion_pine({'as_of': '2026-12-14', 'book': 'PAPER'})
    assert 'tooltip = nm + " swept  ·  "' in src
    assert 'label.new(xm, kS.get(i), f_markTxt("✗"' in src and '"\\nstopped " + str.format_time(xm, "HH:mm", tz)' in src


def test_one_alert_covers_every_setup():
    src = companion_pine({'as_of': '2026-12-14', 'book': 'PAPER'})
    assert 'alertcondition(anyNew, "NOVA: any new setup"' in src


def test_winners_leave_a_check_mark_too():
    # Pedro 2026-12-14: the 14:04 IFVG short hit TP1 and vanished; only losers left a mark
    src = companion_pine({'as_of': '2026-12-14', 'book': 'PAPER'})
    assert 'if f_won(si) and not f_won(sxSt.get(i)) and showSetup' in src
    assert 'label.new(xm, kT1.get(i), f_markTxt("✓"' in src and '"\\nTP1 hit " + str.format_time(xm, "HH:mm", tz)' in src


def test_last_setup_stays_until_a_new_one_and_marks_are_readable():
    # Pedro 2026-12-14: "leave a winning or losing setup on screen till a new one comes" + "i dont see even the x"
    src = companion_pine({'as_of': '2026-12-14', 'book': 'PAPER'})
    # nothing live -> the newest setup of any state stays the one on screen
    assert '// nothing live: the setup that was ON SCREEN stays' in src
    # when it finishes it is marked once, boxes stop growing
    assert 'if (mSt == 0 or mSt == 2) and not fDone' in src and '"  ·  then back to entry"' in src
    assert 'evMarked' not in src
    # the marks sit on a solid dark chip, full colour
    assert 'color = color.new(#131722, 0), textcolor = color.new(#f23645, 0)' in src
    assert 'color = color.new(#131722, 0), textcolor = color.new(#22c55e, 0)' in src
    # same label shape as the sweep marks (whose hover works); details can be written on the mark instead
    assert 'markTxt   = input.string("Hover", "✓ / ✗ marks: details on", options = ["Hover", "The mark itself"]' in src
    assert 'style = kDir.get(i) == 1 ? label.style_label_up : label.style_label_down, color = color.new(#131722, 0)' in src


def test_tp1_tp2_tp3_marks_are_back():
    # Pedro 2026-12-14 (replay): "nova doesnt have the tp1 tp2 and tp3 markings anymore"
    src = companion_pine({'as_of': '2026-12-14', 'book': 'PAPER'})
    assert '[st, hits, t0, E, S, T1, T2, T3, w4, fz, rW, rL, rX, rR]' in src
    assert 'kT2 = array.from(hAT2, hBT2, hCT2, hDT2, lAT2, lBT2, lCT2, lDT2, evT2)' in src
    assert 't2 = kT2.get(fIdx)' in src and 't3 = kT3.get(fIdx)' in src
    assert '"TP1 " + f_fmt(tp)' in src and '"TP2 " + f_fmt(t2)' in src and '"TP3 " + f_fmt(t3)' in src
    assert 'line.delete(fL2)' in src and 'label.delete(fG3)' in src
    assert src.count('request.security(') == 8


def test_setup_on_screen_stays_until_its_stop_or_tp1():
    # Pedro 2026-12-14 (replay): the live 14:04 short vanished when the 14:38 long came
    src = companion_pine({'as_of': '2026-12-14', 'book': 'PAPER'})
    assert 'keepOn = not hiWins and fIdx >= 0 and not f_hid(fIdx) and not na(fT0) and kT.get(fIdx) == fT0 and (kSt.get(fIdx) == 0 or kSt.get(fIdx) == 2) and not fDone' in src
    assert 'if not keepOn and not na(ti) and kSt.get(i) == 0' in src
    assert src.index('var int fIdx = -1') < src.index('keepOn = not hiWins')
    # the alert covers every new setup, also one waiting behind a running trade (shown on the card)
    assert 'newOnScreen' not in src and '"⚡ also live: "' in src


def test_tp1_is_the_kill_zone_extreme():
    # Pedro 2026-12-14: "tp1 ... should be nypm session low because it's the low of the actual kill zone,
    # tp2 should be where it shows tp1 and tp3 is right"
    src = companion_pine({'as_of': '2026-12-14', 'book': 'PAPER'})
    assert 'f_kzT(int dir, bool sig, float stp, float t1, float t2, float kx) =>' in src
    # 2026-12-16: superseded for IFVG by structure targets (BE / internal swing / session levels); kept for OTE
    assert '[osA, osB, osC] = f_kzT(-1, osSig, osStp, osT1, osT2, kzL)' in src
    assert '= f_trk(-1, isSig, isStp, isA, isB2, isC3, inOteS, bS or tTr == 1, cS, isBe, isEnt)' in src
    assert 'math.abs(kx - close) >= rrMin * math.abs(close - stp)' in src
    assert 'kT3 = array.from(hAT3, hBT3, hCT3, hDT3, lAT3, lBT3, lCT3, lDT3, evT3)' in src
    assert src.count('request.security(') == 8


def test_after_a_setup_finishes_the_one_shown_stays_not_a_hidden_one():
    # Pedro 2026-12-14: a hidden 14:38 long appeared after the 14:04 short (the one on screen) hit TP1
    src = companion_pine({'as_of': '2026-12-14', 'book': 'PAPER'})
    assert 'if fI < 0 and fIdx >= 0 and not f_hid(fIdx) and not na(fT0) and kT.get(fIdx) == fT0' in src
    assert src.index('if fI < 0 and fIdx >= 0') < src.index('// nothing live: the setup that was ON SCREEN') + 400


def test_todays_odds_from_the_history_research():
    # Pedro 2026-12-14: "history repeating" -> H-CTX1 base rates (MNQ 2019-2026) on the card, rows 5 and 6
    src = companion_pine({'as_of': '2026-12-14', 'book': 'PAPER'})
    assert 'showCtx   = input.bool(false, "Today\'s odds (from 7.5 years of MNQ history)"' in src
    assert 'by 4 PM 88%' in src and 'NY PM takes out the AM high' in src
    assert 'NY beyond London H " + f_fmt(cxLH) + " 78%' in src and 'NY beyond London L " + f_fmt(cxLL) + " 69%' in src
    assert 'by11 ? (b == 0 ? 79 : b == 1 ? 42 : b == 2 ? 20 : 1) : (b == 0 ? 84 : b == 1 ? 56 : b == 2 ? 35 : 7)' in src
    assert 'if sit != ""' in src and '"From 9:30:  "' not in src
    # no PM-direction call: that one was a coin flip in the research
    assert 'PM goes the same way' not in src
    assert src.count('request.security(') == 8


def test_stats_board_on_for_live_and_eval():
    # Pedro 2026-12-15: show his stats board (Live + Eval); NOVA's own line = the 7.5-year truth
    src = companion_pine({'as_of': '2026-12-15', 'book': 'LIVE_EVAL'})
    assert 'showStats  = input.bool(false, "Your stats (Live + Eval' in src
    assert 'YOUR STATS (Live + Eval)' in src and 'as of 12-15' in src
    assert 'heads-ups, not signals' not in src   # the line left the card 2026-12-18


def test_never_reads_a_timeframe_below_the_chart():
    # Pedro 2026-12-15 (replay video): 1m read inside a 3m chart gave different setups every replay
    src = companion_pine({'as_of': '2026-12-15', 'book': 'LIVE_EVAL'})
    assert 'eLo = tfLo == "" or timeframe.in_seconds(tfLo) < timeframe.in_seconds() ? timeframe.period : tfLo' in src
    assert 'hiOn = timeframe.in_seconds(tfHi) > timeframe.in_seconds(eLo)' in src
    assert 'tagLo = f_tfTag(eLo)' in src
    assert 'tfLo,' not in src and 'tfHi,' not in src


def test_no_silly_odds_from_one_or_two_trades():
    # Pedro 2026-12-15: "your odds 98% win +3.99R (rough, 1 trade)"
    src = companion_pine({'as_of': '2026-12-15', 'book': 'LIVE_EVAL'})
    assert 'noData = n < 10 or oddsAll == 0' in src and 'if oddsTxt != ""' in src


def test_each_chart_shows_only_its_own_timeframe():
    # Pedro 2026-12-15: "1m charts only show 1 min, 3 min only 3 min, 5m only 5m" + a quiet "against 5m" warning
    src = companion_pine({'as_of': '2026-12-15', 'book': 'LIVE_EVAL'})
    assert 'showAllTf = input.bool(false, "Also draw 5m setups on 1m / 3m charts' in src
    assert 'f_hid(int i) => (i < 4 and hideHi) or (i == 8 and not engOwn)' in src
    assert 'if not keepOn and not na(ti) and kSt.get(i) == 0 and not f_hid(i) and (fIdx < 0 or na(fT0) or ti > fT0)' in src
    assert 'f_hid(int i) => (i < 4 and hideHi) or (i == 8 and not engOwn)' in src
    assert 'ifNew = (not hideHi and (nHC or nHD)) or nLC or nLD' in src
    assert 'f_vs5(int i)' in src and '⚠ against ' in src


def test_odds_tags_on_each_key_level():
    # Pedro 2026-12-15: "what level would the chart most likely hit when" -> a tag on every key level
    src = companion_pine({'as_of': '2026-12-15', 'book': 'LIVE_EVAL'})
    assert 'showCtxLv = input.bool(false, "... and an odds tag on each key level' in src
    assert 'var array<label> cxLb = array.new<label>()' in src and 'f_cxLbl(int j) =>' in src
    assert 'done = cxTh.get(j) or cxM >= 960 or cxM < 570' in src and 'label.set_text(lb, done ? "" : f_cxLbl(j))' in src


def test_trade_keeps_the_screen_until_it_is_really_done():
    # Pedro 2026-12-15: "it didnt let the trade full tp" -- TP1 is not the end: stop to entry, run to TP2
    src = companion_pine({'as_of': '2026-12-15', 'book': 'LIVE_EVAL'})
    assert '(kSt.get(fIdx) == 0 or kSt.get(fIdx) == 2)' in src
    assert 'TP1 hit  ·  stop now at entry, running to TP2' in src and '✓ TP3  ·  full target' in src and 'then back to entry' in src
    assert 'and not fDone' in src and 'fT3v' not in src and 'mSt == 5 ? "✓ TP3' in src


def test_drawings_change_at_the_next_candle_open_not_a_candle_late():
    # 2026-12-15 sweep H8: values are already from closed candles, so the drawing is made at the entry candle's open
    src = companion_pine({'as_of': '2026-12-15', 'book': 'LIVE_EVAL'})
    assert 'if keyNow != fKey and not holdKey' in src
    assert 'if fIdx >= 0 and not na(fRb) and keyNow == fKey\n' in src
    assert '    if not na(ti) and not f_hid(i)\n' in src and 'xm = time - f_srcMs(i)' in src
    assert 'barstate.isconfirmed and not holdKey' not in src
    assert 'fTxt0 := label.get_text(fTg)' in src and 'label.get_text(fTg) + "\\n✓ TP1 hit' not in src


def test_screen_only_moves_forward_and_leaves_nothing_behind():
    # Pedro 2026-12-15 live: the finished 02:31 short came back after the 04:03 long stopped, and his chart had the
    # old "keep all finished setups" box ticked (504 NOVA labels). The box now means one-at-a-time, so a saved tick is safe.
    src = companion_pine({'as_of': '2026-12-15', 'book': 'LIVE_EVAL'})
    assert 'oneAtATime = input.bool(true' in src and 'showPast  = not oneAtATime' in src
    assert 'and kSt.get(i) == 0 and not f_hid(i) and (fIdx < 0 or na(fT0) or ti > fT0)' in src
    assert 'holdKey = fI < 0 and fIdx >= 0' in src and 'if keyNow != fKey and not holdKey' in src
    assert 'var array<box> nvB = array.new<box>()' in src and 'for b in nvB' in src and 'nvB.push(fRb)' in src
    assert 'nvL.push(fG1)' in src and 'nvN.push(fL2)' in src and 'nvN.push(fL3)' in src


def test_box_stops_growing_once_the_result_is_marked():
    # Pedro 2026-12-15: the 02:31 short box stretched to 07:50 after it had already hit TP3
    src = companion_pine({'as_of': '2026-12-15', 'book': 'LIVE_EVAL'})
    assert 'if (mSt == 0 or mSt == 2) and not fDone' in src


def test_one_trade_record_for_screen_card_and_marks():
    # 2026-12-15 ChatGPT + Claude sweep: the tracker, the drawing and the card could disagree about a trade
    src = companion_pine({'as_of': '2026-12-15', 'book': 'LIVE_EVAL'})
    # targets fixed at entry, on the setup's own candles; TP3 scored by the tracker; why it ended is kept
    assert 'f_tgt(array<float> hs, array<float> ls, int d, float t1, float t2, float t3ref) =>' in src
    assert 'if hits == 2 and not na(T3) and (dir == 1 ? high >= T3 : low <= T3)' in src
    assert 'st := 5' in src and 'st := 6' in src and 'evState := 5' in src and 'evState := 6' in src
    assert 'T2 := t2' in src and 'T3 := t3' in src
    # the open trade is judged before a new one replaces it
    assert 'if not na(E) and (st == 0 or st == 2)\n' in src and 'and not took\n' not in src
    # the 10 AM goes through the same one-setup screen and keeps its TP2 / TP3
    assert 'kT3 = array.from(hAT3, hBT3, hCT3, hDT3, lAT3, lBT3, lCT3, lDT3, evT3)' in src and 'fIdx := fI\n' in src
    # one chance at the 10 AM is used only by an accepted setup
    assert src.index('tenDone := true') > src.index('if evCode != 1 and evCode != 4 and (tg.size() == 0 or math.abs(tg.get(0) - ePx)')
    # 4H at entry: with / against / not set
    assert 'cAgainst = kW4.get(cI) == -1' in src
    # the card never shows a hidden setup
    assert 'if not na(ti) and not f_hid(i) and (cI < 0 or ti > kT.get(cI))' in src


def test_sweep_leftovers_fixed():
    # 2026-12-15 sweep M4-M8, L1-L4
    src = companion_pine({'as_of': '2026-12-15', 'book': 'LIVE_EVAL'})
    assert '"RTH PDH", "RTH PDL"' in src                                     # M4: the research's PDH = 9:30-16:00
    assert 'if i < 2 ? newSess : i < 4 ? asiaStart : i < 6 ? lonStart : pmStart' in src   # M5: re-armed with the level
    assert 'sw2Idx := swIdx' in src and 'if sw2Idx >= 0' in src             # M6: two sweeps on one candle
    assert 'else if tp1Now ? (dir == 1 ? close < E : close > E) : (dir == 1 ? low <= E : high >= E)' in src   # M8
    assert 'tp1Bar ? (evDir == 1 ? close < evEntry : close > evEntry) : (evDir == 1 ? low <= evEntry : high >= evEntry)' in src
    assert 'gNew = barstate.isconfirmed' in src and 'else if not g.inverted and gNew' in src   # L1
    assert 'if hisL.size() > 380' in src and 'f_hisL(label.new(xm, kS.get(i)' in src          # L4
    assert 'oteNowM' not in src and 'recOpen' not in src                     # L3


def test_one_readable_alert_per_new_setup_for_the_webhook():
    # Pedro 2026-12-15: the same ping on the phone, in NOVA Pocket and on the PC -- one TradingView alert
    src = companion_pine({'as_of': '2026-12-15', 'book': 'LIVE_EVAL'})
    assert 'alert(alMsg, alert.freq_once_per_bar)' in src
    assert '"NOVA · " + f_nm(i)' in src and '" · entry " + f_fmt(kE.get(i))' in src
    assert 'if kSt.get(i) == 0 and not f_hid(i)' not in src   # 5m and the 10 AM ping on a 1m chart too
    assert 'anyNew = nHC or nHD or nLC or nLD or nHA or nHB or nLA or nLB or (newSetup and (evCode == 1 or evCode == 4))' in src


def test_5m_setups_reach_the_1m_chart():
    # 2026-12-15: inside the 5m read "the chart" is 5m, so `not hiOn` blocked every 5m setup there (TradingView server
    # check: the 14:25 5m OTE short showed on the 5m chart but never on the 1m chart, and no alert came)
    src = companion_pine({'as_of': '2026-12-15', 'book': 'LIVE_EVAL'})
    assert 'f_core(not hiOn' not in src and 'if not hiOn\n    hAT0 := na' in src and '    hDSt := -1' in src
    assert 'if i != fI and not na(ti) and kSt.get(i) == 0 and (wI < 0 or ti > kT.get(wI))' in src


def test_daily_reminder_on_the_chart():
    src = companion_pine({'as_of': '2026-12-16', 'book': 'LIVE_EVAL'})
    assert '"PATIENCE  |  PERSEVERANCE  |  STRENGTH"' in src and '"Slow progress is better than no progress"' in src
    # the new input comes after every existing one, so Pedro's saved settings stay on the right inputs
    assert src.index('showMotto = input.bool(true') > src.index('showCtxLv = input.bool(')
    assert src[src.index('showMotto = input.bool'):].count('= input.') == 2   # new inputs only ever go at the end


def test_tp_and_stop_show_point_distance():
    """Pedro 2026-12-15: the TP and SL markers say how many points they are from entry."""
    src = companion_pine({'as_of': '2026-12-15', 'book': 'LIVE'})
    assert 'f_pts(a, b) =>' in src
    assert '" (" + f_pts(e, s) + ")"' in src and '" (" + f_pts(t, e) + ")"' in src
    for v in ('tp', 't2', 't3'):
        assert 'f_pts(%s, e)' % v in src
    assert 'f_pts(cE, cS)' in src and 'f_pts(cT1, cE)' in src


def test_card_is_compact():
    """Pedro 2026-12-16: "our dashboard lowk too big and spacious" -- no row only for the flip level, no "need 10" or
    "nothing yet" filler rows; the daily reminder sits in the middle, away from the card."""
    src = companion_pine({'as_of': '2026-12-16', 'book': 'LIVE'})
    assert 'dTxt + biasTxt + (flipTxt == "" ? "" : "   " + flipTxt)' in src
    assert 'table.cell(card, 0, 1,' not in src
    assert 'need 10 of your trades' not in src and 'nothing from the 7.5-year playbook' not in src
    assert 'if oddsTxt != ""' in src
    assert 'position.bottom_center' in src and 'position.top_center' in src


def test_midnight_open_is_a_key_level():
    """Pedro 2026-12-16: "lets add midnight open as a key level" -- swept (armed at 05:00 on price's side), a target, drawn."""
    src = companion_pine({'as_of': '2026-12-16', 'book': 'LIVE'})
    assert 'array.new<float>(12, na)' in src and 'for i = 0 to 11' in src
    assert 'i == 9 ? sw1L : mo' in src and 'moSide := close < mo ? 1 : -1' in src
    assert 'if i < 2 or i == 8 or i == 9' in src          # a close beyond the midnight open is not a "major break"
    assert 'pool = array.from(pdH, pdL, aH, aL, lH, lL, pmH, pmL, sw1H, sw1L, mo)' in src
    assert 'k == 9 ? "1H low" : "Midnight open"' in src
    assert 'cHs.push(cMo)' in src and 'cLs.push(cMo)' in src
    assert src[src.index('showMo = input.bool'):].count('= input.') == 1   # appended last: saved settings keep their slots
    assert '"Midnight open " + f_fmt(moPx)' in src


def test_strategy_changes_2026_12_16():
    """Pedro 2026-12-16: window from 9:45; IFVG main and the 10 AM RB (the shadow bot's rules) second; OTE a filter;
    IFVG outside the kill zones marked grey (watch only); honest tested numbers on the card; risk per micro."""
    src = companion_pine({'as_of': '2026-12-16', 'book': 'LIVE'})
    assert 'input.session("0930-1100", "New York AM"' in src and 'amFrom = 585' in src
    assert 'hour(time_close, tz) * 60 + minute(time_close, tz) >= amFrom' in src   # trades from 09:45 inside the 09:30 kill zone
    # 10 AM RB = H-027 RB model
    assert 'for lv in array.from(pdL, aL, lL, onL, preL, r9L, pdH, aH, lH, onH, preH, r9H)' in src
    assert 'math.min(open, close) - low >= math.max(body, 2.0)' in src
    assert 'if not tenL and close >= o10 + 1 and runL <= o10 - 5' in src
    assert 'rbLoLv < o10 and tTr != -1 and sd >= 4 and sd <= 60' in src
    assert 'evT1 := ePx + evDir * 2 * r1' in src and 'evT2 := dol' in src
    # OTE is a filter: no OTE setups, an "in OTE" tag on IFVG
    assert 'oteAsSetup = false' in src and 'if oteOn and oteAsSetup and iz' in src
    assert 'in OTE ✓' in src and 'f_oteTag(fIdx)' in src and 'f_oteTag(i) + " · entry "' in src
    # outside the kill zones: grey, watch only, not tracked
    assert 'outside kill zone · watch only' not in src and 'if ifvOn and touch and rej and not oteWin' not in src   # removed again, clutter
    assert '" risk a micro"' in src



def test_ifvg_targets_from_structure():
    """Pedro 2026-12-16: "make market prove itself" -- BE at the first internal liquidity, TP1 the next internal swing
    (>= rrMin x risk), TP2 / TP3 the next session levels; no grey markers outside the kill zones."""
    src = companion_pine({'as_of': '2026-12-16', 'book': 'LIVE'})
    assert 'f_sessLv() =>' in src and 'array.from(pdHs, pdLs, asH, asL, loH, loL, amH, amL, pmHs, pmLs, moS)' in src
    assert 'var array<float> ivA = array.new<float>()' in src and 'ivA.push(p2)' in src
    assert 'if na(t1) and math.abs(v - ent) >= rrMin * rk' in src and 'be := ins.get(0)' in src
    assert '[sig, stp, zT, zB, t1, t2, outKz, t3, be, ent]' in src
    assert 'ilB2 = na(ilT2) ? f_bey(cHs, 1, ilA) : ilT2' in src
    assert 'f_trk(int dir, bool sig, float stp, float t1, float t2, float t3, bool ifz, bool blocked, bool cancel, float be, float ent) =>' in src
    assert 'st := beOn ? 4 : 1' in src and 'S := E' in src
    assert '[ilA, ilB, ilC] = f_kzT(1, ilSig' not in src


def test_card_shows_break_even():
    """Pedro 2026-12-16 ("stop is at the high ??", card showed stop = entry, 0 pts): after the BE move the card says so."""
    src = companion_pine({'as_of': '2026-12-16', 'book': 'LIVE'})
    assert '"   stop at entry (BE)"' in src


def test_ifvg_entry_inside_the_gap_stop_past_the_swing():
    """Pedro 2026-12-16 (9:41 short): "stop should be right there and entry inside the ifvg"."""
    src = companion_pine({'as_of': '2026-12-16', 'book': 'LIVE'})
    assert 'touch = bar_index > armBar and (dir == 1 ? low <= dT : high >= dB)' in src
    assert 'ent := close' in src and 'failed = dir == 1 ? close < dB : close > dT' in src
    assert 'far1 = dir == 1 ? math.min(far0, low) : math.max(far0, high)' in src and 'stp := far1 - dir * syminfo.mintick' in src
    assert 'E := e0' in src and 'if not na(ent) and ent != close and (dir == 1 ? low <= S : high >= S)' in src


def test_ifvg_only_with_the_1h_trend():
    """Pedro 2026-12-18: NOVA kept calling IFVG shorts in a clear uptrend. Against a clear 1H trend -> not called (H-030)."""
    src = companion_pine({'as_of': '2026-12-18', 'book': 'LIVE'})
    assert '[tTr, tSH, tSL] = request.security(syminfo.tickerid, "60", f_htf(2), lookahead = barmerge.lookahead_on)' in src
    assert 'inOteL, bL or tTr == -1, cL, ilBe, ilEnt)' in src and 'inOteS, bS or tTr == 1, cS, isBe, isEnt)' in src
    assert 'olIfz, bL or tTr == -1, cL, na, na)' in src and 'osIfz, bS or tTr == 1, cS, na, na)' in src
    assert '"1H UP ▲  ·  "' in src and '"1H DOWN ▼  ·  "' in src
    # declared before f_core reads it
    assert src.index('[tTr, tSH, tSL]') < src.index('f_core(bool bL')


def test_ten_am_protected_stop_dol_target_and_open_limit():
    """Pedro 2026-12-18 (H-031): stop past the protected higher low, TP1 2R then the DOL, the 10:00 open as the limit."""
    src = companion_pine({'as_of': '2026-12-18', 'book': 'LIVE'})
    assert 'hlL := newLo ? na : math.min(nz(hlL, low), low)' in src and 'pL = (na(hlL) ? runL : hlL) - syminfo.mintick' in src
    assert 'pH = (na(hlH) ? runH : hlH) + syminfo.mintick' in src and 'rbStop := pL' in src and 'rbStop := pH' in src
    assert 'runL - syminfo.mintick' not in src
    assert 'if na(dol) and math.abs(v - ePx) >= r1' in src and 'else if math.abs(dol - ePx) < 2 * r1' in src
    assert '"  ·  or limit at the 10:00 open " + f_fmt(o10c)' in src
    assert src.index('var float o10c = na') < src.index('or limit at the 10:00 open')


def test_ifvg_stop_is_3_to_60_points():
    """Pedro 2026-12-18: NOVA drew a 5m IFVG long with a 146-pt stop. Tested range (H-030) is 3-60 pts."""
    src = companion_pine({'as_of': '2026-12-18', 'book': 'LIVE'})
    assert 'if rk >= 3 and rk <= 60\n                    sig := true\n                else\n                    A := na' in src


def test_clutter_cut_and_ten_am_limit_at_the_open():
    """Pedro 2026-12-18: key-level sweep tags only, finished setups cleared at the next kill zone, odds / stats off by
    default; 10 AM: a limit at the 10:00 open when the market stop is over 60 pts (H-032)."""
    src = companion_pine({'as_of': '2026-12-18', 'book': 'LIVE_EVAL'})
    assert 'if swIdx != 8 and swIdx != 9' in src and 'if sw2Idx >= 0 and sw2Idx != 8 and sw2Idx != 9' in src
    assert 'if fDone and not showPast and not na(fRb) and (kzHm == 1200 or kzHm == 120 or kzHm == 570 or kzHm == 810)' in src
    assert 'showOdds   = input.bool(false,' in src
    assert 'else if not na(rbLoLv) and rbLoLv < o10 and tTr != -1 and o10 - pL >= 4 and o10 - pL <= 60' in src
    assert 'else if not na(rbHiLv) and rbHiLv > o10 and tTr != 1 and pH - o10 >= 4 and pH - o10 <= 60' in src
    assert 'if penL and low <= o10 - syminfo.mintick' in src and 'tenPx := o10' in src
    assert 'if not na(tenPx)\n        ePx := tenPx' in src
    # the limit fill is checked before a new signal on the same candle, and only until 11:00
    assert src.index('if penL and low <= o10') < src.index('if show10 and not na(o10) and nowM >= 600')
    assert src.index('if nowM >= 590 and nowM < 660') < src.index('if penL and low <= o10')


def test_ten_am_not_against_the_1h_trend():
    """Pedro 2026-12-18: NOVA called a 10 AM short in a 1H uptrend. H-032b: not against the 1H trend."""
    src = companion_pine({'as_of': '2026-12-18', 'book': 'LIVE_EVAL'})
    assert 'if not na(rbLoLv) and rbLoLv < o10 and tTr != -1 and sd >= 4 and sd <= 60' in src
    assert 'if not na(rbHiLv) and rbHiLv > o10 and tTr != 1 and sd >= 4 and sd <= 60' in src
    assert src.index('[tTr, tSH, tSL]') < src.index('f_engine() =>')


def test_rb_setups_and_old_highs_for_the_ten_am():
    """Pedro 2026-12-18: NOVA calls RB setups (no RB boxes -- he has an RB indicator); the 10:05 RB on the London HIGH
    (swept from above) is a 10 AM long."""
    src = companion_pine({'as_of': '2026-12-18', 'book': 'LIVE_EVAL'})
    assert 'for lv in array.from(pdL, aL, lL, onL, preL, r9L, pdH, aH, lH, onH, preH, r9H)' in src
    assert 'showRb' not in src and 'rbBoxes' not in src
    assert 'for lv in array.from(pdL, aL, lL, pmL, mo, pdH, aH, lH, pmH)' in src
    assert 'if f_inKz() and not (nowM >= 590 and nowM < 660) and na(rbE) and not rbGo' in src
    assert 'else if rbGo and canNew\n        evCode := 4' in src
    assert 'evCode == 4 ? "RB"' in src and 'if evCode == 1 or evCode == 4' in src
    assert '(newSetup and (evCode == 1 or evCode == 4))' in src


def test_ifvg_continuation_is_part_of_ifvg():
    """Pedro 2026-12-18: DodgysDD's IFVG continuation -- with the 1H trend, a pullback taking the last internal swing
    low (high) arms the same IFVG (gap closed through, then the tap)."""
    src = companion_pine({'as_of': '2026-12-18', 'book': 'LIVE_EVAL'})
    assert 'contSw = tTr == dir and not na(stopPv) and (dir == 1 ? low < stopPv : high > stopPv)' in src
    assert 'priorSw = not na(priorX) and (dir == 1 ? low < priorX : high > priorX)' in src
    assert 'if not sig and not outKz and (priorSw or contSw)' in src and 'cont := contSw and not priorSw' in src
    # Pedro 2026-12-18 (14:42 long, "A and B"): continuation enters on the inversion close, stop under the rejected FVG
    assert 'armBar := cont ? bar_index - 1 : bar_index' in src and 'if armed and bar_index > armBar' in src
    assert 'if sB.get(j) <= A and sT.get(j) >= A' in src
    assert 'far0 = cont ? (na(supE) ? A : (dir == 1 ? math.min(supE, A) : math.max(supE, A))) : swOk ? armPv : (dir == 1 ? dB : dT)' in src
    assert src.index('var float stopPv = na') < src.index('contSw = ')


def test_ten_am_dol_is_the_ny_am_high():
    """Pedro 2026-12-18: the 10 AM long's DOL is the NY AM high (the highs swept before the drop), not PDH."""
    src = companion_pine({'as_of': '2026-12-18', 'book': 'LIVE_EVAL'})
    assert 'amX = evDir == 1 ? math.max(nz(r9H, high), nz(runH, high)) : math.min(nz(r9L, low), nz(runL, low))' in src
    assert 'if evCode == 1 and (evDir == 1 ? amX > ePx : amX < ePx) and math.abs(amX - ePx) >= r1' in src


def test_ten_am_and_rb_targets_are_unswept():
    """Pedro 2026-12-18: "nova was targetting a high already swept" -- 10 AM / RB targets at or beyond the day's high
    (low) since 18:00 only."""
    src = companion_pine({'as_of': '2026-12-18', 'book': 'LIVE_EVAL'})
    assert 'dHi := math.max(nz(dHi, high), high)' in src
    assert '((evCode != 1 and evCode != 4) or (evDir == 1 ? v >= dHi : v <= dLo))' in src
