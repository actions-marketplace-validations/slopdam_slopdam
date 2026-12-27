# SPDX-License-Identifier: Apache-2.0
"""python -m slopdam: the same as the slopdam command."""
import sys

from .cli import main

sys.exit(main())
