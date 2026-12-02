#!/usr/bin/env python3
"""Run the documentation batch-one API gate."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.api_gates.cli import main  # noqa: E402

if __name__ == '__main__':
    sys.exit(main('documentation'))
