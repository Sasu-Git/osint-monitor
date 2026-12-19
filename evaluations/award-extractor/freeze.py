"""Validate labels, then write labels-freeze.json (sha256 of labels.yaml and label-history.jsonl). Edits are refused afterwards.
    python -I freeze.py
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import labelkit as K  # noqa: E402
from label_server import App  # noqa: E402

sys.exit(K.freeze(App(HERE)))
