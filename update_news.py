import feedparser
import json
import re
import html
from datetime import datetime, timezone
from urllib.parse import quote

CATEGORIES = {
    "패션·유통": [
        "국내 패션산업",
        "국내 백화점 패션 유통",
        "국내 아울렛 패션 유통"
    ],
    "패딩·아우터": [
        "패딩 아우터 시장",
        "다운 재킷 패션 브랜드"
    ],
    "국내 명품": [
        "국내 명품 시장 럭셔리 패션"
    ],
    "국내야구": [
        "KBO 프로야구"
    ],
    "테니스": [
        "국내 테니스 ATP WTA"
    ]
}

def clean_text(value):
    value = html.unescape(value or "")
    value = re.sub(r"<[^>]+>", " ", value)
    return re.sub(r"\s+", " ", value).strip()

def collect_news():
    articles = []
    seen = set()

    for category, queries in CATEGORIES.items():
        for query in queries:
            url = (
                "https://news.google.com/rss/search?q="
                + quote(query)
                + "&hl=ko&gl=KR&ceid=KR:ko"
            )

            feed = feedparser.parse(url)

            for entry in feed.entries:
                link = entry.get("link", "")
                title = clean_text(entry.get("title", ""))

                if not link or not title or link in seen:
                    continue

                seen.add(link)

                summary = clean_text(
                    entry.get("summary", "")
                )

                if not summary:
                    summary = "원문 기사를 확인해 주세요."

                articles.append({
                    "category": category,
                    "title": title,
                    "summary": summary,
                    "link": link,
                    "date": entry.get("published", "")
                })

    articles.sort(
        key=lambda x: x["date"],
        reverse=True
    )

    return articles

if __name__ == "__main__":
    articles = collect_news()

    data = {
        "updated_at": datetime.now(
            timezone.utc
        ).isoformat(),
        "articles": articles
    }

    with open(
        "news.json",
        "w",
        encoding="utf-8"
    ) as file:
        json.dump(
            data,
            file,
            ensure_ascii=False,
            indent=2
        )
