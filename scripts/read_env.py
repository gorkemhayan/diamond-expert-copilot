"""Print .env as JSON for the PowerShell scripts (they set these as environment variables for the app).

Parsing .env in Windows PowerShell 5.1 with a regex loop silently lost the API key on a real machine, so the
parsing lives here, in tested Python. Values are written to the pipe only, never shown on screen.
Lines: KEY=value, # comments, optional quotes, "export KEY=value"; a UTF-8 BOM is tolerated.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

LINE = re.compile(r"^\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*?)\s*$")


def parse(text: str) -> dict[str, str]:
    out: dict[str, str] = {}
    for line in text.lstrip("\ufeff").splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        m = LINE.match(line)
        if not m:
            continue
        val = m.group(2)
        if len(val) >= 2 and val[0] == val[-1] and val[0] in "\"'":
            val = val[1:-1]
        else:
            val = re.split(r"\s+#", val, maxsplit=1)[0].strip()
        if val:
            out[m.group(1)] = val
    return out


def main() -> None:
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1] / ".env"
    sys.stdout.write(json.dumps(parse(path.read_text(encoding="utf-8-sig"))))


if __name__ == "__main__":
    main()
