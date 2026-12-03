"""Mission-control Market News markup.

The first viewport mirrors the approved Packet H command board. Existing DOM
targets remain below the fold (or in the hidden legacy block) so the shared
refresh loops and renderer contracts continue to work unchanged.
"""

MARKET_NEWS_HTML = '''  <!-- MARKET NEWS -->
  <div class="page" id="page-news">
    <div class="mk-wrap">
      <header class="mk-id">
        <div class="mk-id-left">
          <h1 class="mk-title">Market News</h1>
          <span class="mk-fresh connecting" id="mkFresh">Connecting&hellip;</span>
          <span class="mk-clock" id="mkClock">&mdash;</span>
        </div>
        <button class="mk-action" id="novaMarketSummaryBtn" type="button"
                onclick="generateMarketSummary()"
                aria-expanded="false" aria-controls="novaMarketSummaryPanel"
                aria-label="Generate a NOVA market summary">Generate NOVA summary</button>
      </header>

      <div class="mk-summary" id="novaMarketSummaryPanel" hidden>
        <div class="mk-sum-head">NOVA Market Summary</div>
        <div class="mk-sum-body" role="status" aria-live="polite">
          <div id="novaMarketSummaryLoading" style="display:none">Generating summary&hellip;</div>
          <div id="novaMarketSummaryText" style="display:none"></div>
          <div id="novaMarketSummaryError" style="display:none"></div>
        </div>
      </div>

      <section class="mk-rail" id="mkRail" aria-label="Session and risk posture">
        <div class="mk-cell"><div class="mk-ck"><i class="neutral"></i>Session</div><div class="mk-cv" id="mkSession">&mdash;<small id="mkSessionSub"></small></div></div>
        <div class="mk-cell"><div class="mk-ck"><i class="green"></i>Macro risk</div><div id="mkMacroRisk"><span class="mk-badge none">&mdash;</span></div><small class="mk-kpi-note" id="mkMacroNote"></small></div>
        <div class="mk-cell"><div class="mk-ck"><i></i>Headline risk</div><div id="mkHeadlineRisk"><span class="mk-badge none">&mdash;</span></div><small class="mk-kpi-note" id="mkHeadlineNote"></small></div>
        <div class="mk-cell"><div class="mk-ck"><i></i>Market risk</div><div id="mkMarketRisk"><span class="mk-badge none">&mdash;</span></div><small class="mk-kpi-note" id="mkMarketNote"></small></div>
        <div class="mk-cell"><div class="mk-ck"><i class="neutral"></i>Event phase</div><div class="mk-cv mk-cv-sm" id="mkEventPhase">&mdash;</div><small class="mk-kpi-note" id="mkEventNote"></small></div>
        <div class="mk-cell"><div class="mk-ck"><i></i>Next event</div><div class="mk-cv mk-cv-sm" id="mkNextEventCount">&mdash;</div><small class="mk-kpi-note" id="mkNextEvent">&mdash;</small></div>
      </section>

      <div class="mk-packet-q" aria-label="Scanner and market calendar">
        <section class="mk-panel mk-scanner" aria-labelledby="mkScannerTitle">
          <div class="mk-ph"><h2 id="mkScannerTitle">NOVA Scanner</h2><span class="mk-sub" id="mkScannerAsOf">Not loaded</span></div>
          <div class="mk-scanner-head"><span class="mk-badge none" id="mkScannerBias">&mdash;</span><strong id="mkScannerHeadline">Scanner not configured or no scan yet.</strong></div>
          <div class="mk-scanner-grid">
            <div><h3>Movers</h3><div id="mkScannerMovers" class="mk-scanner-list"></div></div>
            <div><h3>Themes</h3><div id="mkScannerThemes" class="mk-scanner-list"></div></div>
            <div><h3>Watch next</h3><div id="mkScannerWatch" class="mk-scanner-list"></div></div>
          </div>
          <div class="mk-scanner-foot"><span id="mkScannerSpend">$0.00 / $1.00</span><button class="mk-action" id="mkScannerRun" type="button" onclick="runMarketScanner()">Run now</button></div>
          <div class="mk-inline-status" id="mkScannerStatus" role="status" aria-live="polite"></div>
        </section>

        <section class="mk-panel mk-calendar-q" aria-labelledby="mkCalendarQTitle">
          <div class="mk-ph"><h2 id="mkCalendarQTitle">Market calendar</h2><span class="mk-sub">official sources &middot; next 7 days</span></div>
          <div class="mk-source-dots" id="mkCalendarSources" aria-label="Calendar source status"></div>
          <div class="mk-calendar-lanes" id="mkCalendarLanes">
            <section><h3>Official</h3><div data-calendar-lane="official"></div></section>
            <section><h3>Earnings</h3><div data-calendar-lane="earnings"></div></section>
            <section><h3>IPOs</h3><div data-calendar-lane="ipo"></div></section>
            <section><h3>Dividends</h3><div data-calendar-lane="dividend"></div></section>
          </div>
        </section>
      </div>

      <div class="mk-command-grid mk-gx">
        <section class="mk-panel mk-gx-field" aria-labelledby="mkGxTitle">
          <div class="mk-ph mk-gx-head"><h2 id="mkGxTitle">News field</h2><span class="mk-sub">every star is one item NOVA read this cycle &middot; grouped by what it moves</span><span class="mk-sub mk-gx-meta" id="mkGxMeta">&mdash;</span></div>
          <canvas class="mk-gx-canvas" id="mkGalaxy" role="img" aria-label="News field: every item NOVA read this cycle, grouped by what it moves. The Now reading panel lists the same items as text."></canvas>
          <div class="mk-focus mk-gx-focus" id="mkFieldFocus"></div>
          <div class="mk-gx-empty" id="mkGxEmpty" hidden></div>
          <div class="mk-gx-legend" aria-hidden="true"><span><i class="c"></i>item</span><span><i class="g"></i>high impact</span><span><i class="u"></i>up move</span><span><i class="d"></i>down move / risk</span><span>brighter = newer &middot; size = impact &middot; click a star to read it</span></div>
        </section>

        <section class="mk-panel mk-gx-reader" aria-labelledby="mkReadHead">
          <div class="mk-ph"><h2 id="mkReadHead">Now reading</h2><span class="mk-sub mk-gx-src" id="mkReadSrc"></span></div>
          <div class="mk-gx-tags" id="mkReadTags"></div>
          <div class="mk-gx-title" id="mkReadTitle">Waiting for the first data cycle&hellip;</div>
          <div class="mk-gx-prog"><span id="mkReadN"></span><span class="bar"><i id="mkReadBar"></i></span><span id="mkReadCycle"></span></div>
          <div class="mk-gx-body" id="mkReadBody"></div>
          <div class="mk-gx-feeds" id="mkReadFeeds"></div>
          <div class="mk-gx-stream"><div class="mk-ph"><h2>Thought stream</h2><span class="mk-sub">NOVA wire &middot; ET</span></div><div class="mk-gx-log" id="mkStream" role="log" aria-live="off"></div></div>
        </section>

        <section class="mk-panel mk-field-panel" aria-labelledby="mkFieldTitle">
          <div class="mk-ph"><h2 id="mkFieldTitle">Cross-asset field</h2><span class="mk-sub" id="mkFieldMeta">&mdash;</span></div>
          <div class="mk-field" id="mkField" aria-live="polite"><div class="mk-skel-rows"><i></i><i></i><i></i></div></div>
        </section>

        <section class="mk-panel mk-tl" id="mkTimelineWrap" aria-labelledby="mkTimelineTitle">
          <div class="mk-tl-head"><h2 id="mkTimelineTitle">Macro week</h2><span class="mk-tl-meta" id="mkTimelineMeta">&mdash;</span></div>
          <div id="mkTimeline"><div class="mk-skel-rows"><i></i></div></div>
        </section>

        <section class="mk-panel mk-liq-panel" aria-labelledby="mkLiquidityTitle">
          <div class="mk-ph"><h2 id="mkLiquidityTitle">NQ liquidity</h2><span class="mk-sub" id="mkLiquidityMeta">&mdash;</span></div>
          <div class="mk-liq" id="mkLiquidityMap"></div>
        </section>
      </div>

      <div class="mk-below" aria-label="Detailed market intelligence">
        <section class="mk-panel mk-news" aria-labelledby="mkNewsTitle">
          <div class="mk-breaking-wire" id="mkBreakingWire" aria-live="polite"><span>Live wire</span><strong>Waiting for the latest verified market-moving headline&hellip;</strong></div>
          <div class="mk-ph"><h2 id="mkNewsTitle">What is moving markets now</h2><span class="mk-sub" id="mkNewsMeta">&mdash;</span></div>
          <div id="mkNewsBody"><div class="mk-skel-rows"><i></i><i></i><i></i></div></div>
        </section>

        <section class="mk-panel mk-pulse" aria-labelledby="mkPulseTitle">
          <div class="mk-ph"><h2 id="mkPulseTitle">Cross-asset table</h2><span class="mk-sub" id="mkPulseMeta">&mdash;</span></div>
          <div class="mk-pulse-body" id="mkPulseBody"><div class="mk-skel-rows"><i></i><i></i></div></div><div class="mk-foot" id="mkPulseFoot"></div>
        </section>

        <section class="mk-panel mk-struct" aria-labelledby="mkStructTitle">
          <div class="mk-ph"><h2 id="mkStructTitle"><span id="mkStructSym">NQ</span> &middot; market structure</h2><span class="mk-switch" role="group" aria-label="Instrument"><button type="button" data-mk-sym="NQ" aria-pressed="true">NQ</button><button type="button" data-mk-sym="ES" aria-pressed="false">ES</button></span></div>
          <div id="mkStructBody"><div class="mk-skel-rows"><i></i><i></i></div></div>
        </section>

        <section class="mk-panel mk-vol" aria-labelledby="mkVolTitle">
          <div class="mk-ph"><h2 id="mkVolTitle">Volatility &amp; direction</h2><span class="mk-sub" id="mkVolMeta">&mdash;</span></div>
          <div id="mkVolBody"><div class="mk-skel-rows"><i></i><i></i></div></div>
        </section>
        <div class="mk-prov" id="mkProv" aria-label="Data sources"></div>
      </div>
    </div>

    <div id="mkLegacy" hidden aria-hidden="true">
        <section class="mk-panel mk-wire-panel" aria-labelledby="mkWireTitle">
          <div class="mk-ph"><h2 id="mkWireTitle">NOVA wire</h2><span class="mk-sub">headlines &middot; levels &middot; risk &middot; calendar</span></div>
          <div class="mk-wire" id="mkWire" role="log" aria-live="polite" aria-relevant="additions text"></div>
        </section>

        <section class="mk-panel mk-drivers-panel" aria-labelledby="mkDriversTitle">
          <div class="mk-ph"><h2 id="mkDriversTitle">Index drivers</h2><span class="mk-sub">engine</span></div>
          <div id="mkDrivers"></div>
        </section>
      <div class="news-futures-track" id="newsFuturesTrack"></div>
      <div class="index-tiles" id="indexTiles">
        <div class="index-tile"><button class="tile-edit-btn" tabindex="-1" aria-hidden="true" title="Change symbol">&#9998;</button><div class="index-tile-name">NQ</div><div class="index-tile-val">&mdash;</div><div class="index-tile-chg">&mdash;</div></div>
        <div class="index-tile"><button class="tile-edit-btn" tabindex="-1" aria-hidden="true" title="Change symbol">&#9998;</button><div class="index-tile-name">ES</div><div class="index-tile-val">&mdash;</div><div class="index-tile-chg">&mdash;</div></div>
        <div class="index-tile"><button class="tile-edit-btn" tabindex="-1" aria-hidden="true" title="Change symbol">&#9998;</button><div class="index-tile-name">VIX</div><div class="index-tile-val">&mdash;</div><div class="index-tile-chg">&mdash;</div></div>
        <div class="index-tile"><button class="tile-edit-btn" tabindex="-1" aria-hidden="true" title="Change symbol">&#9998;</button><div class="index-tile-name">DXY</div><div class="index-tile-val">&mdash;</div><div class="index-tile-chg">&mdash;</div></div>
        <div class="index-tile"><button class="tile-edit-btn" tabindex="-1" aria-hidden="true" title="Change symbol">&#9998;</button><div class="index-tile-name">GOLD</div><div class="index-tile-val">&mdash;</div><div class="index-tile-chg">&mdash;</div></div>
      </div>
      <div id="sidebarEconCalendar2"></div><div id="breakingTickerTrack"></div><div id="newsList"></div>
      <span id="sidebarMacroRisk" class="risk-badge risk-medium">MEDIUM</span><span id="sidebarHeadlineRisk" class="risk-badge risk-medium">MEDIUM</span><span id="sidebarMarketRisk" class="risk-badge risk-medium">MEDIUM</span><span id="sidebarEventPhase">&mdash;</span><div id="sidebarNextEvent">&mdash;</div><div id="moversGainers"></div><div id="moversLosers"></div>
    </div>
  </div>
'''
