---
name: marketing-analytics
description: 마케팅 캠페인 성과 분석 및 광고비 대비 수익률(ROAS) 계산
metadata:
  type: cli-tool
---

## 데이터베이스 구조 (Tables)
마케팅 데이터베이스는 다음과 같은 구조로 되어 있습니다.

### campaigns
| 컬럼 | 타입 | 설명 |
|---|---|---|
| id | INTEGER | 캠페인 고유 ID |
| name | TEXT | 캠페인 이름 (예: 여름_할인_이벤트) |
| spend | REAL | 지출한 광고비 |
| revenue | REAL | 캠페인을 통해 발생한 수익 |