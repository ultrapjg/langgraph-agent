"""
Slack MCP Server — FastMCP 기반 Slack 채널 연동 서버

기능:
  - get_channel_info      (Resource) 채널 정보 조회
  - get_channel_messages   (Tool) 최근 N시간 메시지 조회
  - post_message           (Tool) 채널에 메시지 전송
  - add_reaction           (Tool) 메시지에 이모지 리액션 추가
  - reply_to_thread        (Tool) 스레드에 답글 전송

실행: python slack_mcp_server.py
포트: 8084 (streamable-http)
"""

import os
from datetime import datetime, timezone, timedelta
from pathlib import Path

from dotenv import load_dotenv
from fastmcp import FastMCP

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# 환경변수 로드
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

load_dotenv(Path(".env"))

_required = ["SLACK_BOT_TOKEN", "SLACK_CHANNEL_ID"]
_missing = [v for v in _required if not os.getenv(v)]
if _missing:
    print(f"환경변수가 설정되지 않았습니다: {', '.join(_missing)}")
    print("  env 파일에 SLACK_BOT_TOKEN, SLACK_CHANNEL_ID를 추가하세요.")
    exit(1)

SLACK_BOT_TOKEN = os.environ["SLACK_BOT_TOKEN"]
SLACK_CHANNEL_ID = os.environ["SLACK_CHANNEL_ID"]

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Slack 클라이언트 & FastMCP 서버 초기화
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

from slack_sdk import WebClient
from slack_sdk.errors import SlackApiError

slack = WebClient(token=SLACK_BOT_TOKEN)

mcp = FastMCP(
    name="slack",
    instructions="Slack 채널의 대화를 조회하고, 메시지를 보내고, 리액션을 추가하고, 스레드에 답글을 다는 MCP 서버입니다.",
)

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# 헬퍼 함수
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

_user_cache: dict[str, str] = {}


def _resolve_user(user_id: str) -> str:
    """Slack user ID → 표시 이름 (캐시 사용)."""
    if user_id not in _user_cache:
        try:
            info = slack.users_info(user=user_id)
            profile = info["user"]["profile"]
            _user_cache[user_id] = (
                profile.get("display_name") or profile.get("real_name") or user_id
            )
        except SlackApiError:
            _user_cache[user_id] = user_id
    return _user_cache[user_id]


def _fetch_messages(hours: int = 24) -> list[dict]:
    """Slack API로 최근 N시간 메시지를 페이지네이션하여 가져온다."""
    oldest_ts = str((datetime.now(timezone.utc) - timedelta(hours=hours)).timestamp())

    all_messages: list[dict] = []
    cursor = None

    while True:
        kwargs = {"channel": SLACK_CHANNEL_ID, "oldest": oldest_ts, "limit": 200, "inclusive": True}
        if cursor:
            kwargs["cursor"] = cursor

        resp = slack.conversations_history(**kwargs)
        all_messages.extend(resp.get("messages", []))

        cursor = resp.get("response_metadata", {}).get("next_cursor")
        if not cursor:
            break

    all_messages.sort(key=lambda m: float(m.get("ts", "0")))
    return all_messages


def _format_messages(messages: list[dict]) -> str:
    """메시지 리스트를 읽기 좋은 텍스트로 변환."""
    lines = []
    for msg in messages:
        if msg.get("subtype") in ("channel_join", "channel_leave", "bot_message"):
            continue

        user_name = _resolve_user(msg.get("user", "unknown"))
        ts = float(msg.get("ts", "0"))
        dt = datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%Y-%m-%d %H:%M")
        text = msg.get("text", "").strip()

        if text:
            lines.append(f"[{dt}] (ts:{msg.get('ts','')}) {user_name}: {text}")

    return "\n".join(lines) if lines else "(메시지 없음)"


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Resource 정의
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@mcp.resource("info://channel")
def get_channel_info() -> str:
    """연결된 Slack 채널의 이름, ID, 멤버 수, 주제, 목적을 반환합니다."""
    try:
        resp = slack.conversations_info(channel=SLACK_CHANNEL_ID)
        ch = resp["channel"]
        return (
            f"채널 정보:\n"
            f"  이름: #{ch.get('name', 'unknown')}\n"
            f"  ID: {SLACK_CHANNEL_ID}\n"
            f"  멤버 수: {ch.get('num_members', '?')}\n"
            f"  주제: {ch.get('topic', {}).get('value') or '(없음)'}\n"
            f"  목적: {ch.get('purpose', {}).get('value') or '(없음)'}"
        )
    except SlackApiError as e:
        return f"채널 정보를 가져올 수 없습니다: {e.response['error']}"


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Tool 정의
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@mcp.tool()
def get_channel_messages(hours: int = 24) -> str:
    """Slack 채널에서 최근 N시간 동안의 메시지를 가져옵니다.

    Args:
        hours: 몇 시간 이내의 메시지를 가져올지 (기본값: 24시간)

    Returns:
        시간순으로 정렬된 대화 내용
    """
    try:
        messages = _fetch_messages(hours=hours)
        if not messages:
            return f"최근 {hours}시간 동안 메시지가 없습니다."

        formatted = _format_messages(messages)
        count = len([m for m in messages if m.get("subtype") not in ("channel_join", "channel_leave", "bot_message")])
        return f"최근 {hours}시간 메시지 ({count}개)\n{'━' * 40}\n{formatted}"
    except SlackApiError as e:
        return f"메시지를 가져오지 못했습니다: {e.response['error']}"


@mcp.tool()
def post_message(message: str) -> str:
    """Slack 채널에 메시지를 전송합니다.

    Args:
        message: 전송할 메시지 내용

    Returns:
        전송 결과
    """
    try:
        resp = slack.chat_postMessage(channel=SLACK_CHANNEL_ID, text=message)
        return f"메시지가 전송되었습니다. (ts: {resp.get('ts', '')})"
    except SlackApiError as e:
        return f"메시지 전송 실패: {e.response['error']}"


@mcp.tool()
def add_reaction(message_ts: str, emoji: str) -> str:
    """Slack 메시지에 이모지 리액션을 추가합니다.

    Args:
        message_ts: 리액션을 달 메시지의 타임스탬프 (예: "1740000000.000000")
        emoji: 이모지 이름 (예: "thumbsup", "heart", "fire", "eyes")

    Returns:
        리액션 추가 결과
    """
    try:
        slack.reactions_add(channel=SLACK_CHANNEL_ID, timestamp=message_ts, name=emoji)
        return f":{emoji}: 리액션이 메시지(ts:{message_ts})에 추가되었습니다."
    except SlackApiError as e:
        return f"리액션 추가 실패: {e.response['error']}"


@mcp.tool()
def reply_to_thread(thread_ts: str, message: str) -> str:
    """Slack 메시지의 스레드에 답글을 전송합니다.

    Args:
        thread_ts: 답글을 달 원본 메시지의 타임스탬프 (예: "1740000000.000000")
        message: 답글 내용

    Returns:
        답글 전송 결과
    """
    try:
        resp = slack.chat_postMessage(
            channel=SLACK_CHANNEL_ID, text=message, thread_ts=thread_ts
        )
        return f"스레드 답글이 전송되었습니다. (ts: {resp.get('ts', '')})"
    except SlackApiError as e:
        return f"스레드 답글 전송 실패: {e.response['error']}"


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# 서버 실행
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

if __name__ == "__main__":
    import sys, io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

    print("Slack MCP 서버 시작 (포트: 8084)")
    print(f"  채널 ID: {SLACK_CHANNEL_ID}")
    print(f"  URL: http://localhost:8084/mcp")
    mcp.run(transport="streamable-http", port=8084)
