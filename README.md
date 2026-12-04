# Haitian Zhu Portfolio

Hand-written static GitHub Pages site. No build step or runtime dependencies.

## Local preview

```sh
python3 -m http.server 8000
```

Open http://127.0.0.1:8000/. The homepage and seven case studies share `assets/css/styles.css`. Inline vanilla JavaScript enhances image inspection, email copying, and section navigation.

## Pages and compatibility

- `index.html` contains the work, about, contact, and resume content. Existing `#overview` and `#resume` links remain valid.
- Project pages retain their canonical `case-studies/` URLs, listed in `sitemap.xml`.
- `resume.html` redirects to the homepage resume section.

## Assets and checks

Movement Tracker+ screenshots are iOS Simulator captures replaying generated pose clips; Litter Lifters screenshots come from a local build running the shared service with fictional reports (December 4, 2026), taken in Chrome at 1512 × 982 and 420 × 912 and shown in 14-inch MacBook Pro and iPhone Air frames drawn in CSS; OnlyPlanes screenshots are archived captures of the React Native app on iOS from July 22, 2026; the workout recording is an archived Android demo. The phone and laptop frames around stage captures are drawn in CSS to each capture's screen size and are not photos of hardware; the workout poster's side bars are cropped in CSS. The homepage social card (`assets/images/home-og.jpg`, 1200×630) is composed from the Movement Tracker+ live-set and OnlyPlanes tracker captures. Other project illustrations are identified in the page content. Arrow icons derive from Heroicons; see [the license](assets/HEROICONS-LICENSE.txt).

Before publication, check each page at desktop, tablet, and mobile widths, local links and fragments, metadata, keyboard navigation, and media. A requested change is committed directly to `main` and published by that push, without a pull request.
