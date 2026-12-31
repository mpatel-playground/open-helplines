"""Keep the published country schema in sync with the standard-library validator."""
import json
import unittest
from pathlib import Path

from scripts import validate

try:
    from jsonschema import Draft202012Validator
except ImportError:
    Draft202012Validator = None


ROOT = Path(__file__).resolve().parents[1]
SCHEMA = json.loads((ROOT / "schema/country.schema.json").read_text(encoding="utf-8"))


class CountrySchemaTests(unittest.TestCase):
    def test_fields_and_vocabularies_match_validator(self):
        defs = SCHEMA["$defs"]
        helpline = defs["helpline"]
        fields = helpline["properties"]
        self.assertEqual(set(SCHEMA["properties"]), validate.COUNTRY_ALLOWED)
        self.assertEqual(set(helpline["required"]), validate.HELPLINE_REQUIRED)
        self.assertEqual(set(fields), validate.HELPLINE_ALLOWED)
        for key, choices in [
            (fields["categories"]["items"], validate.CATEGORIES),
            (fields["audiences"]["items"], validate.AUDIENCES),
            (fields["availability"], validate.AVAILABILITY),
            (fields["cost"], validate.COSTS),
            (fields["status"], validate.STATUSES),
            (defs["contact"]["properties"]["type"], validate.CONTACT_TYPES),
            (defs["sources"]["items"]["properties"]["type"], validate.SOURCE_TYPES),
        ]:
            self.assertEqual(set(key["enum"]), choices)

    @unittest.skipIf(Draft202012Validator is None, "optional jsonschema package unavailable")
    def test_country_files_match_schema(self):
        Draft202012Validator.check_schema(SCHEMA)
        validator = Draft202012Validator(
            SCHEMA, format_checker=Draft202012Validator.FORMAT_CHECKER
        )
        files = sorted(validate.DATA_DIR.glob("*.json"))
        self.assertTrue(files)
        for path in files:
            with self.subTest(country=path.stem):
                validator.validate(json.loads(path.read_text(encoding="utf-8")))
