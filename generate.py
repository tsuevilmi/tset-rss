
from pathlib import Path
from datetime import date, datetime
import re
import yaml
import markdown

POSTS_DIR = Path("posts")
OUTPUT_DIR = Path("_site")
SITE_URL = "https://tsuevilmi.github.io/tset-rss"
SITE_TITLE = "tset-rss"
SITE_DESCRIPTION = "Markdown blog and RSS feed"


def slugify(text):
    text = text.lower()
    text = re.sub(r"[^\w-]+", "-", text, flags=re.UNICODE)
    return text.strip("-")


def load_posts():
    posts = []

    for file in POSTS_DIR.glob("*.md"):
        content = file.read_text(encoding="utf-8")

        if content.startswith("---"):
            parts = content.split("---", 2)
            if len(parts) < 3:
                continue
            metadata = yaml.safe_load(parts[1]) or {}
            body = parts[2]
        else:
            metadata = {}
            body = content

        title = metadata.get("title", file.stem)
        post_date = metadata.get("date", date.today())
        image = metadata.get("image", "")

        if isinstance(post_date, str):
            post_date = date.fromisoformat(post_date)

        posts.append({
            "title": str(title),
            "date": post_date,
            "image": str(image),
            "body": body.strip(),
            "slug": slugify(file.stem),
        })

    # Сначала самые новые посты
    posts.sort(key=lambda post: post["date"], reverse=True)

    return posts


def make_post_html(post):
    html_body = markdown.markdown(
        post["body"],
        extensions=["extra", "codehilite", "toc"]
    )

    image_html = ""
    if post["image"]:
        image_html = f'<p><img src="{post["image"]}" alt="{post["title"]}" style="max-width:100%;height:auto;"></p>'

    return f"""<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{post["title"]}</title>
</head>
<body>
<p><a href="../index.html">← Все новости</a></p>
<h1>{post["title"]}</h1>
<p>{post["date"].isoformat()}</p>
{image_html}
<main>{html_body}</main>
</body>
</html>"""


def make_index_html(posts):
    items = []

    for post in posts:
        items.append(f"""
<article>
<h2><a href="posts/{post["slug"]}.html">{post["title"]}</a></h2>
<p>{post["date"].isoformat()}</p>
</article>
""")

    return f"""<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{SITE_TITLE}</title>
</head>
<body>
<h1>{SITE_TITLE}</h1>
<p>{SITE_DESCRIPTION}</p>
<p><a href="feed.xml">RSS-лента</a></p>
{''.join(items)}
</body>
</html>"""


def make_rss(posts):
    items = []

    for post in posts:
        description = markdown.markdown(
            post["body"],
            extensions=["extra"]
        )

        if post["image"]:
            description = (
                f'<img src="{post["image"]}" alt="{post["title"]}">'
                + description
            )

        pub_date = datetime.combine(
            post["date"],
            datetime.min.time()
        ).strftime("%a, %d %b %Y 00:00:00 +0000")

        items.append(f"""
<item>
<title>{post["title"]}</title>
<link>{SITE_URL}/posts/{post["slug"]}.html</link>
<guid>{SITE_URL}/posts/{post["slug"]}.html</guid>
<pubDate>{pub_date}</pubDate>
<description><![CDATA[{description}]]></description>
</item>
""")

    return f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0">
<channel>
<title>{SITE_TITLE}</title>
<link>{SITE_URL}/</link>
<description>{SITE_DESCRIPTION}</description>
<language>ru</language>
{''.join(items)}
</channel>
</rss>"""


def main():
    OUTPUT_DIR.mkdir(exist_ok=True)
    (OUTPUT_DIR / "posts").mkdir(exist_ok=True)

    posts = load_posts()

    for post in posts:
        output_file = OUTPUT_DIR / "posts" / f'{post["slug"]}.html'
        output_file.write_text(
            make_post_html(post),
            encoding="utf-8"
        )

    (OUTPUT_DIR / "index.html").write_text(
        make_index_html(posts),
        encoding="utf-8"
    )

    (OUTPUT_DIR / "feed.xml").write_text(
        make_rss(posts),
        encoding="utf-8"
    )

    print(f"Создано постов: {len(posts)}")
    print("Сайт и RSS-лента успешно сгенерированы.")


if __name__ == "__main__":
    main()
