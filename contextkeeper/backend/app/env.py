"""Load key=value pairs from .env into os.environ. No dependency (YAGNI dotenv)."""
import os

_here = os.path.dirname(__file__)
# Look in contextkeeper/.env and the repo root .env (one level up).
_CANDIDATES = [
    os.path.join(_here, "..", "..", ".env"),
    os.path.join(_here, "..", "..", "..", ".env"),
]

# ponytail: normalize a couple of common misspellings so a typo in .env
# doesn't silently disable the LLM. Extend if more show up.
_ALIASES = {"API_ANTHOPIC": "ANTHROPIC_API_KEY", "API_ANTHROPIC": "ANTHROPIC_API_KEY"}


def load(path=None):
    paths = [path] if path else _CANDIDATES
    for p in paths:
        if p and os.path.exists(p):
            _load_file(p)


def _load_file(path):
    with open(path) as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, val = line.partition("=")
            key = key.strip()
            val = val.strip().strip('"').strip("'")
            os.environ.setdefault(_ALIASES.get(key, key), val)
