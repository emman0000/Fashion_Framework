"""Stockline application package."""

import sys
from pathlib import Path


# The Windows system drive is space-constrained in the development runtime.
# Optional wheels can therefore be installed under the ignored project runtime
# directory without being committed or mixed into application source.
_LOCAL_PACKAGES = Path(__file__).resolve().parent.parent / ".runtime" / "python_packages"
if _LOCAL_PACKAGES.is_dir() and str(_LOCAL_PACKAGES) not in sys.path:
    sys.path.insert(0, str(_LOCAL_PACKAGES))
