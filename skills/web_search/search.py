"""
웹 검색 및 현재 날짜/시간 조회 스크립트.

사용법:
  python skills/web_search/search.py --now          # 현재 날짜/시간
  python skills/web_search/search.py "검색어"       # 웹 검색
"""

import sys
import os
from pathlib import Path
from datetime import datetime, timezone

# Windows 터미널 한글 출력 보장
if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except AttributeError:
        pass

# .env 파일에서 환경변수 로드
try:
    from dotenv import load_dotenv
    env_path = Path(__file__).resolve().parents[2] / ".env"
    load_dotenv(env_path, override=True)
except ImportError:
    pass


def get_current_datetime() -> str:
    """현재 날짜와 시간을 로컬 타임존 및 UTC로 반환합니다."""
    try:
        # tzdata가 설치된 경우 KST 사용
        import zoneinfo
        local_tz = zoneinfo.ZoneInfo("Asia/Seoul")
        local_now = datetime.now(tz=local_tz)
        tz_name = "KST (UTC+9)"
    except Exception:
        # 폴백: 시스템 로컬 시간
        local_now = datetime.now().astimezone()
        tz_offset = local_now.utcoffset()
        hours = int(tz_offset.total_seconds() // 3600)
        tz_name = f"UTC{'+' if hours >= 0 else ''}{hours}"

    utc_now = datetime.now(timezone.utc)
    timestamp = int(utc_now.timestamp())
    weekdays_ko = ["월", "화", "수", "목", "금", "토", "일"]
    weekday_ko = weekdays_ko[local_now.weekday()]

    lines = [
        f"현재 날짜/시간: {local_now.strftime('%Y-%m-%d %H:%M:%S')} ({tz_name}, {weekday_ko}요일)",
        f"UTC 시각:       {utc_now.strftime('%Y-%m-%d %H:%M:%S')}",
        f"타임스탬프:      {timestamp}",
    ]
    return "\n".join(lines)


def web_search(query: str, max_results: int = 5) -> str:
    """Tavily API를 사용해 웹을 검색하고 결과를 반환합니다."""
    api_key = os.environ.get("TAVILY_API_KEY")
    if not api_key:
        return "[ERROR] TAVILY_API_KEY 환경변수가 설정되지 않았습니다. .env 파일을 확인하세요."

    try:
        from langchain_tavily import TavilySearch
    except ImportError:
        return (
            "[ERROR] langchain-tavily 패키지가 없습니다.\n"
            "설치: pip install langchain-tavily"
        )

    try:
        os.environ["TAVILY_API_KEY"] = api_key
        tool = TavilySearch(max_results=max_results)
        raw = tool.invoke({"query": query})
        # TavilySearch returns a list of dicts or a string
        if isinstance(raw, str):
            return f"[웹 검색 결과: \"{query}\"]\n{raw}"
        results = raw if isinstance(raw, list) else raw.get("results", [])

        if not results:
            return f"[웹 검색 결과: \"{query}\"]\n검색 결과가 없습니다."

        lines = [f"[웹 검색 결과: \"{query}\"] — {len(results)}건\n"]
        for i, r in enumerate(results, 1):
            title = r.get("title", "(제목 없음)")
            url = r.get("url", "")
            content = r.get("content", "").strip()
            # 내용이 너무 길면 잘라내기
            if len(content) > 300:
                content = content[:297] + "..."
            lines.append(f"{i}. {title}")
            lines.append(f"   URL: {url}")
            if content:
                lines.append(f"   내용: {content}")
            lines.append("")

        return "\n".join(lines).rstrip()

    except Exception as e:
        return f"[ERROR] 웹 검색 중 오류 발생: {e}"


def main():
    if len(sys.argv) < 2:
        print("사용법:")
        print("  현재 날짜/시간: python skills/web_search/search.py --now")
        print("  웹 검색:       python skills/web_search/search.py \"검색어\"")
        sys.exit(1)

    arg = sys.argv[1]

    if arg in ("--now", "-n", "--datetime", "--date", "--time"):
        print(get_current_datetime())
    else:
        query = " ".join(sys.argv[1:])
        print(web_search(query))


if __name__ == "__main__":
    main()
