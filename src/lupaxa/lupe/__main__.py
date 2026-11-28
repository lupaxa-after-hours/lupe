"""Allow ``python -m lupaxa.lupe`` to run the command-line interpreter."""

from __future__ import annotations

import sys

from lupaxa.lupe.cli import main

if __name__ == "__main__":
    sys.exit(main())
