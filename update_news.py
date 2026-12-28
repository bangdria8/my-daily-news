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
    "명품": [
        "명품 시장 럭셔리 패션"
    ],
    "국내야구": [
        "KBO 프로야구"
        "KBO 구단 선수 경기",
        "프로야구 FA 트레이드 신인"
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

# 국내야구 카테고리에서 해외축구 기사 제외
if category == "국내야구":
    exclude_words = [
        "프리미어리그", "EPL", "라리가",
        "분데스리가", "세리에A", "리그앙",
        "챔피언스리그", "유로파리그",
        "해외축구", "유럽축구", "손흥민",
        "김민재", "이강인", "토트넘",
        "맨체스터", "리버풀", "아스널",
        "바르셀로나", "레알 마드리드"
    ]

    text_to_check = title + " " + summary

    if any(word.lower() in text_to_check.lower()
           for word in exclude_words):
        continue

seen.add(link)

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
