"""
Code Analysis MCP Server — 파일 관리 + Python 코드 분석

기능:
  - get_capabilities      (Resource) 서버가 지원하는 기능 목록
  - list_files             (Tool) 디렉토리 파일 목록 조회
  - read_file              (Tool) 파일 내용 읽기
  - search_in_files        (Tool) 파일 내 텍스트 검색
  - analyze_python_code    (Tool) Python 파일 구조 분석
  - run_python_snippet     (Tool) Python 코드 조각 실행

실행: python code_mcp_server.py
포트: 8091 (streamable-http)
"""

import ast
import os
import sys
import io
from pathlib import Path
from fastmcp import FastMCP

# MCP 서버 인스턴스
mcp = FastMCP(
    name="code-analyzer",
    instructions="파일을 탐색하고, Python 코드를 분석하고, 간단한 코드를 실행하는 MCP 서버입니다.",
)

# 작업 디렉토리 (서버 실행 위치 기준)
WORK_DIR = Path(".")


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Resource 정의
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@mcp.resource("info://capabilities")
def get_capabilities() -> str:
    """서버가 제공하는 기능 목록을 반환합니다."""
    return """Code Analysis MCP Server 기능:
  1. list_files: 디렉토리 내 파일 목록 조회 (확장자 필터링 가능)
  2. read_file: 파일 내용 읽기 (줄 번호 포함)
  3. search_in_files: 여러 파일에서 텍스트/패턴 검색
  4. analyze_python_code: Python 파일의 클래스, 함수, import 분석
  5. run_python_snippet: Python 코드 조각 실행 및 결과 반환"""


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Tool 정의
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@mcp.tool()
def list_files(directory: str = ".", extension: str = "") -> str:
    """디렉토리 내 파일 목록을 조회합니다.

    Args:
        directory: 조회할 디렉토리 경로 (기본값: 현재 디렉토리)
        extension: 필터링할 확장자 (예: '.py', '.ipynb'). 비어있으면 전체 파일

    Returns:
        파일 목록 (이름, 크기, 수정일)
    """
    target = WORK_DIR / directory
    if not target.exists():
        return f"디렉토리를 찾을 수 없습니다: {directory}"

    files = []
    for f in sorted(target.iterdir()):
        if f.name.startswith(".") or f.name.startswith("__"):
            continue
        if extension and not f.name.endswith(extension):
            continue
        if f.is_file():
            size = f.stat().st_size
            size_str = f"{size:,}B" if size < 1024 else f"{size/1024:.1f}KB"
            files.append(f"  {f.name:<40} {size_str:>10}")
        elif f.is_dir():
            files.append(f"  {f.name + '/':<40} {'<DIR>':>10}")

    if not files:
        return f"'{directory}'에 {'.' + extension + ' ' if extension else ''}파일이 없습니다."

    header = f"📁 {target.resolve().name}/ ({len(files)}개)"
    return header + "\n" + "\n".join(files)


@mcp.tool()
def read_file(file_path: str, start_line: int = 1, end_line: int = 100) -> str:
    """파일 내용을 줄 번호와 함께 읽습니다.

    Args:
        file_path: 읽을 파일 경로
        start_line: 시작 줄 번호 (기본값: 1)
        end_line: 끝 줄 번호 (기본값: 100)

    Returns:
        줄 번호가 포함된 파일 내용
    """
    target = WORK_DIR / file_path
    if not target.exists():
        return f"파일을 찾을 수 없습니다: {file_path}"

    try:
        content = target.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return f"텍스트 파일이 아닙니다: {file_path}"

    lines = content.splitlines()
    total = len(lines)
    start = max(1, start_line) - 1
    end = min(total, end_line)

    numbered = []
    for i, line in enumerate(lines[start:end], start=start + 1):
        numbered.append(f"{i:4d} | {line}")

    header = f"📄 {file_path} ({total}줄, {start+1}-{end}줄 표시)"
    return header + "\n" + "\n".join(numbered)


@mcp.tool()
def search_in_files(query: str, directory: str = ".", extension: str = ".py") -> str:
    """파일들에서 텍스트를 검색합니다.

    Args:
        query: 검색할 텍스트
        directory: 검색할 디렉토리 (기본값: 현재 디렉토리)
        extension: 검색 대상 파일 확장자 (기본값: .py)

    Returns:
        검색 결과 (파일명, 줄 번호, 해당 줄 내용)
    """
    target = WORK_DIR / directory
    if not target.exists():
        return f"디렉토리를 찾을 수 없습니다: {directory}"

    results = []
    for f in sorted(target.rglob(f"*{extension}")):
        if any(part.startswith(".") for part in f.parts):
            continue
        try:
            lines = f.read_text(encoding="utf-8").splitlines()
            for i, line in enumerate(lines, 1):
                if query.lower() in line.lower():
                    rel_path = f.relative_to(target)
                    results.append(f"  {rel_path}:{i}  {line.strip()}")
        except (UnicodeDecodeError, PermissionError):
            continue

    if not results:
        return f"'{query}'를 포함하는 결과가 없습니다."

    return f"🔍 '{query}' 검색 결과 ({len(results)}건)\n" + "\n".join(results[:50])


@mcp.tool()
def analyze_python_code(file_path: str) -> str:
    """Python 파일의 구조를 분석합니다 (클래스, 함수, import, 데코레이터 등).

    Args:
        file_path: 분석할 Python 파일 경로

    Returns:
        코드 구조 분석 결과
    """
    target = WORK_DIR / file_path
    if not target.exists():
        return f"파일을 찾을 수 없습니다: {file_path}"

    try:
        source = target.read_text(encoding="utf-8")
        tree = ast.parse(source)
    except SyntaxError as e:
        return f"Python 구문 오류: {e}"

    imports = []
    classes = []
    functions = []
    total_lines = len(source.splitlines())

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                imports.append(alias.name)
        elif isinstance(node, ast.ImportFrom):
            module = node.module or ""
            for alias in node.names:
                imports.append(f"{module}.{alias.name}")
        elif isinstance(node, ast.ClassDef):
            methods = [n.name for n in node.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
            decorators = [_get_decorator_name(d) for d in node.decorator_list]
            classes.append(f"  class {node.name} (line {node.lineno})")
            if decorators:
                classes[-1] += f"  @{', @'.join(decorators)}"
            if methods:
                classes.append(f"    methods: {', '.join(methods)}")
    # 최상위 함수만 수집 (클래스 메서드 제외)
    for node in ast.iter_child_nodes(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            decorators = [_get_decorator_name(d) for d in node.decorator_list]
            prefix = "async " if isinstance(node, ast.AsyncFunctionDef) else ""
            entry = f"  {prefix}def {node.name}(line {node.lineno})"
            if decorators:
                entry += f"  @{', @'.join(decorators)}"
            functions.append(entry)

    result = [f"📊 {file_path} 분석 결과 ({total_lines}줄)"]
    result.append(f"\n📦 Imports ({len(imports)}개):")
    result.extend(f"  - {imp}" for imp in imports[:20])
    if classes:
        result.append(f"\n🏗️ Classes ({len([c for c in classes if c.strip().startswith('class')])}개):")
        result.extend(classes)
    if functions:
        result.append(f"\n⚡ Functions ({len(functions)}개):")
        result.extend(functions)

    return "\n".join(result)


def _get_decorator_name(node):
    """데코레이터 노드에서 이름을 추출합니다."""
    if isinstance(node, ast.Name):
        return node.id
    elif isinstance(node, ast.Attribute):
        return f"{_get_decorator_name(node.value)}.{node.attr}"
    elif isinstance(node, ast.Call):
        return _get_decorator_name(node.func)
    return "?"


@mcp.tool()
def run_python_snippet(code: str) -> str:
    """Python 코드 조각을 실행하고 결과를 반환합니다.
    간단한 계산, 데이터 처리, 문자열 조작 등에 사용하세요.
    파일 삭제나 시스템 명령 등 위험한 작업은 차단됩니다.

    Args:
        code: 실행할 Python 코드

    Returns:
        실행 결과 (stdout 출력 또는 마지막 표현식의 값)
    """
    # 위험한 패턴 차단
    # 주의: 데모용 필터입니다. 프로덕션에서는 Docker/sandbox 환경을 사용하세요.
    dangerous = ["os.remove", "shutil.rmtree", "subprocess", "os.system", "__import__"]
    for pattern in dangerous:
        if pattern in code:
            return f"보안 정책에 의해 차단된 코드입니다: {pattern}"

    old_stdout = sys.stdout
    sys.stdout = captured = io.StringIO()

    try:
        exec_globals = {"__builtins__": __builtins__}
        exec(code, exec_globals)
        output = captured.getvalue()
        return output if output else "(실행 완료 - 출력 없음)"
    except Exception as e:
        return f"실행 오류: {type(e).__name__}: {e}"
    finally:
        sys.stdout = old_stdout


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# 서버 실행
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

if __name__ == "__main__":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

    print("Code Analysis MCP 서버 시작 (포트: 8091)")
    print(f"  작업 디렉토리: {WORK_DIR.resolve()}")
    print(f"  URL: http://localhost:8091/mcp")
    mcp.run(transport="streamable-http", port=8091)
