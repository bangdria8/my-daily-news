
import json
import re
import html
import feedparser

from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from urllib.parse import urlencode
from pathlib import Path


# ==========================================
# 기본 설정
# ==========================================

KST = ZoneInfo("Asia/Seoul")
TODAY = datetime.now(KST).date()

BASE_DIR = Path(__file__).resolve().parent
OUTPUT_FILE = BASE_DIR / "news.json"

MAX_ARTICLES_PER_CATEGORY = 20


# ==========================================
# 뉴스 카테고리 및 검색어
# ==========================================

CATEGORIES = {
    "패션·유통": {
        "query": (
            '(국내 패션산업 OR 패션기업 OR 백화점 OR 아울렛 '
            'OR 패션 유통 OR 패션시장) when:1d'
        ),
        "exclude": [
            "해외축구",
            "프리미어리그",
            "epl",
            "라리가",
            "분데스리가",
        ],
    },

    "패딩·아우터": {
        "query": (
            '(패딩 OR 다운재킷 OR 다운점퍼 OR 아우터 '
            'OR 겨울패션 OR 패딩시장) when:1d'
        ),
        "exclude": [
            "중고거래",
            "무료나눔",
        ],
    },

    "국내 명품": {
        "query": (
            '(국내 명품시장 OR 명품 브랜드 OR 명품 소비 '
            'OR 명품 유통 OR 명품시장) when:1d'
        ),
        "exclude": [
            "해외축구",
            "프리미어리그",
        ],
    },

    "국내야구": {
        "query": (
            '(KBO OR 프로야구 OR 한국야구 OR 국내야구 '
            'OR 한국프로야구) when:1d'
        ),
        "exclude": [
            "프리미어리그",
            "해외축구",
            "EPL",
            "라리가",
            "세리에A",
            "분데스리가",
            "MLB",
            "메이저리그",
            "일본프로야구",
        ],
    },

    "테니스": {
        "query": (
            '(테니스 OR ATP OR WTA OR 테니스대회 '
            'OR 테니스선수) when:1d'
        ),
        "exclude": [
            "테니스화 광고",
        ],
    },
}


# ==========================================
# Google News RSS 주소 생성
# ==========================================

def make_rss_url(query):

    params = {
        "q": query,
        "hl": "ko",
        "gl": "KR",
        "ceid": "KR:ko",
    }

    return (
        "https://news.google.com/rss/search?"
        + urlencode(params)
    )


# ==========================================
# HTML 및 문자열 정리
# ==========================================

def clean_text(text):

    text = html.unescape(text or "")
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\s+", " ", text)

    return text.strip()


# ==========================================
# 기사 발행일 확인
# ==========================================

def get_published_date(entry):

    published = entry.get("published_parsed")

    if not published:
        published = entry.get("updated_parsed")

    if not published:
        return None

    published_datetime = datetime(
        published.tm_year,
        published.tm_mon,
        published.tm_mday,
        published.tm_hour,
        published.tm_min,
        published.tm_sec,
        tzinfo=timezone.utc,
    )

    return published_datetime.astimezone(KST)


# ==========================================
# 제외 키워드 확인
# ==========================================

def is_excluded(title, summary, exclude_words):

    text = (title + " " + summary).lower()

    for word in exclude_words:
        if word.lower() in text:
            return True

    return False


# ==========================================
# 뉴스 수집
# ==========================================

def collect_news():

    articles = []
    seen = set()

    for category, settings in CATEGORIES.items():

        print(f"[수집 시작] {category}")

        rss_url = make_rss_url(settings["query"])

        try:
            feed = feedparser.parse(rss_url)

        except Exception as error:
            print(f"[RSS 오류] {category}: {error}")
            continue

        category_count = 0

        for entry in feed.entries:

            title = clean_text(entry.get("title", ""))
            summary = clean_text(entry.get("summary", ""))
            link = entry.get("link", "").strip()

            if not title or not link:
                continue

            # 동일 기사 중복 방지
            if link in seen:
                continue

            # 발행일 확인
            published_datetime = get_published_date(entry)

            if published_datetime is None:
                continue

            # 한국 시간 기준 당일 기사만 허용
            if published_datetime.date() != TODAY:
                continue

            # 제외 키워드 확인
            if is_excluded(
                title,
                summary,
                settings["exclude"]
            ):
                continue

            # 요약이 없는 경우 대체 문구
            if not summary:
                summary = "원문 기사를 확인해 주세요."

            seen.add(link)

            articles.append({
                "category": category,
                "title": title,
                "summary": summary,
                "link": link,
                "published_at": published_datetime.isoformat(),
            })

            category_count += 1

            if category_count >= MAX_ARTICLES_PER_CATEGORY:
                break

        print(
            f"[수집 완료] {category}: "
            f"{category_count}건"
        )

    # 최신 기사부터 정렬
    articles.sort(
        key=lambda article: article["published_at"],
        reverse=True
    )

    return articles


# ==========================================
# 뉴스 파일 저장
# ==========================================

def save_news(articles):

    data = {
        "updated_at": datetime.now(KST).isoformat(),
        "articles": articles,
    }

    with open(
        OUTPUT_FILE,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            data,
            file,
            ensure_ascii=False,
            indent=2
        )

    print(f"[저장 완료] {len(articles)}건")


# ==========================================
# 프로그램 실행
# ==========================================

def main():

    print("================================")
    print("뉴스 수집 프로그램 시작")
    print(f"기준 날짜: {TODAY}")
    print("================================")

    articles = collect_news()

    save_news(articles)

    print("뉴스 수집 프로그램 종료")


if __name__ == "__main__":
    main()
