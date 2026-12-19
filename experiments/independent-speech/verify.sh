#!/bin/sh
set -eu
cd "$(dirname "$0")/../.."
for spec in IndependentSpeech IndependentSpeechLimit; do
  .private/lean-4.36.0-darwin_aarch64/bin/lean contracts/$spec.lean
done
.private/tools/bin/python experiments/independent-speech/diagnose.py
python3 - <<'PY'
import json
from pathlib import Path
d=json.loads(Path('contracts/evidence/independent-speech-diagnosis.json').read_text())
assert d['minimumBudget']==214 and d['maximumResidual']==1214166
assert len(d['blocked'])==71 and sum(v['count'] for v in d['blocked'])==472
print('Verified saved windows and Lean premises. Candidate rejected.')
PY
