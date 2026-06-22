"""
인터랙티브 모드 — 사용자 입력받아서 작업일보 추출
크레딧 있으면 실제 API 호출, 없으면 프롬프트만 미리보기
"""

import json
import os
import sys
sys.path.insert(0, os.path.dirname(__file__))
from anthropic import Anthropic
from daily_report_extractor import extract, SYSTEM_PROMPT, USER_TEMPLATE

def preview_prompt(report: str):
    """API 호출 전에 프롬프트 미리보기"""
    print("\n" + "="*70)
    print("📋 Claude에게 전송될 프롬프트 미리보기")
    print("="*70)
    print("\n[시스템 프롬프트]")
    print(SYSTEM_PROMPT[:500] + "...")
    print("\n[사용자 입력]")
    print(USER_TEMPLATE.format(report=report))
    print("\n" + "="*70)


def interactive_mode():
    """인터랙티브 추출 모드"""
    api_key = os.environ.get("ANTHROPIC_API_KEY")

    if not api_key:
        print("⚠️  API 키가 설정되지 않았습니다.")
        print("설정: export ANTHROPIC_API_KEY=sk-ant-...")
        use_api = False
    else:
        use_api = True
        client = Anthropic()
        print("✓ API 키 감지됨. 실제 Claude API로 처리합니다.")

    print("\n" + "="*70)
    print("🔧 작업일보 추출기 — 인터랙티브 모드")
    print("="*70)
    print("\n현장 보고를 입력하세요. (종료: 'quit' 또는 'exit')\n")

    while True:
        print("-" * 70)
        report = input("📝 현장 보고 입력: ").strip()

        if report.lower() in ['quit', 'exit', 'q']:
            print("\n👋 종료합니다.")
            break

        if not report:
            print("❌ 빈 입력입니다. 다시 시도하세요.\n")
            continue

        print("\n⏳ 처리 중...\n")

        if not use_api:
            # API 키 없음 → 프롬프트만 미리보기
            preview_prompt(report)
            print("\n💡 팁: API 키를 설정하면 실제 결과를 볼 수 있습니다.")
            print("   export ANTHROPIC_API_KEY=sk-ant-... && python3 -m src.daily_report_extractor_interactive")
            continue

        try:
            # 실제 API 호출
            result = extract(report, client)

            print("✅ 추출 성공!\n")
            print(json.dumps(result, ensure_ascii=False, indent=2))

            # 확인필요 필드 하이라이트
            if result.get("_확인필요"):
                print(f"\n⚠️  확인 필요한 필드:")
                for field in result["_확인필요"]:
                    print(f"   - {field}")

        except Exception as e:
            if "too low" in str(e).lower() or "credit" in str(e).lower():
                print("❌ 크레딧이 부족합니다.")
                print("   Anthropic console에서 크레딧을 충전하세요: console.anthropic.com")
                preview_prompt(report)
            else:
                print(f"❌ 오류 발생: {e}")
                preview_prompt(report)

        print()


def batch_mode(file_path: str):
    """파일에서 여러 보고를 읽어서 일괄 처리"""
    if not os.environ.get("ANTHROPIC_API_KEY"):
        print("❌ API 키가 필요합니다.")
        return

    if not os.path.exists(file_path):
        print(f"❌ 파일을 찾을 수 없습니다: {file_path}")
        return

    client = Anthropic()
    results = []

    with open(file_path, 'r', encoding='utf-8') as f:
        reports = [line.strip() for line in f if line.strip()]

    print(f"🔄 {len(reports)}개의 보고를 처리합니다...\n")

    for i, report in enumerate(reports, 1):
        print(f"[{i}/{len(reports)}] {report[:50]}...")
        try:
            result = extract(report, client)
            results.append({
                "입력": report,
                "결과": result
            })
            print(f"     ✓ 완료")
        except Exception as e:
            print(f"     ✗ 오류: {e}")
            results.append({
                "입력": report,
                "오류": str(e)
            })

    # 결과 저장
    output_file = file_path.replace('.txt', '_results.json')
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(results, f, ensure_ascii=False, indent=2)

    print(f"\n✅ 결과 저장됨: {output_file}")


if __name__ == "__main__":
    import sys

    if len(sys.argv) > 1:
        # batch 모드
        batch_mode(sys.argv[1])
    else:
        # interactive 모드
        interactive_mode()
