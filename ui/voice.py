"""Shared global voice-command HUD markup."""

VOICE_HUD_HTML = '''
  <section class="voice-hud" id="voiceHud" hidden aria-label="NOVA voice command" aria-live="polite">
    <div class="voice-hud-scan" aria-hidden="true"></div>
    <div class="voice-hud-head">
      <span class="voice-hud-kicker"><i></i> VOICE UPLINK</span>
      <span class="voice-hud-state" id="voiceState">Standby</span>
      <time class="voice-hud-time" id="voiceElapsed">00:00</time>
      <button class="voice-hud-close" id="voiceClose" type="button" aria-label="Close voice panel" title="Close (Esc)">&times;</button>
    </div>
    <canvas class="voice-waveform" id="voiceWaveform" width="720" height="70" aria-hidden="true"></canvas>
    <div class="voice-transcript" id="voiceTranscript">Press the mic to speak, press it again to stop.</div>
    <div class="voice-confirm-card" id="voiceConfirmCard" hidden>
      <div class="voice-confirm-label">PROPOSED ACTION · NOTHING SAVED YET</div>
      <div class="voice-fields" id="voiceFields"></div>
      <div class="voice-actions">
        <button class="voice-action primary" id="voiceConfirm" type="button">Confirm</button>
        <button class="voice-action" id="voiceEdit" type="button">Edit</button>
        <button class="voice-action" id="voiceCancel" type="button">Cancel</button>
      </div>
    </div>
    <div class="voice-hud-foot">
      <label class="voice-switch" for="voiceReadAloud">
        <input id="voiceReadAloud" type="checkbox">
        <span class="voice-switch-track" aria-hidden="true"><i></i></span>
        <span>Read answers aloud</span>
      </label>
      <button class="voice-stop-speech" id="voiceStopSpeaking" type="button" disabled>Stop reading</button>
      <span class="voice-hud-usage" id="voiceUsage" title="Estimate kept in this browser only. Speech-to-text is priced per minute recorded; the read-aloud voice is counted in characters."></span>
      <span class="voice-hud-hint" id="voiceHint">Voice needs OPENAI_API_KEY on the server</span>
    </div>
  </section>
'''
