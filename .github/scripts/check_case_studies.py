"""Verify public discovery, metadata and no-JavaScript compatibility URLs."""
from html.parser import HTMLParser
from pathlib import Path
import re
from urllib.parse import unquote, urldefrag, urljoin, urlsplit
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[2]
BASE = "https://kiraguriz.github.io/"


class Page(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.tags = []
        self.images = []
        self.in_dialog = False
        self.title = ""
        self.in_title = False
        self.in_head = False
        self.feed(path.read_text(encoding="utf-8"))
        self.close()

    def values(self, tag, attr, **filters):
        return [
            attrs.get(attr) or ""
            for name, attrs in self.tags
            if name == tag and all((attrs.get(key) or "").lower() == value for key, value in filters.items())
        ]

    def link_rel(self, relation):
        return [
            attrs.get("href") or ""
            for tag, attrs in self.tags
            if tag == "link" and relation in (attrs.get("rel") or "").lower().split()
        ]

    def links(self, url):
        return {urldefrag(urljoin(url, link)).url for link in self.values("a", "href")}

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        self.tags.append((tag, attributes))
        if tag == "dialog":
            self.in_dialog = True
        if tag == "img":
            self.images.append((attributes, self.in_dialog))
        if tag == "head":
            self.in_head = True
        if tag == "title" and self.in_head:
            self.in_title = True

    def handle_endtag(self, tag):
        if tag == "dialog":
            self.in_dialog = False
        if tag == "head":
            self.in_head = False
        if tag == "title":
            self.in_title = False

    def handle_data(self, data):
        if self.in_title:
            self.title += data


def static_page_errors(page, url):
    base_href = page.values("base", "href")
    document_base = urljoin(url, base_href[0]) if base_href else url
    previous_heading = 0
    early_links = set()
    main_ids = set()
    primary_nav = False
    for tag, attrs in page.tags:
        if tag == "script" and "src" in attrs:
            src = (attrs.get("src") or "").strip()
            try:
                origin = urlsplit(urljoin(document_base, src))
                local = origin.scheme == "https" and origin.hostname == urlsplit(BASE).hostname and origin.port in (None, 443)
            except ValueError:
                local = False
            if not src or not local:
                yield "script src must use this site's origin"
        if tag in {"h1", "h2", "h3", "h4", "h5", "h6"}:
            level = int(tag[1])
            if level > previous_heading + 1:
                yield f"heading level jumps from {previous_heading} to {level}"
            previous_heading = level
        if tag == "nav" and (attrs.get("aria-label") or "").casefold() == "primary":
            primary_nav = True
        if tag == "a" and not primary_nav:
            link, fragment = urldefrag(urljoin(document_base, attrs.get("href") or ""))
            if link == url and fragment:
                early_links.add(unquote(fragment))
        if tag == "main" and attrs.get("id"):
            main_ids.add(attrs["id"])

    if primary_nav and not main_ids.intersection(early_links):
        yield "expected a skip link to main before primary navigation"
    for attrs, in_dialog in page.images:
        if "alt" not in attrs:
            yield "image requires alt, which may be empty for decoration"
        if in_dialog and attrs.get("src") == "data:,":
            continue  # The empty preview takes its source from the clicked thumbnail.
        if any(not re.fullmatch(r"0*[1-9][0-9]*", attrs.get(k) or "") for k in ("width", "height")):
            yield "image requires positive integer width and height"


def main():
    pages = {path: Page(path) for path in sorted((*ROOT.glob("*.html"), *(ROOT / "case-studies").glob("*.html")))}
    home_links = pages[ROOT / "index.html"].links(BASE)
    locations = [node.text for node in ElementTree.parse(ROOT / "sitemap.xml").findall(".//{*}loc")]
    published = set()
    article_links = set(home_links)
    redirects = {}
    errors = []
    for path, page in pages.items():
        relative = path.relative_to(ROOT)
        url = urljoin(BASE, relative.as_posix())
        errors.extend(f"{relative}: {error}" for error in static_page_errors(page, url))
        if path.parent == ROOT:
            continue
        refresh = page.values("meta", "content", **{"http-equiv": "refresh"})
        if refresh:
            match = re.fullmatch(r"""\s*0\s*;\s*url\s*=\s*(['"]?)(.+?)\1\s*""", refresh[0], re.I)
            target = urldefrag(urljoin(url, match[2])).url if match else ""
            redirects[url] = target
            if len(refresh) != 1 or target not in page.links(url):
                errors.append(f"{path.name}: expected an immediate redirect and an ordinary fallback link to its target")
            continue

        published.add(url)
        article_links.update(page.links(url))
        for label, values in [
            ("canonical link", page.link_rel("canonical")),
            ("og:url", page.values("meta", "content", property="og:url")),
        ]:
            if values != [url]:
                errors.append(f"{path.name}: expected one {label} pointing to {url}")
        for label, values in [
            ("title", [page.title]),
            ("description", page.values("meta", "content", name="description")),
            ("favicon", page.link_rel("icon")),
            *[(prop, page.values("meta", "content", property=prop)) for prop in ("og:title", "og:description", "og:image")],
        ]:
            if not any(value.strip() for value in values):
                errors.append(f"{path.name}: missing {label}")
        current = page.values("a", "href", **{"aria-current": "location"})
        if not any(urljoin(url, dest) in (BASE + "#work", BASE + "index.html#work") for dest in current):
            errors.append(f"{path.name}: navigation does not mark the Work section as current")
        if url not in home_links or locations.count(url) != 1:
            errors.append(f"{path.name}: expected a homepage link and exactly one sitemap entry")

    for url in locations:
        if url and url.startswith(BASE + "case-studies/") and url not in published:
            errors.append(f"sitemap.xml lists a missing or retired article: {url}")
    for old, target in redirects.items():
        if target not in published or old in article_links:
            errors.append(f"{old}: expected a published article target and updated article links")
    if errors:
        raise SystemExit("\n".join(errors))


if __name__ == "__main__":
    main()
