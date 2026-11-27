"""
Compatibility shim.

The API now lives in the repo-root api.py (this file used to be an identical
copy). Anything that still starts the server with phase2/backend/api.py keeps
working because `app` is loaded from the root file.
"""

import importlib.util
import os
import sys

_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, _ROOT)

_spec = importlib.util.spec_from_file_location("bugfixer_root_api", os.path.join(_ROOT, "api.py"))
_module = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_module)

app = _module.app
