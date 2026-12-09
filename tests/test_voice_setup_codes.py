"""Spoken setup names become the journal's model codes when a trade is logged by voice."""
import json
import shutil
import subprocess

import pytest

from ui.scripts import DASHBOARD_SCRIPT

NODE = shutil.which('node')


def _fn(name):
    start = DASHBOARD_SCRIPT.index(f'function {name}(')
    depth, i = 0, DASHBOARD_SCRIPT.index('{', start)
    while True:
        ch = DASHBOARD_SCRIPT[i]
        depth += ch == '{'
        depth -= ch == '}'
        i += 1
        if depth == 0:
            return DASHBOARD_SCRIPT[start:i]


@pytest.mark.skipif(not NODE, reason='node not installed')
def test_spoken_setups_map_to_codes():
    said = ['10 AM reversal', 'ten am reversal', 'the 10am reversal', 'Powell', 'IFVG', 'inverse fair value gap',
            'OTE', 'optimal trade entry', 'ORB', 'opening range breakout', 'KLR', 'a random breakout', '']
    js = _fn('_voiceSetupCode') + '\nconsole.log(JSON.stringify(' + json.dumps(said) + '.map(_voiceSetupCode)));'
    out = json.loads(subprocess.run([NODE, '-e', js], capture_output=True, text=True, check=True).stdout)
    assert out == ['POWELL_10AM', 'POWELL_10AM', 'POWELL_10AM', 'POWELL_10AM', 'IFVG', 'IFVG',
                   'OTE', 'OTE', 'ORB', 'ORB', 'KLR', '', '']


def test_voice_save_sends_the_code_and_keeps_unknown_setups_in_notes():
    assert "setup_type:intent.setupCode || ''" in DASHBOARD_SCRIPT
    assert "'Setup said: '" in DASHBOARD_SCRIPT
    assert 'setup_type:d.setup' not in DASHBOARD_SCRIPT
