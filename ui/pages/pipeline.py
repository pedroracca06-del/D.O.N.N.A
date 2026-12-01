"""Decision-pipeline page markup (id="page-pipeline").

DATA HONESTY
The page is a read-only view of GET /api/decision-chain. It renders only the
chain entries and ordered gate records returned by that endpoint. The fixed
"Signal received" and final-decision nodes label the boundaries of the stored
audit record; they do not add an unrecorded rule, agent, vote, or inference.
When no chains exist, the page says so instead of constructing an example.
"""

PIPELINE_HTML = '''  <!-- DECISION PIPELINE -->
  <div class="page" id="page-pipeline" data-pl-state="idle">
    <div class="pl-stack">
      <header class="pl-identity">
        <div>
          <div class="pl-kicker">Mission control / deterministic audit</div>
          <h1>Decision Pipeline</h1>
          <p>Recorded rule checks from the existing decision chain &mdash; not AI reasoning or voting.</p>
        </div>
        <span class="pl-status" id="pipelineStatus" role="status" aria-live="polite">Open the page to load decisions</span>
      </header>

      <div class="pl-analytics">
        <section class="pl-panel pl-funnel-panel" aria-labelledby="pipelineFunnelTitle">
          <div class="pl-section-head">
            <h2 id="pipelineFunnelTitle"><span aria-hidden="true"></span>Decision funnel <small id="pipelineFunnelScope">last 0 recorded decisions</small></h2>
          </div>
          <div class="pl-funnel" id="pipelineFunnel" aria-live="polite">
            <div class="pl-empty"><strong>No decisions recorded yet.</strong><span>Accepted and rejected shares will appear after a decision is recorded.</span></div>
          </div>
        </section>

        <section class="pl-panel pl-reasons-panel" aria-labelledby="pipelineReasonsTitle">
          <div class="pl-section-head">
            <h2 id="pipelineReasonsTitle"><span aria-hidden="true"></span>Why they get rejected <small>by recorded rejection gate</small></h2>
          </div>
          <div class="pl-reasons" id="pipelineReasons" aria-live="polite">
            <div class="pl-empty"><strong>No decisions recorded yet.</strong><span>Rejection gates and their latest recorded reasons will appear here.</span></div>
          </div>
        </section>
      </div>

      <section class="pl-stage" aria-labelledby="pipelineStageTitle">
        <div class="pl-section-head">
          <h2 id="pipelineStageTitle"><span aria-hidden="true"></span>Selected decision <small>recorded gate sequence</small></h2>
          <div class="pl-meta" id="pipelineMeta">No decision selected</div>
        </div>
        <div class="pl-strip-frame">
          <div class="pl-strip" id="pipelineStrip" aria-live="polite">
            <div class="pl-empty"><strong>No decisions recorded yet.</strong><span>The selected decision's recorded gate sequence will appear here.</span></div>
          </div>
        </div>
        <div class="pl-rejection" id="pipelineRejection" hidden></div>
      </section>

      <section class="pl-ledger" aria-labelledby="pipelineLedgerTitle">
        <div class="pl-section-head">
          <h2 id="pipelineLedgerTitle"><span aria-hidden="true"></span>Recent decisions <small>gate by gate</small></h2>
          <span class="pl-count" id="pipelineCount">&mdash;</span>
        </div>
        <div class="pl-list" id="pipelineList" aria-live="polite">
          <div class="pl-empty"><strong>No decisions recorded yet.</strong><span>Time, symbol, direction, grade, gates, and final decision will appear here.</span></div>
        </div>
      </section>
    </div>
  </div>

'''
