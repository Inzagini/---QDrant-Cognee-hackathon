"""Load key=value pairs from .env into os.environ. No dependency (YAGNI dotenv)."""
import os

# .env lives at the contextkeeper/ root (two levels up from this file).
_DEFAULT = os.path.join(os.path.dirname(__file__), "..", "..", ".env")


def load(path=_DEFAULT):
    if not os.path.exists(path):
        return
    with open(path) as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, val = line.partition("=")
            os.environ.setdefault(key.strip(), val.strip().strip('"').strip("'"))
