"""
데모 모드 — 샘플 데이터로 인터랙티브하게 작동하는 모습 보여주기
실제 API 없이 채점 로직만 테스트
"""

import json
import sys
import os
sys.path.insert(0, os.path.dirname(__file__))
from daily_report_extractor import SAMPLES, score, got_at


def demo_mode():
    """데모 모드: 샘플 중 선택해서 결과 확인"""
    print("\n" + "="*70)
    print("🎬 데모 모드 — 샘플 데이터로 추출 결과 미리보기")
    print("="*70)
    print("\n현재 샘플:")
    for i, s in enumerate(SAMPLES, 1):
        print(f"  [{i}] {s['input'][:50]}...")

    while True:
        print("\n" + "-"*70)
        choice = input("샘플 번호 선택 (1-3, exit): ").strip()

        if choice.lower() in ['exit', 'quit', 'q']:
            print("\n👋 종료합니다.")
            break

        try:
            idx = int(choice) - 1
            if not (0 <= idx < len(SAMPLES)):
                print("❌ 유효하지 않은 번호입니다.")
                continue
        except ValueError:
            print("❌ 숫자를 입력하세요.")
            continue

        sample = SAMPLES[idx]
        result = sample["gold"]

        print(f"\n📝 입력: {sample['input']}")
        print(f"\n✅ 추출 결과:\n")
        print(json.dumps(result, ensure_ascii=False, indent=2))

        print(f"\n📊 필드별 채점:")
        field_hits = field_total = 0
        for path, ok in score(result, sample["gold"]):
            if isinstance(ok, str):  # 라인아이템 n/m
                c, t = map(int, ok.split("/"))
                field_hits += c
                field_total += t
                mark = "✓" if c == t else "✗"
                print(f"   [{mark}] {path:<28} {ok}")
            else:
                field_hits += int(ok)
                field_total += 1
                mark = "✓" if ok else "✗"
                print(f"   [{mark}] {path:<28} {got_at(result, path)!r}")

        accuracy = 100 * field_hits / field_total
        print(f"\n정확도: {field_hits}/{field_total} ({accuracy:.1f}%)")


def custom_input_mode():
    """사용자 정의 입력 모드 (설명만 제공)"""
    print("\n" + "="*70)
    print("✏️  커스텀 입력 모드")
    print("="*70)
    print("""
현장 보고를 직접 입력하려면:

  python3 -m src.daily_report_extractor_interactive

이 모드에서는:
  • API 키 없으면 → Claude 프롬프트 미리보기
  • API 키 있으면 → 실제 Claude 호출해서 결과 반환
  • 크레딧 부족 → 프롬프트 + 안내 메시지

또는 일괄 처리 모드:

  python3 -m src.daily_report_extractor_interactive reports.txt

위 명령으로 reports.txt 파일의 각 줄을 일괄 처리해서
results.json 으로 저장합니다.
""")


if __name__ == "__main__":
    print("\n🎯 작업일보 추출기 — 데모")
    print("="*70)
    print("\n1. 샘플로 미리보기 (즉시 결과)")
    print("2. 커스텀 입력 (API 필요)\n")

    choice = input("선택 (1 또는 2): ").strip()

    if choice == "1":
        demo_mode()
    elif choice == "2":
        custom_input_mode()
    else:
        print("❌ 유효하지 않은 선택입니다.")
