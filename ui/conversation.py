"""NOVA conversation mode: an orb docked on every page plus a conversation drawer.

Hands-free: click the orb once, NOVA listens, notices when you stop talking,
answers (text first, then voice), and listens again. Speaking over NOVA
interrupts it. Reuses the existing /assistant/transcribe, /assistant/command,
/assistant/chat and /assistant/speak routes and the existing confirm-before-save
flow for journal commands; adds no new routes and no setInterval.

Constraint of the composed page: these are plain (non-raw) Python strings, so
the JavaScript below contains no backslashes and no triple quotes.
"""

CONVERSATION_HTML = '''
  <div class="cv-orbwrap" id="cvOrbWrap" data-state="idle">
    <button class="cv-orb" id="cvOrb" type="button" aria-label="Talk to NOVA" aria-pressed="false"
            title="Talk to NOVA"></button>
    <span class="cv-lab" id="cvLab" aria-live="polite">Talk to NOVA</span>
  </div>
  <aside class="cv-drawer" id="cvDrawer" data-state="idle" hidden aria-label="NOVA conversation">
    <header class="cv-head">
      <b>NOVA</b>
      <span class="cv-status" id="cvStatus">Ready</span>
      <button class="cv-x" id="cvClose" type="button" aria-label="Close conversation" title="Close (Esc)">&times;</button>
    </header>
    <div class="cv-msgs" id="cvMsgs" role="log" aria-live="polite" aria-label="Conversation"></div>
    <div class="cv-confirm" id="cvConfirm" hidden>
      <div class="cv-confirm-label">PROPOSED ACTION &middot; NOTHING SAVED YET</div>
      <div class="cv-fields" id="cvFields"></div>
      <div class="cv-confirm-actions">
        <button class="cv-btn primary" id="cvConfirmGo" type="button">Confirm</button>
        <button class="cv-btn" id="cvConfirmEdit" type="button">Edit</button>
        <button class="cv-btn" id="cvConfirmCancel" type="button">Cancel</button>
      </div>
    </div>
    <form class="cv-bar" id="cvForm" autocomplete="off">
      <input class="cv-in" id="cvInput" type="text" placeholder="Or type a message&hellip;" aria-label="Message NOVA">
      <button class="cv-btn" id="cvSend" type="submit">Send</button>
    </form>
    <footer class="cv-foot">
      <label class="cv-switch"><input type="checkbox" id="cvVoiceReplies"><span>Voice replies</span></label>
      <button class="cv-btn end" id="cvEnd" type="button">End</button>
    </footer>
  </aside>
'''

CONVERSATION_CSS = '''
/* ── NOVA conversation mode: orb on every page + drawer ── */
.cv-orbwrap{position:fixed;right:24px;bottom:24px;z-index:70;display:flex;flex-direction:column;align-items:center;gap:7px;transition:right .38s cubic-bezier(.2,.8,.2,1)}
body.cv-open .cv-orbwrap{right:calc(var(--cv-w,392px) + 24px)}
.cv-orb{width:56px;height:56px;border-radius:50%;border:1px solid rgba(229,198,120,.45);cursor:pointer;position:relative;padding:0;
  background:radial-gradient(circle at 35% 30%,#2b2418,#0c0b08 70%);box-shadow:0 8px 28px rgba(0,0,0,.55);transition:border-color .3s,box-shadow .3s}
.cv-orb::before{content:"";position:absolute;inset:14px;border-radius:50%;
  background:radial-gradient(circle at 40% 35%,var(--blue-text,#e5c678),var(--blue,#c59b51) 55%,#7a5a22);transition:background .35s}
.cv-orb::after{content:"";position:absolute;inset:-8px;border-radius:50%;border:1px solid var(--blue,#c59b51);opacity:0;pointer-events:none}
.cv-orb:focus-visible{outline:2px solid var(--gold);outline-offset:3px}
.cv-lab{font-family:var(--font-mono);font-size:9.5px;letter-spacing:.16em;color:var(--muted2);text-transform:uppercase;min-height:13px;white-space:nowrap}
.cv-orbwrap[data-state="listening"] .cv-orb{border-color:var(--green);box-shadow:0 0 28px rgba(61,220,151,.28),0 8px 28px rgba(0,0,0,.55)}
.cv-orbwrap[data-state="listening"] .cv-orb::before{background:radial-gradient(circle at 40% 35%,#b9ffe0,var(--green) 55%,#16895a);animation:cvBreathe 1.3s ease-in-out infinite}
.cv-orbwrap[data-state="listening"] .cv-orb::after{border-color:var(--green);animation:cvRing 1.8s ease-out infinite}
.cv-orbwrap[data-state="thinking"] .cv-orb::before{inset:12px;background:conic-gradient(from 0deg,var(--blue-text,#e5c678),#3a2c12,var(--blue-text,#e5c678));animation:cvSpin 1.1s linear infinite}
.cv-orbwrap[data-state="speaking"] .cv-orb{border-color:var(--blue-text,#e5c678);box-shadow:0 0 32px rgba(229,198,120,.3),0 8px 28px rgba(0,0,0,.55)}
.cv-orbwrap[data-state="speaking"] .cv-orb::before{animation:cvTalk .55s ease-in-out infinite}
.cv-orbwrap[data-state="speaking"] .cv-orb::after{border-color:var(--blue-text,#e5c678);animation:cvRing 1.4s ease-out infinite}
@keyframes cvBreathe{50%{transform:scale(1.22)}}
@keyframes cvTalk{0%,100%{transform:scale(1)}30%{transform:scale(1.28)}60%{transform:scale(.92)}}
@keyframes cvRing{0%{opacity:.7;transform:scale(.9)}100%{opacity:0;transform:scale(1.5)}}
@keyframes cvSpin{to{transform:rotate(360deg)}}
.cv-drawer{position:fixed;top:0;right:0;bottom:0;width:var(--cv-w,392px);max-width:100vw;z-index:80;display:flex;flex-direction:column;
  background:var(--bg2);border-left:1px solid var(--line);box-shadow:-18px 0 48px rgba(0,0,0,.35);
  transform:translateX(100%);transition:transform .38s cubic-bezier(.2,.8,.2,1)}
.cv-drawer[hidden]{display:flex;visibility:hidden}
body.cv-open .cv-drawer{transform:none;visibility:visible}
.cv-head{display:flex;align-items:center;gap:10px;padding:14px 16px;border-bottom:1px solid var(--line)}
.cv-head b{font-family:var(--font-display);letter-spacing:.18em;font-size:12px;color:var(--blue-text)}
.cv-status{margin-left:auto;font-family:var(--font-mono);font-size:10.5px;color:var(--muted2)}
.cv-x{background:none;border:0;color:var(--muted2);font-size:20px;line-height:1;cursor:pointer;padding:0 4px}
.cv-x:hover{color:var(--text)}
.cv-msgs{flex:1;overflow:auto;padding:16px;display:flex;flex-direction:column;gap:12px}
.cv-empty{color:var(--muted2);font-size:12.5px;line-height:1.6;margin:auto 0;text-align:center}
.cv-m{max-width:90%;padding:9px 12px;border-radius:var(--radius);border:1px solid var(--line);background:var(--panel2);font-size:13.5px;line-height:1.5;white-space:pre-wrap;word-break:break-word}
.cv-m.me{align-self:flex-end;background:var(--panel);border-color:var(--line)}
.cv-m.me.live{color:var(--muted)}
.cv-m.nova{align-self:flex-start;border-left:2px solid var(--blue)}
.cv-m.sys{align-self:center;max-width:100%;background:none;border:0;color:var(--muted2);font-size:11.5px;text-align:center;padding:2px}
.cv-m .who{font-family:var(--font-mono);font-size:9.5px;letter-spacing:.16em;color:var(--blue);margin-bottom:3px}
.cv-dots{align-self:flex-start;display:flex;gap:5px;padding:6px 2px}
.cv-dots u{width:5px;height:5px;border-radius:50%;background:var(--blue);animation:cvBob 1s infinite}
.cv-dots u:nth-child(2){animation-delay:.15s}.cv-dots u:nth-child(3){animation-delay:.3s}
@keyframes cvBob{50%{transform:translateY(-4px);opacity:.4}}
.cv-confirm{margin:0 16px 10px;padding:12px;border:1px solid var(--line);border-left:2px solid var(--gold);border-radius:var(--radius);background:var(--panel)}
.cv-confirm-label{font-family:var(--font-mono);font-size:9.5px;letter-spacing:.14em;color:var(--gold);margin-bottom:8px}
.cv-fields{display:grid;gap:4px;margin-bottom:10px;font-size:12.5px}
.cv-fields .cv-f{display:flex;gap:8px}.cv-fields .cv-f b{min-width:92px;color:var(--muted2);font-weight:500}
.cv-confirm-actions{display:flex;gap:8px}
.cv-bar{display:flex;gap:8px;padding:12px 14px;border-top:1px solid var(--line)}
.cv-in{flex:1;min-width:0;background:var(--panel);border:1px solid var(--line);border-radius:var(--radius);color:var(--text);padding:9px 12px;font:inherit;font-size:13px}
.cv-in:focus{outline:none;border-color:var(--gold)}
.cv-btn{background:var(--panel);border:1px solid var(--line);border-radius:var(--radius);color:var(--muted);font-family:var(--font-mono);font-size:10.5px;letter-spacing:.12em;text-transform:uppercase;padding:8px 12px;cursor:pointer}
.cv-btn:hover:not(:disabled){border-color:var(--gold);color:var(--text)}
.cv-btn.primary{background:var(--blue);border-color:var(--blue);color:#120d04}
.cv-btn.end{color:var(--red-text);border-color:rgba(255,107,107,.3)}
.cv-btn:disabled{opacity:.45;cursor:not-allowed}
.cv-foot{display:flex;align-items:center;justify-content:space-between;padding:0 14px 12px}
.cv-switch{display:flex;align-items:center;gap:8px;font-size:11.5px;color:var(--muted);cursor:pointer}
.voice-mic{display:none}
@media (max-width:760px){
  .cv-drawer{width:100vw}
  body.cv-open .cv-orbwrap{right:24px;bottom:auto;top:12px}
}
@media (prefers-reduced-motion:reduce){
  .cv-orb::before,.cv-orb::after,.cv-dots u,.cv-drawer,.cv-orbwrap{animation:none!important;transition:none!important}
}
'''

CONVERSATION_JS = '''
// ════════ CONVERSATION MODE ════════
// Click the orb once: NOVA listens, notices when you stop talking, answers
// (text first, then voice) and listens again. Speaking over NOVA interrupts it.
const cvOrbWrap = document.getElementById('cvOrbWrap');
const cvOrb = document.getElementById('cvOrb');
const cvLab = document.getElementById('cvLab');
const cvDrawer = document.getElementById('cvDrawer');
const cvStatus = document.getElementById('cvStatus');
const cvMsgs = document.getElementById('cvMsgs');
const cvConfirm = document.getElementById('cvConfirm');
const cvFields = document.getElementById('cvFields');
const cvForm = document.getElementById('cvForm');
const cvInput = document.getElementById('cvInput');
const cvVoiceReplies = document.getElementById('cvVoiceReplies');

const CV_SILENCE_END_MS = 900;      // quiet this long after speech = you are done
const CV_MIN_VOICED_MS = 350;       // shorter than this is a cough, not a question
const CV_MAX_UTTER_MS = 30000;
const CV_RESTART_QUIET_MS = 8000;   // keep the pending recording small while nobody talks
const CV_IDLE_END_MS = 120000;      // no one talks for 2 minutes: end the conversation
const CV_BARGE_MS = 300;
const CV_LABELS = { idle: 'Talk to NOVA', listening: 'Listening', thinking: 'Thinking', speaking: 'Speaking' };
const CV_STATUS = { idle: 'Ready', listening: 'Listening\\u2026', thinking: 'Thinking\\u2026', speaking: 'Speaking \\u00b7 talk to interrupt' };
const CV_COMMAND_WORDS = ['log', 'logged', 'add', 'record', 'save', 'journal', 'reflect', 'reflection', 'plan',
  'note', 'go', 'open', 'show', 'take', 'switch', 'navigate', 'filter', 'buy', 'sell', 'place', 'close',
  'cancel', 'exit', 'enter', 'modify', 'short', 'long'];

let _cvOpen = false;
let _cvActive = false;            // mic open and loop running
let _cvState = 'idle';
let _cvStream = null;
let _cvCtx = null;
let _cvAnalyser = null;
let _cvBuf = null;
let _cvRec = null;
let _cvChunks = [];
let _cvRaf = 0;
let _cvLastTs = 0;
let _cvNoise = 0.01;
let _cvHeard = false;
let _cvVoicedMs = 0;
let _cvSilenceMs = 0;
let _cvQuietMs = 0;
let _cvUtterMs = 0;
let _cvIdleMs = 0;
let _cvBargeMs = 0;
let _cvTurn = 0;                  // bumped to invalidate in-flight work
let _cvLiveBubble = null;
let _cvDots = null;
let _cvAudio = null;
let _cvSpeakSeq = 0;
let _cvSpeaking = false;

function cvSetState(state) {
  _cvState = state;
  cvOrbWrap.dataset.state = state;
  cvDrawer.dataset.state = state;
  cvLab.textContent = CV_LABELS[state] || '';
  cvStatus.textContent = CV_STATUS[state] || '';
  cvOrb.setAttribute('aria-pressed', _cvActive ? 'true' : 'false');
  cvOrb.setAttribute('aria-label', _cvActive ? 'End conversation with NOVA' : 'Talk to NOVA');
}

function cvScroll() { cvMsgs.scrollTop = cvMsgs.scrollHeight; }

function cvClearEmpty() {
  const e = cvMsgs.querySelector('.cv-empty');
  if (e) e.remove();
}

function cvAddMsg(kind, text) {
  cvClearEmpty();
  const m = niEl('div', 'cv-m ' + kind);
  if (kind === 'nova') m.appendChild(niEl('div', 'who', 'NOVA'));
  m.appendChild(document.createTextNode(text));
  cvMsgs.appendChild(m);
  cvScroll();
  return m;
}

function cvShowDots(on) {
  if (_cvDots) { _cvDots.remove(); _cvDots = null; }
  if (!on) return;
  _cvDots = niEl('div', 'cv-dots');
  _cvDots.appendChild(niEl('u')); _cvDots.appendChild(niEl('u')); _cvDots.appendChild(niEl('u'));
  cvMsgs.appendChild(_cvDots);
  cvScroll();
}

function cvDropLiveBubble() {
  if (_cvLiveBubble) { _cvLiveBubble.remove(); _cvLiveBubble = null; }
}

function cvOpenDrawer() {
  _cvOpen = true;
  cvDrawer.hidden = false;
  document.body.classList.add('cv-open');
  if (!cvMsgs.children.length) {
    cvMsgs.appendChild(niEl('div', 'cv-empty', 'Ask anything about the market, your journal or the bot. Just talk, or type below.'));
  }
}

// ── microphone, silence detection ────────────────────────────────
function cvLevel() {
  _cvAnalyser.getByteTimeDomainData(_cvBuf);
  let sum = 0;
  for (let i = 0; i < _cvBuf.length; i++) { const v = (_cvBuf[i] - 128) / 128; sum += v * v; }
  return Math.sqrt(sum / _cvBuf.length);
}

function cvRecorderStart() {
  const preferred = 'audio/webm;codecs=opus';
  const options = MediaRecorder.isTypeSupported(preferred) ? { mimeType: preferred } : undefined;
  _cvChunks = [];
  const rec = options ? new MediaRecorder(_cvStream, options) : new MediaRecorder(_cvStream);
  rec.addEventListener('dataavailable', e => { if (e.data && e.data.size) _cvChunks.push(e.data); });
  rec.start();
  _cvRec = rec;
}

function cvRecorderDiscard() {
  if (_cvRec) {
    const rec = _cvRec; _cvRec = null;
    rec.addEventListener('stop', () => {}, { once: true });
    try { if (rec.state !== 'inactive') rec.stop(); } catch (e) { /* already stopped */ }
  }
  _cvChunks = [];
}

function cvResetUtterance() {
  _cvHeard = false; _cvVoicedMs = 0; _cvSilenceMs = 0; _cvQuietMs = 0; _cvUtterMs = 0; _cvBargeMs = 0;
}

async function cvMicOpen() {
  if (_cvStream) return true;
  if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia || typeof MediaRecorder === 'undefined') {
    cvAddMsg('sys', 'This browser cannot record from the microphone. You can still type.');
    return false;
  }
  try {
    _cvStream = await navigator.mediaDevices.getUserMedia({
      audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true }
    });
  } catch (err) {
    cvAddMsg('sys', err && (err.name === 'NotAllowedError' || err.name === 'SecurityError')
      ? 'Microphone access was blocked. Allow it in your browser site settings, then click the orb again.'
      : 'The microphone could not be started. You can still type.');
    return false;
  }
  const Ctx = window.AudioContext || window.webkitAudioContext;
  _cvCtx = new Ctx();
  _cvAnalyser = _cvCtx.createAnalyser();
  _cvAnalyser.fftSize = 1024;
  _cvBuf = new Uint8Array(_cvAnalyser.fftSize);
  _cvCtx.createMediaStreamSource(_cvStream).connect(_cvAnalyser);
  return true;
}

function cvMicClose() {
  if (_cvRaf) cancelAnimationFrame(_cvRaf);
  _cvRaf = 0;
  cvRecorderDiscard();
  if (_cvStream) _cvStream.getTracks().forEach(t => t.stop());
  _cvStream = null;
  if (_cvCtx) _cvCtx.close().catch(() => {});
  _cvCtx = null; _cvAnalyser = null; _cvBuf = null;
}

function cvLoop(ts) {
  if (!_cvActive || !_cvAnalyser) return;
  const dt = _cvLastTs ? Math.min(ts - _cvLastTs, 100) : 16;
  _cvLastTs = ts;
  const level = cvLevel();
  const threshold = Math.max(0.025, _cvNoise * 2.8);

  if (_cvState === 'listening') {
    if (level > threshold) {
      _cvVoicedMs += dt; _cvSilenceMs = 0; _cvQuietMs = 0; _cvIdleMs = 0;
      if (!_cvHeard && _cvVoicedMs >= 120) {
        _cvHeard = true;
        if (!_cvLiveBubble) { _cvLiveBubble = cvAddMsg('me live', '\\u2026'); }
      }
    } else {
      if (!_cvHeard) _cvNoise = _cvNoise * 0.98 + level * 0.02;
      if (_cvHeard) _cvSilenceMs += dt; else { _cvQuietMs += dt; _cvVoicedMs = Math.max(0, _cvVoicedMs - dt); }
      _cvIdleMs += dt;
    }
    if (_cvHeard) _cvUtterMs += dt;

    if (_cvHeard && _cvSilenceMs >= CV_SILENCE_END_MS) {
      if (_cvVoicedMs >= CV_MIN_VOICED_MS) { cvFinishUtterance(); return; }
      cvDropLiveBubble(); cvRecorderDiscard(); cvResetUtterance(); cvRecorderStart();
    } else if (_cvHeard && _cvUtterMs >= CV_MAX_UTTER_MS) {
      cvFinishUtterance(); return;
    } else if (!_cvHeard && _cvQuietMs >= CV_RESTART_QUIET_MS) {
      cvRecorderDiscard(); cvRecorderStart(); _cvQuietMs = 0;
    }
    if (_cvIdleMs >= CV_IDLE_END_MS) { cvEnd('Ended after 2 minutes of silence.'); return; }
  } else if (_cvState === 'speaking') {
    // Speaking over NOVA interrupts it. A higher bar than normal speech, so
    // its own voice leaking into the mic does not cut it off.
    if (level > Math.max(0.06, _cvNoise * 5)) _cvBargeMs += dt; else _cvBargeMs = Math.max(0, _cvBargeMs - dt);
    if (_cvBargeMs >= CV_BARGE_MS) { cvBargeIn(); }
  }
  _cvRaf = requestAnimationFrame(cvLoop);
}

function cvStartListening() {
  if (!_cvActive || !_cvStream) return;
  cvResetUtterance();
  _cvIdleMs = 0;
  cvRecorderDiscard();
  cvRecorderStart();
  cvSetState('listening');
  _cvLastTs = 0;
  if (!_cvRaf) _cvRaf = requestAnimationFrame(cvLoop);
}

function cvBargeIn() {
  cvStopSpeech();
  _cvTurn += 1;
  cvStartListening();
  // Pick the loop back up (it returns after a barge-in transition).
  if (!_cvRaf) _cvRaf = requestAnimationFrame(cvLoop);
}

function cvFinishUtterance() {
  const rec = _cvRec;
  _cvRec = null;
  _cvRaf = 0;
  cvSetState('thinking');
  cvShowDots(true);
  if (!rec) { cvStartListening(); return; }
  const turn = ++_cvTurn;
  rec.addEventListener('stop', () => {
    const blob = new Blob(_cvChunks, { type: rec.mimeType || 'audio/webm' });
    _cvChunks = [];
    cvHandleAudio(blob, turn);
  }, { once: true });
  try { rec.stop(); } catch (e) { cvDropLiveBubble(); cvShowDots(false); cvStartListening(); }
}

// ── the conversation pipeline ────────────────────────────────────
async function cvHandleAudio(blob, turn) {
  try {
    const form = new FormData();
    const ext = blob.type.indexOf('ogg') >= 0 ? 'ogg' : (blob.type.indexOf('mp4') >= 0 ? 'mp4' : 'webm');
    form.append('audio', blob, 'nova-command.' + ext);
    const res = await fetch('/assistant/transcribe', { method: 'POST', body: form });
    const data = await res.json().catch(() => ({}));
    if (turn !== _cvTurn) return;
    if (!res.ok) throw new Error(data.error || 'Voice transcription failed.');
    const text = typeof data.text === 'string' ? data.text.trim() : '';
    cvDropLiveBubble();
    if (!text) { cvShowDots(false); cvStartListening(); return; }
    cvAddMsg('me', text);
    await cvRoute(text, turn);
  } catch (err) {
    if (turn !== _cvTurn) return;
    cvDropLiveBubble(); cvShowDots(false);
    cvAddMsg('sys', err && err.message ? err.message : 'Something went wrong.');
    if (_cvActive) cvStartListening(); else cvSetState('idle');
  }
}

function cvLooksLikeCommand(text) {
  const lower = text.toLowerCase().trim();
  const first = lower.split(' ')[0].replace(',', '').replace('.', '');
  return CV_COMMAND_WORDS.indexOf(first) >= 0 || lower.indexOf('order') >= 0 || lower.indexOf('broker') >= 0;
}

async function cvRoute(text, turn) {
  if (cvLooksLikeCommand(text)) {
    const res = await fetch('/assistant/command', {
      method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ text })
    });
    const intent = await res.json().catch(() => ({}));
    if (turn !== _cvTurn) return;
    if (!res.ok) throw new Error((intent.error || 'NOVA could not understand that command.'));
    const kind = intent.intent;
    if (kind === 'log_trade' || kind === 'add_reflection' || kind === 'add_premarket_plan') {
      cvShowDots(false); cvShowConfirm(intent); return;
    }
    if (kind === 'navigate') {
      const d = intent.data || {};
      _voiceNavigate(d);
      cvShowDots(false);
      await cvSay('Opened ' + d.page + (d.journal_tab ? ' \\u00b7 ' + d.journal_tab : '') + '.', turn);
      return;
    }
    if (kind === 'journal_filter') {
      const d = intent.data || {};
      _voiceNavigate({ page: 'journal', journal_tab: 'trades' });
      if (d.book) _jnMode = d.book;
      _jnPeriod = d.period;
      if (_journalData) renderJournal(_journalData);
      cvShowDots(false);
      await cvSay('Journal filtered to ' + (d.book || 'the current book') + ' \\u00b7 ' + d.period + '.', turn);
      return;
    }
    if (kind === 'refuse_order') {
      cvShowDots(false);
      await cvSay("NOVA doesn't place orders.", turn);
      return;
    }
    if (kind === 'ask' && intent.data && intent.data.message) text = intent.data.message;
  }
  await cvAsk(text, turn);
}

async function cvAsk(text, turn) {
  const res = await fetch('/assistant/chat', {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ message: text, history: _niHistory.slice(-NI_HISTORY_MAX) })
  });
  const data = await res.json().catch(() => ({}));
  if (turn !== _cvTurn) return;
  cvShowDots(false);
  const outcome = String((data && (data.outcome || data.status)) || 'ok');
  const reply = data && typeof data.reply === 'string' ? data.reply.trim() : '';
  if (!res.ok || outcome !== 'ok' || !reply) {
    const note = outcome === 'unavailable' ? (reply || 'NOVA is not available right now.')
      : (outcome === 'empty' ? 'NOVA returned no answer.' : 'NOVA could not answer that.');
    cvAddMsg('sys', note);
    if (_cvActive) cvStartListening(); else cvSetState('idle');
    return;
  }
  _niHistory.push({ q: text, a: reply });
  if (_niHistory.length > NI_HISTORY_MAX) _niHistory.shift();
  cvAddMsg('nova', reply);            // text first ...
  await cvSpeakReply(reply, turn);    // ... voice after
}

async function cvSay(text, turn) {
  cvAddMsg('nova', text);
  await cvSpeakReply(text, turn);
}

async function cvSpeakReply(text, turn) {
  if (cvVoiceReplies.checked && _cvActive) {
    cvSetState('speaking');
    if (!_cvRaf) { _cvLastTs = 0; _cvBargeMs = 0; _cvRaf = requestAnimationFrame(cvLoop); }
    await cvSpeakChunks(text);
    if (turn !== _cvTurn) return;
  }
  if (_cvActive) cvStartListening(); else cvSetState('idle');
}

// ── NOVA's voice: sentence by sentence so speech starts sooner ────
function cvSplitSentences(text) {
  const out = [];
  let cur = '';
  for (let i = 0; i < text.length; i++) {
    const ch = text[i];
    cur += ch;
    const next = text[i + 1];
    if ((ch === '.' || ch === '!' || ch === '?') && (next === ' ' || next === undefined)) {
      if (cur.trim().length >= 60 || next === undefined) { out.push(cur.trim()); cur = ''; }
    }
  }
  if (cur.trim()) out.push(cur.trim());
  return out.slice(0, 6);
}

function cvStopSpeech() {
  _cvSpeakSeq += 1;
  _cvSpeaking = false;
  if (_cvAudio) { _cvAudio.pause(); _cvAudio = null; }
  if (window.speechSynthesis) window.speechSynthesis.cancel();
}

async function cvFetchAudio(sentence) {
  const res = await fetch('/assistant/speak', {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ text: sentence })
  });
  if (!res.ok) throw new Error('speech ' + res.status);
  return URL.createObjectURL(await res.blob());
}

function cvPlay(url, seq) {
  return new Promise(resolve => {
    if (seq !== _cvSpeakSeq) { URL.revokeObjectURL(url); resolve(); return; }
    const audio = new Audio(url);
    const finish = () => { URL.revokeObjectURL(url); if (_cvAudio === audio) _cvAudio = null; resolve(); };
    audio.addEventListener('ended', finish);
    audio.addEventListener('error', finish);
    _cvAudio = audio;
    audio.play().catch(finish);
  });
}

function cvBrowserSpeak(sentence, seq) {
  return new Promise(resolve => {
    if (!window.speechSynthesis || seq !== _cvSpeakSeq) { resolve(); return; }
    const u = new SpeechSynthesisUtterance(sentence);
    const voice = _voiceBrowserVoice();
    if (voice) u.voice = voice;
    u.addEventListener('end', resolve);
    u.addEventListener('error', resolve);
    window.speechSynthesis.speak(u);
  });
}

async function cvSpeakChunks(text) {
  cvStopSpeech();
  const seq = _cvSpeakSeq;
  _cvSpeaking = true;
  const sentences = cvSplitSentences(text);
  if (!_voiceTtsConfigured) {
    for (const s of sentences) { if (seq !== _cvSpeakSeq) return; await cvBrowserSpeak(s, seq); }
  } else {
    // Start every sentence's audio request now; play them in order.
    const jobs = sentences.map(s => cvFetchAudio(s).catch(() => null));
    for (let i = 0; i < sentences.length; i++) {
      const url = await jobs[i];
      if (seq !== _cvSpeakSeq) { if (url) URL.revokeObjectURL(url); return; }
      if (url) await cvPlay(url, seq); else await cvBrowserSpeak(sentences[i], seq);
    }
  }
  if (seq === _cvSpeakSeq) _cvSpeaking = false;
}

// ── journal commands: confirm before anything is saved ───────────
function cvShowConfirm(intent) {
  _voiceIntent = intent;   // the existing confirm/edit/save logic reads this
  cvFields.textContent = '';
  Object.entries(intent.data || {}).filter(([, v]) => v !== '' && v !== null).forEach(([k, v]) => {
    const row = niEl('div', 'cv-f');
    row.appendChild(niEl('b', null, _voiceFieldLabel(k)));
    row.appendChild(niEl('span', null, String(v)));
    cvFields.appendChild(row);
  });
  const labels = { log_trade: 'Save trade', add_reflection: 'Save reflection', add_premarket_plan: 'Save plan' };
  document.getElementById('cvConfirmGo').textContent = labels[intent.intent] || 'Confirm';
  cvConfirm.hidden = false;
  cvAddMsg('nova', 'I have drafted that. Check it below and confirm to save.');
  cvSetState('idle');
  _cvRaf = 0;
  cvRecorderDiscard();
}

async function cvConfirmGo() {
  const btn = document.getElementById('cvConfirmGo');
  btn.disabled = true;
  await voiceConfirmAction();     // saves via the existing route, validates, reports
  btn.disabled = false;
  if (!_voiceIntent) {
    cvConfirm.hidden = true;
    cvAddMsg('sys', voiceTranscript.textContent || 'Saved.');
    if (_cvActive) cvStartListening();
  } else {
    cvAddMsg('sys', voiceTranscript.textContent || 'Save failed.');
  }
}

function cvConfirmEdit() {
  voiceEditAction();              // opens the real form, prefilled
  cvConfirm.hidden = true;
  cvEnd();
  cvCloseDrawer();
}

function cvConfirmCancel() {
  _voiceIntent = null;
  cvConfirm.hidden = true;
  cvAddMsg('sys', 'Cancelled. Nothing was saved.');
  if (_cvActive) cvStartListening();
}

// ── lifecycle ────────────────────────────────────────────────────
async function cvBegin() {
  cvOpenDrawer();
  if (!_voiceSttConfigured) {
    cvAddMsg('sys', 'Voice needs OPENAI_API_KEY on the server. You can still type.');
    cvInput.focus();
    return;
  }
  const ok = await cvMicOpen();
  if (!ok) { cvInput.focus(); return; }
  _cvActive = true;
  cvStartListening();
}

function cvEnd(note) {
  _cvActive = false;
  _cvTurn += 1;
  cvStopSpeech();
  cvMicClose();
  cvShowDots(false);
  cvDropLiveBubble();
  cvSetState('idle');
  if (note) cvAddMsg('sys', note);
}

function cvCloseDrawer() {
  cvEnd();
  _cvOpen = false;
  document.body.classList.remove('cv-open');
  setTimeout(() => { if (!_cvOpen) cvDrawer.hidden = true; }, 420);
}

function cvToggle() {
  if (_cvActive || _cvOpen) { cvCloseDrawer(); } else { cvBegin(); }
}

cvOrb.addEventListener('click', cvToggle);
document.getElementById('cvClose').addEventListener('click', cvCloseDrawer);
document.getElementById('cvEnd').addEventListener('click', () => { cvEnd('Conversation ended.'); });
document.getElementById('cvConfirmGo').addEventListener('click', cvConfirmGo);
document.getElementById('cvConfirmEdit').addEventListener('click', cvConfirmEdit);
document.getElementById('cvConfirmCancel').addEventListener('click', cvConfirmCancel);
cvForm.addEventListener('submit', async e => {
  e.preventDefault();
  const text = cvInput.value.trim();
  if (!text) return;
  cvInput.value = '';
  cvStopSpeech();
  cvRecorderDiscard();
  const turn = ++_cvTurn;
  cvAddMsg('me', text);
  cvSetState('thinking');
  cvShowDots(true);
  try { await cvRoute(text, turn); } catch (err) {
    cvShowDots(false);
    cvAddMsg('sys', err && err.message ? err.message : 'Something went wrong.');
    if (_cvActive) cvStartListening(); else cvSetState('idle');
  }
});

// One setting for voice replies, shared with the older checkbox (and its saved value).
cvVoiceReplies.checked = !!(voiceReadAloud && voiceReadAloud.checked);
cvVoiceReplies.addEventListener('change', () => {
  if (voiceReadAloud) { voiceReadAloud.checked = cvVoiceReplies.checked; voiceReadAloud.dispatchEvent(new Event('change')); }
  if (!cvVoiceReplies.checked) cvStopSpeech();
});
if (voiceReadAloud && !voiceReadAloud.checked) {
  // Conversation mode is a voice feature: default it on the first time.
  try { if (localStorage.getItem('nova.voice.readAloud') === null) { cvVoiceReplies.checked = true; voiceReadAloud.checked = true; voiceReadAloud.dispatchEvent(new Event('change')); } } catch (e) { /* storage blocked */ }
}

// Everything NOVA used to say through the old voice panel now goes through
// the one speaker, so nothing talks over anything else.
voiceSpeak = function (text) {
  if (!text || !cvVoiceReplies.checked) return Promise.resolve();
  return cvSpeakChunks(String(text));
};

document.addEventListener('keydown', e => {
  if (e.key === 'Escape' && _cvOpen) { cvCloseDrawer(); }
});
'''
