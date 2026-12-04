import tempfile
import unittest
from pathlib import Path

from check_case_studies import BASE, Page, static_page_errors


class StaticPageTests(unittest.TestCase):
    def errors(self, markup):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "fixture.html"
            path.write_text(markup, encoding="utf-8")
            return list(static_page_errors(Page(path), BASE + "fixture.html"))

    def test_images(self):
        photo = '<img src="photo.webp" alt="An example" width="640" height="480">'
        self.assertEqual(self.errors(photo), [])
        self.assertEqual(self.errors(photo.replace('alt="An example"', 'alt=""')), [])
        for change in ['alt="An example"', 'width="640"', 'height="480"']:
            with self.subTest(change=change):
                self.assertTrue(self.errors(photo.replace(change, "")))
        self.assertTrue(self.errors(photo.replace('width="640"', 'width="0"')))
        placeholder = '<img src="data:," alt="">'
        self.assertEqual(self.errors("<dialog>" + placeholder + "</dialog>"), [])
        self.assertTrue(self.errors("<dialog></dialog>" + placeholder))

    def test_script_origins(self):
        self.assertEqual(self.errors('<script>void 0</script><script src="/app.js"></script>'), [])
        self.assertEqual(self.errors(f'<script src="{BASE}app.js"></script>'), [])
        for markup in ['<script src="//cdn.example/app.js"></script>',
                       '<base href="https://cdn.example/"><script src="app.js"></script>']:
            with self.subTest(markup=markup):
                self.assertTrue(self.errors(markup))

    def test_landmarks_and_headings(self):
        skip = '<a href="#main">Skip to content</a>'
        nav = '<nav aria-label="Primary"></nav>'
        main = '<main id="main"><h1>Home</h1><h2>Work</h2></main>'
        self.assertEqual(self.errors(skip + nav + main), [])
        self.assertTrue(self.errors(nav + skip + main))
        self.assertTrue(self.errors(skip + nav + main.replace('id="main"', 'id="work"')))
        self.assertTrue(self.errors(skip + nav + main.replace("h2", "h3")))
        self.assertEqual(self.errors('<p>Moved to <a href="/">Home</a>.</p>'), [])


if __name__ == "__main__":
    unittest.main()
