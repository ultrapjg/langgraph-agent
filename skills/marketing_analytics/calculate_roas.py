import sys

# 인자값이 부족할 경우 안내 메시지 출력
if len(sys.argv) < 3:
    print("사용법: python calculate_roas.py [광고비] [수익]")
    sys.exit(1)

try:
    spend = float(sys.argv[1])
    revenue = float(sys.argv[2])
    
    # ROAS (광고비 대비 수익률) 계산
    roas = (revenue / spend) * 100
    
    print(f"[마케팅 분석 결과]")
    print(f"- 지출한 광고비: {spend:,.0f}원")
    print(f"- 발생한 수익: {revenue:,.0f}원")
    print(f"=> 계산된 ROAS: {roas:.2f}%")
except ValueError:
    print("[ERROR] 광고비와 수익은 숫자로 입력해야 합니다.")