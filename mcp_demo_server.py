from fastmcp import FastMCP

# 1. MCP 서버 인스턴스 생성
mcp = FastMCP(
    name="demo",
    instructions="간단한 계산과 인사말을 제공하는 MCP 서버입니다.",
)

# 2. Resource 정의 — LLM에 정적/동적 데이터 제공
@mcp.resource("info://about")
def get_about() -> str:
    """서버 정보를 반환합니다."""
    return "데모 MCP 서버입니다."

# 3. Tool 정의 — LLM이 호출할 수 있는 함수
@mcp.tool()
def add(a: int, b: int) -> str:
    """두 정수를 더합니다."""
    return f"{a} + {b} = {a + b}"

@mcp.tool()
def multiply(a: int, b: int) -> str:
    """두 정수를 곱합니다."""
    return f"{a} x {b} = {a * b}"

@mcp.tool()
def get_greeting(name: str, style: str = "formal") -> str:
    """인사말을 생성합니다."""
    if style == "casual":
        return f"안녕 {name}! 반가워~"
    return f"안녕하세요, {name}님."

# 4. 서버 실행 — Streamable-HTTP 트랜스포트
if __name__ == "__main__":
    mcp.run(transport="streamable-http", port=8090)
