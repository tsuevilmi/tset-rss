
from pathlib import Path
from datetime import date, datetime, time, timezone
from zoneinfo import ZoneInfo
from email.utils import format_datetime
from xml.sax.saxutils import escape
import re
import yaml
import markdown

POSTS_DIR = Path("posts")
OUTPUT_DIR = Path("_site")

SITE_URL = "https://tsuevilmi.github.io/tset-rss"
SITE_TITLE = "tset-rss"
SITE_DESCRIPTION = "Markdown blog and RSS feed"

# Местный часовой пояс для дат без указанного часового пояса
LOCAL_TIMEZONE = ZoneInfo("Europe/Amsterdam")


def slugify(text):
    text = text.lower()
    text = re.sub(r"[^\w-]+", "-", text, flags=re.UNICODE)
    return text.strip("-")


def parse_post_date(value):
    if isinstance(value, datetime):
        dt = value
    elif isinstance(value, date):
        dt = datetime.combine(value, time.min)
    else:
        value = str(value).strip()
        try:
            dt = datetime.fromisoformat(value)
        except ValueError:
            dt = datetime.combine(
                date.fromisoformat(value),
                time.min
            )

    # Если часовой пояс не указан, считаем время амстердамским
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=LOCAL_TIMEZONE)

    return dt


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
        post_date = metadata.get("date")

        if post_date is None:
            raise ValueError(
                f"В файле {file} не указана дата публикации"
            )

        image = metadata.get("image", "")

        posts.append({
            "title": str(title),
            "date": parse_post_date(post_date),
            "image": str(image),
            "body": body.strip(),
            "slug": slugify(file.stem),
        })

    # Сортировка по точному времени: новые сначала
    posts.sort(
        key=lambda post: post["date"].astimezone(timezone.utc),
        reverse=True
    )

    return posts


def make_post_html(post):
    html_body = markdown.markdown(
        post["body"],
        extensions=["extra", "codehilite", "toc"]
    )

    image_html = ""

    if post["image"]:
        image_html = (
            f'<p><img src="{escape(post["image"])}" '
            f'alt="{escape(post["title"])}" '
            f'style="max-width:100%;height:auto;"></p>'
        )

    local_date = post["date"].astimezone(LOCAL_TIMEZONE)

    return f"""<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(post["title"])}</title>
</head>
<body>
<p><a href="../index.html">← Все новости</a></p>
<h1>{escape(post["title"])}</h1>
<p>{local_date.strftime("%d.%m.%Y %H:%M")}</p>
{image_html}
<main>{html_body}</main>
</body>
</html>"""


def make_index_html(posts):
    items = []

    for post in posts:
        local_date = post["date"].astimezone(LOCAL_TIMEZONE)

        items.append(f"""
<article>
<h2><a href="posts/{post["slug"]}.html">
{escape(post["title"])}
</a></h2>
<p>{local_date.strftime("%d.%m.%Y %H:%M")}</p>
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
                f'<img src="{escape(post["image"])}" '
                f'alt="{escape(post["title"])}">'
                + description
            )

        # Переводим время публикации в UTC
        utc_date = post["date"].astimezone(timezone.utc)
        pub_date = format_datetime(utc_date, usegmt=True)

        link = (
            f'{SITE_URL}/posts/{post["slug"]}.html'
        )

        # Защита CDATA от случайного закрытия
        description = description.replace(
            "]]>", "]]]]><![CDATA[>"
        )

        items.append(f"""
<item>
<title>{escape(post["title"])}</title>
<link>{escape(link)}</link>
<guid isPermaLink="true">{escape(link)}</guid>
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
        output_file = (
            OUTPUT_DIR / "posts" / f'{post["slug"]}.html'
        )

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
    print("Время публикации переведено в UTC.")
    print("Новые новости расположены первыми.")


if __name__ == "__main__":
    main()
