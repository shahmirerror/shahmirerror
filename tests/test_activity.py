from datetime import datetime, timezone
import importlib.util
from pathlib import Path
import shutil
import tempfile
import re
import unittest
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("activity", ROOT/"scripts/update_activity.py")
activity = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(activity)
NOW = datetime(2026, 12, 6, 12, 30, tzinfo=timezone.utc)


def payload(total=8110, restricted=8035, repos=13):
    return {"data":{"user":{"repositories":{"totalCount":repos},"contributionsCollection":{
        "startedAt":"2025-11-29T19:00:00Z","endedAt":"2026-12-06T18:59:59Z",
        "restrictedContributionsCount":restricted,"contributionCalendar":{"totalContributions":total}}}}}


class ActivityTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        shutil.copytree(ROOT/"templates",self.root/"templates")
        (self.root/"assets").mkdir()
        (self.root/"README.md").write_text("Professional text before.\n<!-- ACTIVITY:START -->\nOld snapshot\n<!-- ACTIVITY:END -->\nProfessional text after.\n")

    def test_current_counts_dates_and_both_valid_svg_themes(self):
        data = activity.update(self.root,payload(),checked_at=NOW)
        self.assertEqual(data["visible"],75)
        self.assertEqual(data["public_repositories"],13)
        for theme in ("light","dark"):
            text=(self.root/"assets"/f"github-activity-{theme}.svg").read_text()
            ET.fromstring(text)
            self.assertIn("8,110",text)
            self.assertIn("8,035",text)
            self.assertIn(">75<",text)
            self.assertIn("6 Dec 2026 17:30 PKT",text)
            self.assertNotIn("$",text)

    def test_readme_changes_only_inside_managed_markers(self):
        activity.update(self.root,payload(),checked_at=NOW)
        text=(self.root/"README.md").read_text()
        self.assertTrue(text.startswith("Professional text before.\n<!-- ACTIVITY:START -->"))
        self.assertTrue(text.endswith("<!-- ACTIVITY:END -->\nProfessional text after.\n"))
        self.assertIn("30 Nov 2025–6 Dec 2026",text)
        self.assertIn("hourly",text)

    def test_image_urls_refresh_for_new_content_in_both_themes(self):
        def image_urls():
            return re.findall(r'(?:src|srcset)="([^"]+)"',(self.root/"README.md").read_text())
        activity.update(self.root,payload(),checked_at=NOW)
        original=image_urls()
        self.assertEqual(len(original),3)
        self.assertTrue(all('?v=' in value for value in original))
        self.assertEqual(original[1],original[2])
        activity.update(self.root,payload(),checked_at=NOW)
        self.assertEqual(image_urls(),original)
        activity.update(self.root,payload(total=8111),checked_at=NOW)
        self.assertTrue(all(a!=b for a,b in zip(original,image_urls())))

    def test_api_error_retains_all_existing_files(self):
        activity.update(self.root,payload(),checked_at=NOW)
        before={p.relative_to(self.root):p.read_bytes() for p in self.root.rglob('*') if p.is_file()}
        with self.assertRaises(ValueError):activity.update(self.root,{"errors":[{"message":"API unavailable"}]},checked_at=NOW)
        self.assertEqual(before,{p.relative_to(self.root):p.read_bytes() for p in self.root.rglob('*') if p.is_file()})

    def test_invalid_counts_rejected_before_writing(self):
        for total,restricted,repos in ((1,2,1),(-1,0,1),(True,0,1),(1,0,-1),(1,"0",1)):
            with self.subTest(total=total,restricted=restricted,repos=repos),self.assertRaises(ValueError):
                activity.update(self.root,payload(total,restricted,repos),checked_at=NOW)
        self.assertFalse((self.root/"assets/github-activity.json").exists())

    def test_empty_calendar_and_unreported_private_counts(self):
        activity.update(self.root,payload(0,0,0),checked_at=NOW)
        text=(self.root/"assets/github-activity-light.svg").read_text()
        self.assertIn('width="0.000"',text)
        self.assertIn("0.0% restricted",text)
        self.assertIn("Private counts not reported",text)

    def test_missing_or_duplicate_readme_markers_do_not_write_cards(self):
        for readme in ("No markers",("<!-- ACTIVITY:START -->\nx\n<!-- ACTIVITY:END -->\n")*2):
            (self.root/"README.md").write_text(readme)
            with self.assertRaises(ValueError):activity.update(self.root,payload(),checked_at=NOW)
        self.assertFalse((self.root/"assets/github-activity-light.svg").exists())

    def test_period_and_timezone_validation(self):
        value=payload();value["data"]["user"]["contributionsCollection"]["endedAt"]="2020-01-01T00:00:00Z"
        with self.assertRaises(ValueError):activity.snapshot(value,"shahmirerror",NOW)
        with self.assertRaises(ValueError):activity.snapshot(payload(),"shahmirerror",datetime(2026,12,6))

    def test_username_is_validated_and_no_token_is_required_for_rendering(self):
        with self.assertRaises(ValueError):activity.snapshot(payload(),'<script>',NOW)
        with self.assertRaises(ValueError):activity.fetch("shahmirerror",None)
        data=activity.snapshot(payload(),"another-user",NOW)
        outputs=activity.render(data,self.root)
        self.assertIn('github.com/another-user',outputs['README.md'])

    def test_large_totals_fit_smaller_type_and_mix_is_bounded(self):
        outputs=activity.render(activity.snapshot(payload(1000000,1000000),"shahmirerror",NOW),self.root)
        svg=outputs['assets/github-activity-light.svg']
        self.assertIn('font-size="72"',svg)
        self.assertIn('width="808.000"',svg)


if __name__ == '__main__':unittest.main()
