"""
Mock 버전 — Claude API 없이 로컬 테스트 가능
정답 예시를 하드코딩하여 채점 로직 검증
"""

import json
import sys
import os
sys.path.insert(0, os.path.dirname(__file__))
from daily_report_extractor import SAMPLES, score, got_at


def mock_extract(index: int) -> dict:
    """샘플 인덱스로 정답을 반환 (실제로는 Claude API 호출)"""
    sample = SAMPLES[index]
    return sample["gold"]


def main():
    print("🔧 Mock 모드 — 정답 데이터로 채점 로직 검증\n")

    field_hits = field_total = 0
    for i, s in enumerate(SAMPLES, 1):
        print(f"\n{'='*70}\n[샘플 {i}] {s['input'][:40]}...")
        got = mock_extract(i - 1)  # 정답 반환
        print(json.dumps(got, ensure_ascii=False, indent=2))

        print("  -- 필드별 채점 --")
        for path, ok in score(got, s["gold"]):
            if isinstance(ok, str):  # 라인아이템 n/m
                c, t = map(int, ok.split("/"))
                field_hits += c
                field_total += t
                mark = "OK" if c == t else "  "
                print(f"   [{mark}] {path:<28} {ok}")
            else:
                field_hits += int(ok)
                field_total += 1
                print(f"   [{'OK' if ok else 'XX'}] {path:<28} {got_at(got, path)!r}")

    print(f"\n{'='*70}\n전체 필드 정확도: {field_hits}/{field_total} "
          f"({100*field_hits/field_total:.1f}%)")
    print("\n✓ Mock 모드 테스트 완료. 실제 API는 크레딧 충전 후 실행하세요.")


if __name__ == "__main__":
    main()
