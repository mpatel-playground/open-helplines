"""Look up crisis and support helplines from the open-helplines dataset.

    >>> import open_helplines as helplines
    >>> helplines.for_country("GB", category="suicide")

The package ships a snapshot of the data, so lookups work offline.
`refresh()` replaces it in memory with the live API from GitHub Pages; it is
opt-in and nothing here touches the network unless you call it.

Entries marked "provisional" have a single source: check them before relying
on them. This is not an emergency service.
"""
import json
import urllib.request
from pathlib import Path

__all__ = ["countries", "country", "emergency", "for_country", "refresh", "API_URL"]
__version__ = "0.1.0"

API_URL = "https://mpatel-playground.github.io/open-helplines/v1/all.json"
SCHEMA_VERSION = 1

_PACKAGE_SNAPSHOT = Path(__file__).with_name("snapshot.json")
# A source checkout has no snapshot.json until build_snapshot.py runs, so it
# reads the repository's data directly.
_REPO_DATA = Path(__file__).resolve().parents[4] / "data" / "countries"

_data = None


def _load_snapshot():
    if _PACKAGE_SNAPSHOT.is_file():
        doc = json.loads(_PACKAGE_SNAPSHOT.read_text(encoding="utf-8"))
        return doc["countries"]
    if _REPO_DATA.is_dir():
        found = {}
        for path in sorted(_REPO_DATA.glob("*.json")):
            doc = json.loads(path.read_text(encoding="utf-8"))
            found[doc["country"]] = doc
        return found
    raise RuntimeError("open_helplines: no bundled snapshot found; call refresh() to load the API")


def _countries():
    global _data
    if _data is None:
        _data = _load_snapshot()
    return _data


def countries():
    """ISO 3166-1 alpha-2 codes of every country in the data, sorted."""
    return sorted(_countries())


def country(code):
    """The full entry for one country (helplines, emergency numbers, notes), or None."""
    return _countries().get(code.upper())


def emergency(code):
    """The emergency numbers of a country, e.g. ["999", "112"]. Empty if unknown."""
    doc = country(code)
    if doc is None:
        return []
    return [e["number"] for e in doc.get("emergency", [])]


def for_country(code, category=None, verified_only=False):
    """Helplines of one country, optionally only one category or only verified ones.

    `category` is one of the dataset's categories, such as "suicide" or
    "domestic-violence". An unknown country gives an empty list.
    """
    doc = country(code)
    if doc is None:
        return []
    found = []
    for line in doc["helplines"]:
        if category is not None and category not in line["categories"]:
            continue
        if verified_only and line["status"] != "verified":
            continue
        found.append(line)
    return found


def _fetch_json(url, timeout):
    with urllib.request.urlopen(url, timeout=timeout) as res:
        return json.loads(res.read().decode("utf-8"))


def refresh(url=API_URL, timeout=10):
    """Replace the bundled snapshot with the live API. Returns the number of countries.

    Raises on a network error or a response with an unexpected schema, and then
    keeps the data it had.
    """
    global _data
    doc = _fetch_json(url, timeout)
    if doc.get("schema_version") != SCHEMA_VERSION or not isinstance(doc.get("countries"), dict):
        raise ValueError(f"open_helplines: unexpected API response from {url}")
    _data = doc["countries"]
    return len(_data)
