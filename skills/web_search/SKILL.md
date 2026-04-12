---
name: web-search
description: 웹 검색 및 현재 날짜/시간 조회. 최신 뉴스, 실시간 정보, 현재 날짜·시간이 필요한 모든 작업에 사용하세요.
metadata:
  type: cli-tool
  version: "1.0"
---

## 기능

- **현재 날짜/시간 조회**: 시스템 시각과 타임존 정보를 반환합니다.
- **웹 검색**: Tavily API를 통해 최신 웹 정보를 검색합니다.

## 스크립트 사용법

### 현재 날짜/시간 확인

```bash
python skills/web_search/search.py --now
```

출력 예시:
```
현재 날짜/시간: 2026-04-10 14:32:05 (KST, UTC+9)
UTC 시각: 2026-04-10 05:32:05
타임스탬프: 1744263125
```

### 웹 검색

```bash
python skills/web_search/search.py "검색어"
```

출력 예시:
```
[웹 검색 결과: "최신 AI 뉴스"]
1. 제목: ...
   URL: https://...
   내용: ...
...
```

## 환경 변수

- `TAVILY_API_KEY`: Tavily API 키 (`.env` 파일에서 자동 로드)

## 주요 활용 시나리오

- 지식 컷오프 이후 최신 정보 확인
- 현재 날짜/시간 기반 계산 (오늘 기준 D-day, 요일 등)
- 실시간 뉴스, 가격, 환율 등 동적 데이터 조회
