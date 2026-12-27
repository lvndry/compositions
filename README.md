# compositions

Public collection of single-file HTML **compositions** made with
[jazz](https://jazz-cli.vercel.app). Each composition is one self-contained
`.html` file — inline CSS/JS, no build step, no CDN, works offline.

## Browse

- [Index](https://lvndry.github.io/compositions/) — all public compositions, with URLs
- [How the Jazz composition tool works](https://lvndry.github.io/compositions/composition-tool.html)
- [How QR codes work](https://lvndry.github.io/compositions/how-qr-codes-work/)

## Structure

```
/
├── index.html              ← landing page (listing of everything public)
├── composition-tool.html   ← flat file, published at /composition-tool.html
└── <slug>/index.html       ← optional folder form, published at /<slug>/
```

Both flat files and folders work. The HTML still opens directly offline.

## Link previews

Every deployed HTML page gets an absolute `og:image` and a matching large
Twitter card. Custom artwork is optional. For best results use a 1200 × 630 PNG.

| Page | Preferred preview |
| --- | --- |
| Collection home and default for all pages | `og.png` |
| `<slug>/index.html` | `<slug>/preview.png` |
| `<slug>.html` | `<slug>.preview.png` |

If no preferred file exists, the builder looks for a working local image
declared by the page, then an author-provided folder `og.png`. It ignores
Jazz's generated card and uses the collection preview when necessary.
Store custom folder artwork in `preview.png` so republishing with Jazz
cannot overwrite it. The builder also serves it at the old folder
`og.png` address for previously shared links.

## Publishing

Publish a public composition with Jazz's `publish_composition` tool or add it
through a pull request. The Pages workflow builds on pull requests and
deploys from `main` to https://lvndry.github.io/compositions/. It updates the
head of each deployed page without rewriting the source files. A missing or
unreadable collection image blocks a release. Keep private compositions in
the separate private repository.

To check previews locally, install Pillow in a Python environment, then run
these commands from the repository root. Choose a new output directory
outside this checkout.

```sh
python3 -B .github/test_pages.py
python3 .github/pages.py ../compositions-site
```
