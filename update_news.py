import feedparser
import json
import re
import html
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from urllib.parse import quote
from email.utils import parsedate_to_datetime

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

KST = ZoneInfo("Asia/Seoul")

def clean_text(value):
    value = html.unescape(value or "")
    value = re.sub(r"<[^>]+>", " ", value)
    return re.sub(r"\s+", " ", value).strip()

def get_kst_date(entry):
    published = entry.get("published")

    if not published:
        return None

    try:
        dt = parsedate_to_datetime(published)

        if dt.tzinfo is None:
            return None

        return dt.astimezone(KST)
    except Exception:
        return None

def collect_news():
    articles = []
    seen = set()

    today = datetime.now(KST).date()

    for category, queries in CATEGORIES.items():
        for query in queries:
            url = (
                "https://news.google.com/rss/search?q="
                + quote(query + " when:1d")
                + "&hl=ko&gl=KR&ceid=KR:ko"
            )

            feed = feedparser.parse(url)

            for entry in feed.entries:
                published_date = get_kst_date(entry)

                # 한국시간 기준 오늘 작성된 기사만 허용
                if published_date is None:
                    continue

                if published_date.date() != today:
                    continue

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
                    "date": published_date.isoformat()
                })

    articles.sort(
        key=lambda x: x["date"],
        reverse=True
    )

    return articles

if __name__ == "__main__":
    articles = collect_news()

    data = {
        "updated_at": datetime.now(KST).isoformat(),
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

    print(f"오늘 날짜: {datetime.now(KST).date()}")
    print(f"당일 뉴스 수집 완료: {len(articles)}건")
