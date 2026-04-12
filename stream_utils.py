"""LangGraph 에이전트 토큰 레벨 스트리밍 유틸리티.

astream_events(v2) 기반으로 툴 유무와 관계없이 안정적인 토큰 스트리밍을 제공합니다.

사용법:
    from stream_utils import stream_print, stream_with_markdown

    # 터미널/기본 출력
    await stream_print(agent, "서울 날씨 알려줘")

    # Jupyter 마크다운 렌더링
    await stream_with_markdown(agent, "서울과 부산 날씨 비교해줘")
"""

from langchain_core.messages import HumanMessage


def _normalize_input(user_message):
    """str / HumanMessage / 메시지 리스트를 에이전트 입력 형태로 정규화합니다."""
    if isinstance(user_message, str):
        return {"messages": [{"role": "user", "content": user_message}]}
    if isinstance(user_message, HumanMessage):
        return {"messages": [user_message]}
    if isinstance(user_message, list):
        return {"messages": user_message}
    if isinstance(user_message, dict) and "messages" in user_message:
        return user_message
    if isinstance(user_message, dict) and "role" in user_message and "content" in user_message:
        return {"messages": [user_message]}
    raise TypeError(
        f"지원하지 않는 입력 타입: {type(user_message)}. "
        "str, HumanMessage, 메시지 리스트, 또는 dict를 사용하세요."
    )


async def stream_print(agent, user_message, *, max_tool_result=200, verbose=False, **kwargs):
    """에이전트 응답을 토큰 단위로 print 출력합니다.

    Args:
        max_tool_result: Tool 결과 출력 최대 글자수 (기본 200). verbose=True이면 무시됨.
        verbose: True이면 Tool 결과를 잘라내지 않고 전체 출력.

    Returns:
        str: 수집된 LLM 응답 텍스트
    """
    agent_input = _normalize_input(user_message)
    collected = ""

    async for event in agent.astream_events(agent_input, version="v2", **kwargs):
        kind = event["event"]

        if kind == "on_chat_model_stream":
            content = event["data"]["chunk"].content
            if content:
                collected += content
                print(content, end="", flush=True)

        elif kind == "on_tool_start":
            print(f"\n🔧 Tool 호출: {event['name']}:  {event['data']}")

        elif kind == "on_tool_end":
            result = (
                event["data"].content
                if hasattr(event["data"], "content")
                else str(event["data"])
            )
            print(f"✅ Tool 결과: {result if verbose else result[:max_tool_result]}")

    print()
    return collected


async def stream_with_markdown(agent, user_message, *, max_tool_result=200, verbose=False, **kwargs):
    """에이전트 응답을 Jupyter에서 마크다운으로 실시간 렌더링합니다.

    clear_output + display(Markdown(...))로 ChatGPT/Claude 웹과 유사한 UX를 구현합니다.

    Args:
        max_tool_result: Tool 결과 출력 최대 글자수 (기본 200). verbose=True이면 무시됨.
        verbose: True이면 Tool 결과를 잘라내지 않고 전체 출력.

    Returns:
        str: 수집된 LLM 응답 텍스트
    """
    from IPython.display import display, Markdown, clear_output

    agent_input = _normalize_input(user_message)
    all_text = ""     # 반환용 전체 텍스트
    collected = ""    # 현재 LLM 구간의 텍스트 (도구 호출 시 리셋)
    tool_logs = ""    # 누적 로그 (이전 텍스트 + 도구 로그가 시간순으로 쌓임)

    async for event in agent.astream_events(agent_input, version="v2", **kwargs):
        kind = event["event"]

        if kind == "on_chat_model_stream":
            chunk = event["data"]["chunk"].content
            if chunk:
                collected += chunk
                all_text += chunk
                clear_output(wait=True)
                if tool_logs:
                    display(Markdown(tool_logs + "\n---\n" + collected))
                else:
                    display(Markdown(collected))

        elif kind == "on_tool_start":
            # 도구 호출 전까지의 텍스트를 로그에 합류 → 순서 보존
            if collected:
                tool_logs += collected + "\n\n"
                collected = ""
            tool_logs += f"🔧 **Tool 호출**: `{event['name']}` — `{event['data']}`\n\n"
            clear_output(wait=True)
            display(Markdown(tool_logs + "\n_도구 실행 중..._"))

        elif kind == "on_tool_end":
            result = (
                event["data"].content
                if hasattr(event["data"], "content")
                else str(event["data"])
            )
            display_result = result if verbose else result[:max_tool_result]
            tool_logs += f"✅ **결과**: {display_result}\n\n"

    return all_text
