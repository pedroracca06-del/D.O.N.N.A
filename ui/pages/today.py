"""ui/pages/today.py -- Today page markup (Pedro, 2026-12-08).

A calm, glanceable "before the open" page. It adds NO backend route and no
provider call: it reads the endpoints the app already serves --
GET /morning-brief, GET /market/calendar, GET /journal/data -- and writes
trades through the existing POST /journal/add.

Sections (top to bottom):
  1. Command center (Pedro's "Jarvis" home-screen layout, dark HUD): top bar
     with the New York clock; left system vitals (today, month, market, rules
     guard gauge, top-3 directives); centre animated NOVA core (2-D canvas
     network, no library); right skills + voice; bottom Ask dock. Reads only
     data the page already has; no new route.
  2. "Right now" -- the current routine block and what comes next
  3. Morning brief + today's news with a suggested day type (Pedro decides)
  4. Rules guard -- today's live trades vs limits Pedro sets (kept in the
     browser); nothing is enforced, it only shows
  5. Routine timeline and Pedro's three setups as checklists, in his words
  6. Trade quick-add (feeds the Journal; this is the record used to test
     his judgment later)
  7. Bot scoreboard -- honest placeholder: the shadow bot runs on Pedro's
     computer and is not connected to this page

Data honesty: every value shown comes from a real endpoint. When one is
unavailable the card says so instead of guessing. The routine block times
are defaults, labelled as such. The trading bot is not touched or read.
"""
TODAY_HTML = '''  <!-- ════════════════════ TODAY ════════════════════ -->
  <div class="page active" id="page-today">
    <div class="vstack">

      <section class="td-hud" id="tdHud" aria-label="NOVA command center">

        <header class="hud-top">
          <div class="hud-brand"><b>NOVA</b><small>/ HOME</small><span>Your trading command center</span></div>
          <div class="hud-nav" id="tdNav" role="group" aria-label="Pages">
            <button type="button" class="on" data-go="today" aria-current="page">Today</button>
            <button type="button" data-go="dashboard">Overview</button>
            <button type="button" data-go="journal">Journal</button>
            <button type="button" data-go="pipeline">Pipeline</button>
            <button type="button" data-go="news">News</button>
            <button type="button" data-go="assistant">Intelligence</button>
            <button type="button" data-go="settings">Settings</button>
          </div>
          <div class="hud-clock" aria-label="New York time"><b id="tdClock">--:--</b><span id="tdDate">—</span></div>
        </header>

        <div class="hud-grid">

          <div class="hud-col hud-left">
            <div class="hud-h">System vitals <small>journal data</small></div>

            <div class="hud-vital">
              <div class="hud-l">Today <small>live trades</small></div>
              <div class="hud-big" id="tdVPnl">—</div>
              <div class="hud-s" id="tdVSub">—</div>
              <div class="hud-spark" id="tdSpToday"></div>
            </div>

            <div class="hud-vital">
              <div class="hud-l">This month <small>live trades</small></div>
              <div class="hud-big" id="tdMPnl">—</div>
              <div class="hud-s" id="tdMSub">—</div>
              <div class="hud-spark" id="tdSpMonth"></div>
            </div>

            <div class="hud-vital">
              <div class="hud-l">Market now</div>
              <div id="tdMarket" class="hud-market">—</div>
            </div>

            <div class="hud-gauge">
              <div class="hud-l">Rules guard <small>losses today</small></div>
              <div class="hud-gnum"><b id="tdGaugeNum">—</b><span id="tdGaugeOf"></span></div>
              <div class="hud-bar" id="tdGaugeBar"></div>
              <div class="hud-s" id="tdVGuard"></div>
            </div>

            <div class="hud-h">Directives <small>top 3</small></div>
            <div class="hud-dirs" id="tdDirs">
              <label><input type="checkbox" id="tdDirC0"><input type="text" id="tdDirT0" maxlength="120" placeholder="First priority"></label>
              <label><input type="checkbox" id="tdDirC1"><input type="text" id="tdDirT1" maxlength="120" placeholder="Second"></label>
              <label><input type="checkbox" id="tdDirC2"><input type="text" id="tdDirT2" maxlength="120" placeholder="Third"></label>
            </div>
          </div>

          <div class="hud-stage" id="tdStage">
            <div class="hud-status" id="tdStatus">· Core · Loading</div>
            <div class="hud-orb" id="tdOrb"><canvas id="tdCoreCanvas" aria-label="NOVA core"></canvas><div class="hud-tip" id="tdTip" hidden aria-hidden="true"></div></div>
            <div class="hud-name">NOVA</div>
            <div class="hud-sub" id="tdOrbSub">Loading</div>
            <div class="hud-ans" id="tdAnswer" hidden aria-live="polite"></div>
            <div class="hud-chips" id="tdChips" aria-hidden="true"><span data-s="idle" class="on">Idle</span><span data-s="working">Working</span><span data-s="error">Error</span></div>
            <button type="button" class="hud-pause" id="tdPause">Pause motion</button>
            <div class="hud-key" id="tdKey"><span><i class="k win"></i>win</span><span><i class="k loss"></i>loss</span><span><i class="k news"></i>news</span><span>every bright star is a real trade, bigger = more money</span><span>orbits, inside out: today, 7 days, 30 days, 3 months, 6 months, older</span><span>hover a star to read it, click to open</span><span>core colour = your rules</span></div>
          </div>

          <div class="hud-col hud-right">
            <div class="hud-h">Skills <small>quick access</small></div>
            <div class="hud-skills">
              <button type="button" id="tdSkPlan">Plan today<i>→</i></button>
              <button type="button" id="tdSkCheck">Pre-trade check<i>→</i></button>
              <button type="button" id="tdSkLog">Log a trade<i>→</i></button>
              <button type="button" id="tdSkReview">Review my trades<i>→</i></button>
              <button type="button" id="tdSkEod">End of day<i>→</i></button>
              <button type="button" id="tdSkAsk">Ask NOVA<i>→</i></button>
            </div>
            <button type="button" class="hud-link" id="tdSkAll">Browse all pages<i>↗</i></button>

            <div class="cp-tv" id="tdTv" aria-label="TradingView companion">
              <div class="hud-h">TradingView <small>your chart, read-only</small></div>
              <div class="cp-line" id="tdTvLine"><i class="cp-dot"></i><span>Checking your PC…</span></div>
              <div class="cp-note" id="tdTvNote" hidden aria-live="polite"></div>
              <div class="hud-skills">
                <button type="button" id="tdTvLevels" data-cp="level_map" disabled>Pull my levels<i>→</i></button>
                <button type="button" id="tdTvAlerts" data-cp="set_alerts" disabled>Set alerts at levels<i>→</i></button>
                <button type="button" id="tdTvBrief" data-cp="chart_brief" disabled>Brief my chart<i>→</i></button>
                <button type="button" id="tdTvClear" data-cp="clear_marks" disabled>Clear NOVA marks<i>→</i></button>
                <button type="button" id="tdTvStats" data-cp="pine_stats" disabled>Show stats on chart<i>→</i></button>
                <button type="button" id="tdTvCheck" data-cp="pine_check" disabled>Check my scripts<i>→</i></button>
                <button type="button" id="tdTvReplayBtn" class="cp-wide" data-cp="replay" aria-expanded="false" aria-controls="tdTvReplay" disabled>Replay practice<i>▾</i></button>
              </div>
              <div class="cp-replay" id="tdTvReplay" hidden>
                <input type="date" id="tdTvDate" aria-label="Day to replay">
                <button type="button" data-cp="replay_start" disabled>Start</button>
                <button type="button" data-cp="replay_step" data-bars="1" disabled>+1 bar</button>
                <button type="button" data-cp="replay_step" data-bars="5" disabled>+5 bars</button>
                <button type="button" data-cp="replay_stop" disabled>Stop</button>
                <div class="cp-fine">Practice on your own chart with bar replay. Nothing is traded.</div>
              </div>
              <div class="cp-out" id="tdTvOut" hidden aria-live="polite"></div>
            </div>
          </div>

        </div>

        <form class="hud-dock" id="tdDock" autocomplete="off">
          <span aria-hidden="true">⌘</span>
          <input type="text" id="tdDockInput" maxlength="400" placeholder="Ask NOVA anything, or tap the mic to talk." aria-label="Ask NOVA">
          <button type="button" class="hud-mic" id="tdVoice" aria-label="Talk to NOVA" aria-pressed="false" data-state="idle" title="Talk to NOVA"><svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="9" y="3" width="6" height="11" rx="3"/><path d="M5 11a7 7 0 0 0 14 0"/><path d="M12 18v3"/></svg><i class="hud-mic-stop" aria-hidden="true"></i></button>
          <button type="submit" id="tdDockGo">Ask</button>
        </form>
        <div class="hud-s hud-vnote" id="tdVoiceNote" hidden></div>

      </section>

      <section class="td-card td-skill" id="tdSkillPanel" hidden aria-live="polite">
        <div id="tdSkillBody"></div>
      </section>

      <section class="td-card td-now" aria-live="polite">
        <div class="td-label">Right now</div>
        <div class="td-now-title" id="tdNowTitle">—</div>
        <div class="td-now-sub" id="tdNowSub">—</div>
        <div class="td-now-next" id="tdNowNext">—</div>
      </section>

      <div class="td-grid">

        <section class="td-card" id="tdBrief">
          <div class="td-label">Morning brief</div>
          <div class="td-body" id="tdBriefBody">Loading…</div>
          <div class="td-label td-gap">News today (ET)</div>
          <div class="td-body" id="tdEvents">Loading…</div>
          <div class="td-daytype" id="tdDayType" hidden></div>
        </section>

        <section class="td-card" id="tdGuard">
          <div class="td-label">Rules guard <span class="td-tag">live trades today</span></div>
          <div class="td-guard-state" id="tdGuardState">—</div>
          <div class="td-stats" id="tdGuardStats"></div>
          <div class="td-limits">
            <label>Stop after losses <input type="number" min="0" step="1" id="tdLimLoss" placeholder="2"></label>
            <label>Max trades <input type="number" min="0" step="1" id="tdLimTrades" placeholder="none"></label>
            <label>Daily loss $ <input type="number" min="0" step="1" id="tdLimUsd" placeholder="none"></label>
          </div>
          <div class="td-note">Shows only; it never blocks a trade. Limits are saved in this browser. 2 losses is Powell's rule, change it to yours.</div>
        </section>

      </div>

      <section class="td-card">
        <div class="td-label">Routine <span class="td-tag">default times, tell me yours</span></div>
        <ol class="td-timeline" id="tdTimeline"></ol>
      </section>

      <section class="td-card">
        <div class="td-label">Your setups, in your words</div>
        <details class="td-det">
          <summary>10 AM reversal</summary>
          <ol>
            <li>Use the 1-minute chart. 10:00 opens and price goes to one side. It may sweep liquidity first.</li>
            <li>Price comes back across the 10:00 opening line. Let it play out; it may or may not take more liquidity.</li>
            <li>Watch price return to the line. Retest and reject, then reject a second time. The second rejection is the entry.</li>
            <li>Stop at a protected level: a fair value gap, the previous swept point, or an OTE range.</li>
            <li>Target the nearest session or swing liquidity. Take whatever reward-to-risk that gives; under about 2:1 he passes.</li>
          </ol>
        </details>
        <details class="td-det">
          <summary>IFVG</summary>
          <ol>
            <li>Liquidity (a high or a low) must be swept. No sweep, no trade.</li>
            <li>A V-shaped recovery, with a fair value gap and a full candle BODY close through it. Wicks do not count.</li>
            <li>Internal liquidity has been taken, and delivery comes from a premium or discount array.</li>
            <li>Two entries: the recovery itself, or the retest of the inverted gap.</li>
            <li>Stop just beyond the swept liquidity. About 50 to 60 points is the most he accepts; around 100 is a pass.</li>
            <li>Target the next liquidity point. 1:1 or 2:1 depending on where the stop is.</li>
          </ol>
        </details>
        <details class="td-det">
          <summary>OTE</summary>
          <ol>
            <li>Price expands away from a session or the previous session, then comes back.</li>
            <li>Entry zone 0.62 to 0.79 of that leg. Check higher timeframes: inside a 30-minute, hourly or 4-hour gap?</li>
            <li>If New York takes a London or Asia high and comes back down, the liquidity is delivered, so look for the short.</li>
            <li>Stop beyond a fair value gap or lows price does not want to break. Price has to prove him wrong.</li>
            <li>Never against the higher timeframe. A major high or higher low taken against the trade flips the bias.</li>
          </ol>
        </details>
        <div class="td-ask">Before every trade: why does price want to go here? What protects my stop? If I get stopped, why?</div>
      </section>

      <section class="td-card" id="tdAdd">
        <div class="td-label">Log a trade <span class="td-tag">saved to your Journal</span></div>
        <form id="tdForm" class="td-form" autocomplete="off">
          <label>Setup
            <select id="tdSetup">
              <option value="POWELL_10AM">10 AM reversal</option>
              <option value="IFVG">IFVG</option>
              <option value="OTE">OTE</option>
              <option value="">Other</option>
            </select>
          </label>
          <label>Market
            <select id="tdTicker"><option>MNQ</option><option>NQ</option><option>MES</option><option>ES</option></select>
          </label>
          <label>Direction
            <select id="tdDir"><option value="LONG">Long</option><option value="SHORT">Short</option></select>
          </label>
          <label>Account
            <select id="tdMode"><option value="LIVE">Live</option><option value="PAPER">Paper</option></select>
          </label>
          <label>Entry <input type="number" step="0.25" id="tdEntry"></label>
          <label>Stop <input type="number" step="0.25" id="tdStop"></label>
          <label>Target <input type="number" step="0.25" id="tdTarget"></label>
          <label>Exit <input type="number" step="0.25" id="tdExit"></label>
          <label>Result $ <input type="number" step="0.01" id="tdPnl" placeholder="or fill Entry and Exit"></label>
          <label>Outcome
            <select id="tdOutcome"><option value="">Auto</option><option value="WIN">Win</option><option value="LOSS">Loss</option><option value="BREAKEVEN">Break even</option></select>
          </label>
          <label class="td-wide">Why (what price wanted, what protected the stop, why stopped)
            <textarea id="tdNotes" rows="3"></textarea>
          </label>
          <div class="td-actions td-wide">
            <button type="submit" id="tdSave">Save trade</button>
            <span class="td-msg" id="tdMsg" role="status"></span>
          </div>
        </form>
      </section>

      <section class="td-card">
        <div class="td-label">Bot scoreboard <span class="td-dim">(shadow, read-only)</span></div>
        <div class="td-body" id="tdBotBody"><span class="td-dim">Checking the shadow bot...</span></div>
      </section>

    </div>
  </div>

'''
