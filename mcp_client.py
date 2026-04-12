"""
MCP STDIO 클라이언트 — langchain_mcp_adapters 기반

math_server.py와 weather_server.py에 STDIO 방식으로 연결하여
에이전트를 구성하고 도구를 호출합니다.
"""

import asyncio
import sys
import os

from dotenv import load_dotenv

load_dotenv(".env", override=True)

from langchain_mcp_adapters.client import MultiServerMCPClient
from langchain.agents import create_agent

# .venv 의 python 경로
PYTHON = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".venv", "Scripts", "python.exe")
BASE_DIR = os.path.dirname(os.path.abspath(__file__))


async def main():
    # 1. STDIO 방식으로 MCP 서버 연결
    client = MultiServerMCPClient(
        {
            "math": {
                "command": PYTHON,
                "args": [os.path.join(BASE_DIR, "math_server.py")],
                "transport": "stdio",
            },
            "weather": {
                "command": PYTHON,
                "args": [os.path.join(BASE_DIR, "weather_server.py")],
                "transport": "stdio",
            },
        }
    )

    # 2. MCP 도구 로드
    tools = await client.get_tools()
    print(f"로드된 도구 수: {len(tools)}")
    for t in tools:
        print(f"  - {t.name}: {t.description[:60]}")

    # 3. 에이전트 생성
    agent = create_agent(
        "gpt-5.1",
        tools=tools,
        system_prompt="중간 과정을 매번 간략히 설명하세요.",
    )

    # 4. Math 도구 테스트
    print("\n--- Math 도구 테스트 ---")
    result = await agent.ainvoke(
        {"messages": [{"role": "user", "content": "3과 7을 더하고, 그 결과에 5를 곱해줘."}]}
    )
    print(result["messages"][-1].content)

    # 5. Weather 도구 테스트
    print("\n--- Weather 도구 테스트 ---")
    result = await agent.ainvoke(
        {"messages": [{"role": "user", "content": "캘리포니아(CA)의 현재 기상 경보를 확인해줘."}]}
    )
    print(result["messages"][-1].content)


if __name__ == "__main__":
    asyncio.run(main())
