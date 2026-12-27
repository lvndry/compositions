"""Build the static site with one working social preview per HTML page.

Run python3 .github/pages.py DESTINATION from the repository root. The
destination must be new. Only metadata changes in the deployed copies.
"""

from html import escape
from html.parser import HTMLParser
from pathlib import Path
from shutil import copyfile
import sys
from urllib.parse import quote, unquote, urljoin, urlsplit

from PIL import Image

BASE = "https://lvndry.github.io/compositions/"
FALLBACK = Path("og.png")


class Head(HTMLParser):
    """Locate metadata without serializing the document or modifying inline JS."""

    def __init__(self, source):
        super().__init__()
        self.source = source
        self.offsets = [0]
        for line in source.split("\n"):
            self.offsets.append(self.offsets[-1] + len(line) + 1)
        self.insert = 0
        self.image = None
        self.remove = []
        self.generated = False
        self.finished = False
        self.feed(source)
        self.close()

    def handle_comment(self, data):
        if not self.finished and data.strip() == "jazz:og":
            self.generated = True

    def handle_endtag(self, tag):
        if tag == "head":
            self.finished = True

    def handle_starttag(self, tag, attrs):
        if tag == "body":
            self.finished = True
        if self.finished or tag not in ("head", "html", "meta"):
            return
        line, offset = self.getpos()
        start = self.offsets[line - 1] + offset
        end = start + len(self.get_starttag_text())
        if tag in ("head", "html"):
            self.insert = end
            return
        values = dict(attrs)
        if "charset" in values:
            self.insert = end
        key = (values.get("property") or values.get("name") or "").lower()
        if key == "og:image" and not self.image:
            self.image = values.get("content")
        if key in ("twitter:card", "og:image", "twitter:image") or key.startswith(
            ("og:image:", "twitter:image:")
        ):
            if start and self.source[start-1] == "\n":
                start -= 1
            self.remove.append((start, end))

    def render(self, path, size):
        url = escape(BASE + quote(path.as_posix()))
        width, height = size
        tags = f'''
<meta property="og:image" content="{url}">
<meta property="og:image:width" content="{width}">
<meta property="og:image:height" content="{height}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:image" content="{url}">'''
        output = self.source
        changes = [(start, end, "") for start, end in self.remove]
        changes.append((self.insert, self.insert, tags))
        for start, end, replacement in sorted(changes, reverse=True):
            output = output[:start] + replacement + output[end:]
        return output


def dimensions(path):
    try:
        with Image.open(path, formats=("PNG", "JPEG", "WEBP")) as image:
            image.verify()
            return image.size
    except (OSError, ValueError, SyntaxError, Image.DecompressionBombError):
        return None


def candidates(page, head):
    """Keep authored artwork separate from og.png, which Jazz may overwrite."""
    if page.name == "index.html":
        yield page.with_name("preview.png")
    else:
        yield page.with_suffix(".preview.png")
    if head.image:
        url = urljoin(BASE + quote(page.as_posix()), head.image)
        if url.startswith(BASE) and url != BASE:
            local = Path(unquote(urlsplit(url[len(BASE):]).path))
            if local.is_absolute() or ".." in local.parts:
                yield FALLBACK
                return
            if not (head.generated and local.name == "og.png"):
                yield local
    if page.name == "index.html" and not head.generated:
        yield page.with_name("og.png")
    yield FALLBACK


def build(root, destination):
    if root in destination.parents:
        raise ValueError("Choose a destination outside the source tree.")
    destination.mkdir(parents=True, exist_ok=False)
    pages = []
    for path in root.rglob("*"):
        relative = path.relative_to(root)
        if any(part.startswith(".") for part in relative.parts) or relative == Path("README.md"):
            continue
        if path.is_symlink():
            raise ValueError(f"Refusing to publish a symlink: {relative}")
        if path.is_file():
            target = destination / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            copyfile(path, target)
            if path.suffix.lower() in (".html", ".htm"):
                pages.append(relative)
    if not dimensions(destination / FALLBACK):
        raise ValueError("Missing or unreadable collection preview og.png")
    for page in pages:
        target = destination / page
        head = Head(target.read_text(encoding="utf-8"))
        for image in candidates(page, head):
            size = dimensions(destination / image)
            if size:
                break
        target.write_text(head.render(image, size), encoding="utf-8")
        print(f"{page} → {image}")
        if page.name == "index.html" and page.parent != Path(".") and (
            head.generated or image.name == "preview.png"
        ):
            # Keep previously shared folder-level og.png addresses working.
            copyfile(destination / image, target.with_name("og.png"))


if __name__ == "__main__":
    build(Path.cwd(), Path(sys.argv[1]).resolve())
