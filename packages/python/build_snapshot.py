#!/usr/bin/env python3
"""Write the package's bundled snapshot from data/countries/.

    python3 packages/python/build_snapshot.py

Run it before building the package for PyPI. The snapshot is not committed:
a data change then never needs a package change, and a source checkout reads
data/countries/ directly.
"""
import datetime as dt
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
OUT = HERE / "src" / "open_helplines" / "snapshot.json"


def main():
    sys.path.insert(0, str(ROOT / "scripts"))
    import validate
    if validate.main([]) != 0:
        print("Refusing to build the snapshot: fix validation errors first.")
        return 1

    found = {}
    for path in sorted((ROOT / "data" / "countries").glob("*.json")):
        doc = json.loads(path.read_text(encoding="utf-8"))
        found[doc["country"]] = doc
    built_at = dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat()
    OUT.write_text(json.dumps({"schema_version": 1, "built_at": built_at, "countries": found},
                              ensure_ascii=False), encoding="utf-8")
    print(f"Wrote {len(found)} countries to {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
