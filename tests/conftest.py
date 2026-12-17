"""Tests never call the real Claude API, even when the scripts have loaded the API key into the environment.
(Without this, scripts/run_full_eval.ps1 would have run the unit tests against the live API and spent credit.)"""

import os

os.environ.pop("ANTHROPIC_API_KEY", None)
