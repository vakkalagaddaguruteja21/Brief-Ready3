import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from analyzer import analyze  # noqa: E402
from app import app  # noqa: E402

EXAMPLE = ("Build a modern e-commerce website with a homepage, product pages, shopping cart and payment options. "
           "Complete the project as soon as possible.")


def labels(a):
    return {c["label"] for c in a["confirmed"]}


class AnalyzerTests(unittest.TestCase):
    def test_example(self):
        a = analyze(EXAMPLE)
        self.assertEqual(labels(a), {"E-commerce website", "Homepage", "Product pages", "Shopping cart", "Payment options"})
        self.assertEqual({u["phrase"].lower() for u in a["unclear"]}, {"modern", "as soon as possible"})
        self.assertIn("Project deadline", {m["label"] for m in a["missing"]})
        self.assertIsNone(a["facts"]["deadline"])

    def test_negated_and_hedged_are_not_confirmed(self):
        a = analyze("We need a website with a gallery. We don't need login or payment. Maybe a blog later on.")
        self.assertIn("Gallery", labels(a))
        self.assertFalse(labels(a) & {"Blog", "Payment options", "User accounts and login"})

    def test_stated_facts(self):
        a = analyze("Create a 5 page website for students by 15 January 2027. Budget is ₹25,000.")
        self.assertEqual(a["facts"]["deadline"], "by 15 January 2027")
        self.assertEqual(a["facts"]["budget"], "₹25,000")
        self.assertNotIn("Project deadline", {m["label"] for m in a["missing"]})

    def test_non_web_request_uses_client_words(self):
        a = analyze("I need a poster for our college fest and three social media banners.")
        self.assertIn("Poster for our college fest", labels(a))
        self.assertNotIn("Shopping cart", labels(a))


class RouteTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        app.config["DATABASE"] = os.path.join(self.tmp.name, "t.db")
        self.c = app.test_client()

    def tearDown(self):
        self.tmp.cleanup()

    def test_pages(self):
        for url in ("/", "/create", "/results"):
            self.assertEqual(self.c.get(url).status_code, 200)

    def test_bad_input(self):
        for body in ({"text": ""}, {"text": "hi"}, {"text": 5}, {"text": "a " * 6000}, {}):
            r = self.c.post("/api/analyze", json=body)
            self.assertEqual(r.status_code, 400)
            self.assertIn("error", r.get_json())
        self.assertEqual(self.c.post("/api/analyze", data="x").status_code, 400)

    def test_brief_save_and_pdf(self):
        b = self.c.post("/api/brief", json={"text": EXAMPLE}).get_json()
        self.assertEqual(len(b["sections"]), 8)
        self.assertIn("To Be Confirmed", b["sections"][5]["content"])
        saved = self.c.post("/api/briefs", json=b)
        self.assertEqual(saved.status_code, 201)
        url = "/api/briefs/" + saved.get_json()["id"]
        b["sections"][0]["content"] = "Edited"
        self.assertEqual(self.c.put(url, json=b).status_code, 200)
        self.assertEqual(self.c.get(url).get_json()["sections"][0]["content"], "Edited")
        pdf = self.c.post("/api/export/pdf", json=b)
        self.assertTrue(pdf.data.startswith(b"%PDF"))
        self.assertEqual(self.c.delete(url).status_code, 204)
        self.assertEqual(self.c.get(url).status_code, 404)


if __name__ == "__main__":
    unittest.main()
