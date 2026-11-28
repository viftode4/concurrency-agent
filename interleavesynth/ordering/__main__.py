"""Backward compat: python -m interleavesynth.ordering → python -m interleavesynth ordering

All ordering commands are now subcommands of the main CLI.
This shim rewrites sys.argv so the main parser handles them.
"""

import sys

# Transform: python -m interleavesynth.ordering <cmd> ... → python -m interleavesynth ordering <cmd> ...
sys.argv = [sys.argv[0], "ordering"] + sys.argv[1:]

from ..cli import main  # noqa: E402

main()
