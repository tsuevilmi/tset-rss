
from pathlib import Path
from datetime import datetime, timezone
from email.utils import format_datetime
from urllib.parse import quote
import html
import xml.etree.ElementTree as ET

import markdown
import yaml


# ==========================================
# SETTINGS
# ==========================================

SITE_URL = "https://tsuevilmi.github.io/tset-rss"

POSTS_DIR = Path("posts")
OUTPUT_DIR = Path("_site")

SITE_TITLE = "tset-rss"
SITE_DESCRIPTION = "Markdown blog and RSS feed"

# ==========================================
# DIRECTORIES
# ==========================================

OUTPUT_DIR.mkdir(exist_ok=True)
POSTS_DIR.mkdir(exist_ok=True)


# ==========================================
# MARKDOWN CONFIGURATION
# ==========================================

MARKDOWN_EXTENSIONS = [
    "extra",
    "tables",
    "fenced_code",
    "footnotes",
    "toc",
    "attr_list",
    "sane_lists",

    "pymdownx.arithmatex",
    "pymdownx.superfences",
    "pymdownx.details",
    "pymdownx.mark",
    "pymdownx.tilde",
]

MARKDOWN_CONFIG = {
    "pymdownx.arithmatex": {
        "generic": True
    }
}


def render_markdown(text):
    return markdown.markdown(
        text,
        extensions=MARKDOWN_EXTENSIONS,
        extension_configs=MARKDOWN_CONFIG
    )


# ==========================================
# HTML TEMPLATE
# ==========================================

def make_html(title, body):

    safe_title = html.escape(str(title))

    return f"""<!DOCTYPE html>
<html lang="ru">

<head>

<meta charset="UTF-8">

<meta name="viewport"
content="width=device-width, initial-scale=1">

<title>{safe_title}</title>

<script>
MathJax = {{
    tex: {{
        inlineMath: [['\\\\(', '\\\\)']],
        displayMath: [['\\\\[', '\\\\]']]
    }}
}};
</script>

<script defer
src="https://cdn.jsdelivr.net/npm/mathjax@3/es5/tex-mml-chtml.js">
</script>

<style>

body {{
    max-width: 850px;
    margin: 40px auto;
    padding: 0 20px;
    font-family: system-ui, sans-serif;
    line-height: 1.7;
    color: #222;
}}

article {{
    width: 100%;
}}

h1, h2, h3 {{
    line-height: 1.3;
}}

img {{
    max-width: 100%;
    height: auto;
    border-radius: 8px;
}}

table {{
    border-collapse: collapse;
    width: 100%;
    display: block;
    overflow-x: auto;
}}

th, td {{
    border: 1px solid #ccc;
    padding: 8px 12px;
    text-align: left;
}}

th {{
    background: #f3f3f3;
}}

pre {{
    overflow-x: auto;
    padding: 16px;
    background: #f3f3f3;
    border-radius: 8px;
}}

code {{
    font-family: monospace;
}}

blockquote {{
    border-left: 4px solid #aaa;
    padding-left: 16px;
    color: #666;
    margin-left: 0;
}}

.math {{
    overflow-x: auto;
}}

a {{
    color: #2563eb;
}}

hr {{
    border: none;
    border-top: 1px solid #ddd;
    margin: 30px 0;
}}

</style>

</head>

<body>

<article>

<h1>{safe_title}</h1>

{body}

</article>

<hr>

<p>
<a href="{SITE_URL}/feed.xml">RSS Feed</a>
</p>

</body>
</html>
"""


# ==========================================
# RSS INITIALIZATION
# ==========================================

rss = ET.Element(
    "rss",
    version="2.0"
)

channel = ET.SubElement(
    rss,
    "channel"
)


def add_element(parent, tag, value):

    element = ET.SubElement(parent, tag)
    element.text = str(value)

    return element


add_element(
    channel,
    "title",
    SITE_TITLE
)

add_element(
    channel,
    "link",
    SITE_URL
)

add_element(
    channel,
    "description",
    SITE_DESCRIPTION
)

add_element(
    channel,
    "language",
    "ru"
)


# ==========================================
# READ MARKDOWN POSTS
# ==========================================

posts = []

for file in POSTS_DIR.glob("*.md"):

    raw = file.read_text(
        encoding="utf-8"
    )

    metadata = {}

    # Read YAML front matter

    if raw.startswith("---\n"):

        parts = raw.split("---\n", 2)

        if len(parts) == 3:

            metadata = yaml.safe_load(
                parts[1]
            ) or {}

            raw = parts[2]

    title = metadata.get(
        "title",
        file.stem
    )

    date = metadata.get(
        "date",
        "1970-01-01"
    )

    # Parse date

    if isinstance(date, datetime):

        published = date

    else:

        published = datetime.fromisoformat(
            str(date).replace("Z", "+00:00")
        )

    if published.tzinfo is None:

        published = published.replace(
            tzinfo=timezone.utc
        )

    # Render Markdown

    body = render_markdown(raw)

    # Optional external image

    image = metadata.get("image")

    if image:

        safe_image = html.escape(
            str(image),
            quote=True
        )

        image_html = (
            f'<p><img src="{safe_image}" '
            f'alt="{html.escape(str(title), quote=True)}">'
            f'</p>'
        )

        body = image_html + body

    posts.append({
        "date": published,
        "title": title,
        "body": body,
        "slug": file.stem
    })


# ==========================================
# SORT POSTS BY DATE
# ==========================================

posts.sort(
    key=lambda post: post["date"],
    reverse=True
)


# ==========================================
# GENERATE HTML AND RSS ITEMS
# ==========================================

for post in posts:

    title = post["title"]
    body = post["body"]
    published = post["date"]
    slug = quote(post["slug"])

    post_url = (
        f"{SITE_URL}/posts/{slug}.html"
    )

    # RSS item

    item = ET.SubElement(
        channel,
        "item"
    )

    add_element(
        item,
        "title",
        title
    )

    add_element(
        item,
        "link",
        post_url
    )

    guid = ET.SubElement(
        item,
        "guid",
        isPermaLink="true"
    )

    guid.text = post_url

    add_element(
        item,
        "pubDate",
        format_datetime(published)
    )

    # Full HTML content

    description = ET.SubElement(
        item,
        "description"
    )

    description.text = body

    # HTML page

    destination = (
        OUTPUT_DIR
        / "posts"
        / f"{post['slug']}.html"
    )

    destination.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    destination.write_text(
        make_html(title, body),
        encoding="utf-8"
    )


# ==========================================
# WRITE RSS FILE
# ==========================================

ET.indent(
    rss,
    space="  "
)

ET.ElementTree(rss).write(
    OUTPUT_DIR / "feed.xml",
    encoding="utf-8",
    xml_declaration=True
)


# ==========================================
# INDEX PAGE
# ==========================================

index_html = f"""<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{SITE_TITLE}</title>
</head>
<body>

<h1>{SITE_TITLE}</h1>

<p>{SITE_DESCRIPTION}</p>

<p>
<a href="{SITE_URL}/feed.xml">Subscribe to RSS</a>
</p>

<h2>Posts</h2>

<ul>
"""

for post in posts:

    slug = quote(post["slug"])

    index_html += (
        f'<li><a href="posts/{slug}.html">'
        f'{html.escape(str(post["title"]))}'
        f'</a></li>\n'
    )

index_html += """
</ul>

</body>
</html>
"""

(OUTPUT_DIR / "index.html").write_text(
    index_html,
    encoding="utf-8"
)


# ==========================================
# FINISHED
# ==========================================

print("================================")
print("RSS GENERATION COMPLETE")
print("================================")

print(f"Posts generated: {len(posts)}")
print(f"RSS: {OUTPUT_DIR}/feed.xml")
print(f"HTML: {OUTPUT_DIR}/posts/")
print(f"Website: {SITE_URL}")

print("================================")
