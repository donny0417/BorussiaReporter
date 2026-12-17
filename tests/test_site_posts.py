import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import site_posts  # noqa: E402

TEXT = "## <오피셜> 폴렌 아카데미 신규 강좌\n\n첫 문단입니다.\n\n[[IMG:1]]\n\n- 불릿 **강조**\n"


class BuildEntry(unittest.TestCase):
    def test_splits_title_and_body_and_keeps_only_http_images(self):
        e = site_posts.build_entry(
            "official", "full", "https://www.borussia.de/news/x", "borussia.de", TEXT,
            images=[{"marker": "IMG:1", "url": "https://img.example/a.jpg"},
                    {"marker": "IMG:2", "url": "data:image/png;base64,AAA"},
                    {"marker": "IMG:3", "fallback_screenshot": "/tmp/x.png"},
                    {"marker": "IMG:4", "url": "javascript:alert(1)"}],
            published_at="2026-12-15T10:00:00+00:00")
        self.assertEqual(e["title"], "<오피셜> 폴렌 아카데미 신규 강좌")
        self.assertTrue(e["body"].startswith("첫 문단입니다."))
        self.assertEqual(e["images"], [{"marker": "IMG:1", "url": "https://img.example/a.jpg"}])
        self.assertEqual(e["published_at"], "2026-12-15T10:00:00+00:00")
        self.assertEqual((e["kind"], e["mode"], e["source"]), ("official", "full", "borussia.de"))
        self.assertEqual(len(e["id"]), 10)

    def test_id_is_stable_per_link(self):
        a = site_posts.post_id("https://a.b/c")
        self.assertEqual(a, site_posts.post_id("https://a.b/c"))
        self.assertNotEqual(a, site_posts.post_id("https://a.b/d"))

    def test_dates_in_rfc822_and_iso_and_junk(self):
        self.assertEqual(site_posts.to_iso("Thu, 26 Nov 2026 14:08:46 GMT"), "2026-11-26T14:08:46+00:00")
        self.assertEqual(site_posts.to_iso("2026-12-13T11:21+00:00"), "2026-12-13T11:21:00+00:00")
        self.assertRegex(site_posts.to_iso("not a date"), r"^\d{4}-\d\d-\d\dT")
        self.assertRegex(site_posts.to_iso(""), r"^\d{4}-\d\d-\d\dT")


class Save(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.path = os.path.join(self.dir, "news_posts.json")

    def entry(self, n):
        return site_posts.build_entry("external", "summary", f"https://x.y/{n}", "Bild", f"## 제목 {n}\n- 내용", published_at="2026-12-15T10:00:00+00:00")

    def test_newest_first_without_duplicates_and_capped(self):
        for n in range(site_posts.LIMIT + 5):
            site_posts.save(self.entry(n), self.path)
        site_posts.save(self.entry(3), self.path)  # same link again
        data = json.load(open(self.path, encoding="utf-8"))
        self.assertEqual(len(data), site_posts.LIMIT)
        self.assertEqual(data[0]["link"], "https://x.y/3")
        self.assertEqual(len({d["id"] for d in data}), len(data))

    def test_survives_a_corrupt_file(self):
        open(self.path, "w").write("{not json")
        site_posts.save(self.entry(1), self.path)
        self.assertEqual(len(json.load(open(self.path, encoding="utf-8"))), 1)

    def test_safe_save_never_raises(self):
        site_posts.safe_save(None, self.path)  # bad input must not break the pipeline
        site_posts.safe_save(self.entry(1), os.path.join(self.dir, "no", "such", "dir", "x.json"))


class LeadImage(unittest.TestCase):
    def test_returns_the_fetched_url(self):
        self.assertEqual(site_posts.lead_image_for("https://a.b/c", lambda u: "https://img/x.jpg"), "https://img/x.jpg")

    def test_a_failing_or_empty_fetch_gives_none(self):
        def boom(u):
            raise RuntimeError("down")
        self.assertIsNone(site_posts.lead_image_for("https://a.b/c", boom))
        self.assertIsNone(site_posts.lead_image_for("https://a.b/c", lambda u: None))
        self.assertIsNone(site_posts.lead_image_for("https://a.b/c", lambda u: "javascript:x"))


class OfficialEntry(unittest.TestCase):
    def test_official_posts_use_the_lead_photo_and_drop_in_page_images(self):
        e = site_posts.build_official_entry(
            "https://www.borussia.de/news/x", "## 제목\n\n본문\n\n[[IMG:0]]\n",
            images=[{"marker": "IMG:0", "url": "https://cdn/ad.jpg"}],
            lead_image="https://cdn/hero.jpg", published_at="2026-12-17T01:00:00+00:00")
        self.assertEqual(e["lead_image"], "https://cdn/hero.jpg")
        self.assertEqual(e["images"], [])
        self.assertEqual((e["kind"], e["mode"], e["source"]), ("official", "full", "borussia.de"))


if __name__ == "__main__":
    unittest.main()
