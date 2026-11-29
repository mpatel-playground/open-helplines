"""Tests for the Python package. Run from the repository root:

    python3 -m unittest discover -s packages/python/tests
"""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

PKG = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PKG / "src"))
import open_helplines as helplines  # noqa: E402

REPO_DATA = PKG.parent.parent / "data" / "countries"

FAKE = {
    "ZZ": {
        "country": "ZZ",
        "name": "Testland",
        "emergency": [{"number": "112", "sources": []}],
        "helplines": [
            {"id": "zz-a", "name": "A", "categories": ["suicide", "crisis"], "status": "verified"},
            {"id": "zz-b", "name": "B", "categories": ["suicide"], "status": "provisional"},
            {"id": "zz-c", "name": "C", "categories": ["youth"], "status": "verified"},
        ],
    },
    "YY": {"country": "YY", "name": "Nowhere", "helplines": []},
}


class WithFakeData(unittest.TestCase):
    def setUp(self):
        patcher = mock.patch.object(helplines, "_data", FAKE)
        patcher.start()
        self.addCleanup(patcher.stop)


class Lookups(WithFakeData):
    def test_countries_sorted(self):
        self.assertEqual(helplines.countries(), ["YY", "ZZ"])

    def test_country_case_insensitive(self):
        self.assertEqual(helplines.country("zz")["name"], "Testland")
        self.assertIsNone(helplines.country("XX"))

    def test_for_country_all(self):
        self.assertEqual([h["id"] for h in helplines.for_country("ZZ")], ["zz-a", "zz-b", "zz-c"])

    def test_for_country_category(self):
        ids = [h["id"] for h in helplines.for_country("ZZ", category="suicide")]
        self.assertEqual(ids, ["zz-a", "zz-b"])

    def test_for_country_verified_only(self):
        ids = [h["id"] for h in helplines.for_country("ZZ", category="suicide", verified_only=True)]
        self.assertEqual(ids, ["zz-a"])

    def test_unknown_country_is_empty(self):
        self.assertEqual(helplines.for_country("XX"), [])
        self.assertEqual(helplines.emergency("XX"), [])

    def test_emergency(self):
        self.assertEqual(helplines.emergency("ZZ"), ["112"])
        self.assertEqual(helplines.emergency("YY"), [])


class Refresh(WithFakeData):
    def test_refresh_replaces_data(self):
        live = {"schema_version": 1, "countries": {"QQ": {"country": "QQ", "name": "Q", "helplines": []}}}
        with mock.patch.object(helplines, "_fetch_json", return_value=live) as fetch:
            self.assertEqual(helplines.refresh(timeout=3), 1)
        fetch.assert_called_once_with(helplines.API_URL, 3)
        self.assertEqual(helplines.countries(), ["QQ"])

    def test_refresh_rejects_other_schema_and_keeps_data(self):
        for bad in ({"schema_version": 2, "countries": {}}, {"schema_version": 1}, {}):
            with mock.patch.object(helplines, "_fetch_json", return_value=bad):
                with self.assertRaises(ValueError):
                    helplines.refresh()
            self.assertEqual(helplines.countries(), ["YY", "ZZ"])

    def test_refresh_network_error_keeps_data(self):
        with mock.patch.object(helplines, "_fetch_json", side_effect=OSError("offline")):
            with self.assertRaises(OSError):
                helplines.refresh()
        self.assertEqual(helplines.countries(), ["YY", "ZZ"])


class Snapshot(unittest.TestCase):
    def test_checkout_reads_repository_data(self):
        with mock.patch.object(helplines, "_PACKAGE_SNAPSHOT", Path("/nonexistent/snapshot.json")):
            found = helplines._load_snapshot()
        expected = sorted(p.stem for p in REPO_DATA.glob("*.json"))
        self.assertEqual(sorted(found), expected)

    def test_bundled_snapshot_is_read_first(self):
        with tempfile.TemporaryDirectory() as tmp:
            snap = Path(tmp) / "snapshot.json"
            snap.write_text(json.dumps({"schema_version": 1, "countries": FAKE}), encoding="utf-8")
            with mock.patch.object(helplines, "_PACKAGE_SNAPSHOT", snap):
                self.assertEqual(sorted(helplines._load_snapshot()), ["YY", "ZZ"])

    def test_build_snapshot_matches_data(self):
        out = PKG / "src" / "open_helplines" / "snapshot.json"
        self.addCleanup(out.unlink, missing_ok=True)
        subprocess.run([sys.executable, str(PKG / "build_snapshot.py")], check=True,
                       stdout=subprocess.DEVNULL)
        doc = json.loads(out.read_text(encoding="utf-8"))
        self.assertEqual(doc["schema_version"], 1)
        self.assertEqual(sorted(doc["countries"]), sorted(p.stem for p in REPO_DATA.glob("*.json")))


if __name__ == "__main__":
    unittest.main()
