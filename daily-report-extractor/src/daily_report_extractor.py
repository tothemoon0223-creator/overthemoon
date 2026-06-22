"""
작업일보 추출기 — (가) 단계 PoC
====================================
비정형 현장 보고 텍스트  →  Unifier 멀티탭 구조에 맞는 작업일보 JSON

설계 의도
- 입력은 '문자열' 하나. 이 텍스트가 키보드에서 왔는지 STT 전사본에서 왔는지
  extract()는 모른다. 그래서 (나)에서 음성을 붙일 때는 이 함수 앞에
  stt(audio) -> text 한 칸만 끼우면 된다. (파일 맨 아래 STT_ATTACH_POINT 참고)
- 출력 JSON은 처음부터 Unifier 모양: 갑지(upper form) + 을지(3개 탭).
  을지의 물량 / 투입인원 / 장비 배열이 각각 Unifier Detail Form 탭 하나에 대응한다.
  나중에 REST로 보낼 때 각 배열 -> _bp_lineitems(uuu_tab_id=탭이름) 으로 1:1 변환.

실행
    pip install anthropic
    export ANTHROPIC_API_KEY=...
    python -m src.daily_report_extractor
"""

import json
import os
import re
from anthropic import Anthropic

MODEL = "claude-sonnet-4-6"   # 추출 용도엔 sonnet이면 충분. 필요시 교체.

# ---------------------------------------------------------------------------
# 1) 통제 어휘 (Unifier 풀다운에 대응 — 실제 BP 풀다운 값으로 교체할 자리)
# ---------------------------------------------------------------------------
공종_목록 = ["토공", "철근", "형틀", "콘크리트", "미장", "설비", "전기", "방수", "조적", "해체"]

# ---------------------------------------------------------------------------
# 2) 추출 프롬프트
# ---------------------------------------------------------------------------
SYSTEM_PROMPT = f"""너는 건설 작업일보 작성 보조다.
입력은 현장에서 말 또는 메신저로 전달된 비정형 보고이며, 음성 전사(STT) 오류가 섞여 있을 수 있다.
아래 JSON 스키마로만 출력한다. JSON 외 텍스트는 절대 출력하지 않는다.

[스키마]
{{
  "갑지": {{
    "일자": "YYYY-MM-DD 또는 null",
    "현장공구": "문자열 또는 null",
    "공종": "아래 공종_목록 중 하나 또는 null",
    "위치": "동/층/구역 또는 null",
    "날씨": "문자열 또는 null"
  }},
  "을지": {{
    "물량":   [{{"작업내용": "...", "물량": 숫자 or null, "단위": "...", "진행률": "...|null"}}],
    "투입인원": [{{"직종": "...", "인원수": 정수}}],
    "장비":   [{{"장비명": "...", "수량": 정수}}]
  }},
  "안전사항": {{"TBM실시": true/false/null, "위험성평가실시": true/false/null, "안전이슈": "...|null"}},
  "익일작업계획": "문자열 또는 null",
  "특이사항": "문자열 또는 null",
  "_확인필요": ["입력에 정보가 없어 비워둔 필드 경로 목록"]
}}

[규칙]
1. 입력에 없는 값은 절대 추측하지 않는다. null 로 두고, 그 필드 경로를 "_확인필요"에 넣는다.
   (작업일보는 사람이 검수 후 결재하는 문서다. 그럴듯하게 채우는 것보다 '비었음' 표시가 안전하다.)
2. "공종"은 반드시 이 목록에서만 고른다: {공종_목록}. 애매하면 null.
3. 물량 / 투입인원 / 장비는 항목별로 분리한다.
   - 인원은 직종별로 쪼갠다. 예: "형틀 8명에 신호수 1명" -> [형틀목공 8], [신호수 1]
   - 숫자와 단위(루베, ㎥, 명, 대, m)는 원문 의미 그대로 보존한다. "2루베"는 물량 2, 단위 "루베".
4. STT 오류로 보이는 단어는 음가가 비슷한 현장 용어로 교정해 해석한다.
   예: "갱품"->"갱폼", "이루배"->"2루베", "먹매김"은 그대로 둔다.
5. 날씨 때문에 작업이 지연/중단된 정황은 날씨 또는 특이사항에 담는다."""

USER_TEMPLATE = "다음 현장 보고를 작업일보 JSON으로 변환하라.\n\n---\n{report}\n---"


# ---------------------------------------------------------------------------
# 3) 추출 함수 — 입력은 문자열 하나. 이 경계가 (나) 음성 부착의 핵심.
# ---------------------------------------------------------------------------
def extract(transcript: str, client: Anthropic) -> dict:
    """현장 보고 텍스트 -> 작업일보 dict. transcript가 어디서 왔는지는 신경쓰지 않는다."""
    resp = client.messages.create(
        model=MODEL,
        max_tokens=1500,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": USER_TEMPLATE.format(report=transcript)}],
    )
    text = "".join(b.text for b in resp.content if b.type == "text")
    text = re.sub(r"^```(?:json)?|```$", "", text.strip(), flags=re.MULTILINE).strip()
    return json.loads(text)


# ---------------------------------------------------------------------------
# 4) 샘플 + 정답(gold). 실제 데이터가 없으니 도메인 지식으로 직접 만든 것.
#    일부러 까다로운 것(날씨로 인한 작업 중단, 직종 분리, 루베 단위, STT 오류)을 담았다.
# ---------------------------------------------------------------------------
SAMPLES = [
    {
        "input": "오늘 오전엔 비 와서 작업 못 하고 오후부터 움직였어요. 3층 갱품 설치했고 "
                 "형틀 8명에 신호수 1명 붙었습니다. 타워크레인 1대 썼고요. 자재가 점심때 "
                 "들어와서 좀 밀렸어요. 내일은 4층 먹매김 들어갑니다.",
        "gold": {
            "갑지": {"공종": "형틀", "위치": "3층"},
            "을지": {
                "투입인원": [{"직종": "형틀목공", "인원수": 8}, {"직종": "신호수", "인원수": 1}],
                "장비": [{"장비명": "타워크레인", "수량": 1}],
            },
            "익일작업계획": "4층 먹매김",
        },
    },
    {
        "input": "B동 지하2층 철근배근 끝냈고 철근공 6명 들어왔습니다. 폐기물 이루배 반출했고요. "
                 "아침에 TBM이랑 위험성평가 했습니다. 특이사항 없음.",
        "gold": {
            "갑지": {"공종": "철근", "위치": "B동 지하2층"},
            "을지": {
                "투입인원": [{"직종": "철근공", "인원수": 6}],
                "물량": [{"작업내용": "폐기물 반출", "물량": 2, "단위": "루베"}],
            },
            "안전사항": {"TBM실시": True, "위험성평가실시": True},
        },
    },
    {
        "input": "3공구 도로 절토 진행중이고 굴착기 2대 덤프 5대 돌렸습니다. 오늘 흙 한 800루베 "
                 "정도 퍼냈어요. 인원은 오퍼레이터 포함 12명. 날씨 맑음.",
        "gold": {
            "갑지": {"공종": "토공", "현장공구": "3공구", "날씨": "맑음"},
            "을지": {
                "장비": [{"장비명": "굴착기", "수량": 2}, {"장비명": "덤프", "수량": 5}],
                "물량": [{"작업내용": "절토", "물량": 800, "단위": "루베"}],
            },
        },
    },
]


# ---------------------------------------------------------------------------
# 5) 채점 — 정답에 명시된 필드만 본다(부분 정답 채점). 필드별 맞춤/전체 출력.
# ---------------------------------------------------------------------------
def _norm(v):
    return str(v).strip().lower() if v is not None else None


def _score_lineitems(got, exp):
    """리스트끼리: 정답 각 항목이 결과에 (부분일치로) 존재하는지."""
    correct = 0
    for e in exp:
        for g in (got or []):
            if all(_norm(g.get(k)) == _norm(v) for k, v in e.items()):
                correct += 1
                break
    return correct, len(exp)


def score(got: dict, gold: dict, prefix="") -> list:
    """정답에 적힌 경로만 재귀적으로 비교. (path, ok) 리스트 반환."""
    results = []
    for k, exp in gold.items():
        path = f"{prefix}{k}"
        g = (got or {}).get(k)
        if isinstance(exp, dict):
            results += score(g, exp, prefix=path + ".")
        elif isinstance(exp, list):
            c, total = _score_lineitems(g if isinstance(g, list) else [], exp)
            results.append((path, f"{c}/{total}"))
        else:
            results.append((path, _norm(g) == _norm(exp)))
    return results


# ---------------------------------------------------------------------------
# 6) 실행
# ---------------------------------------------------------------------------
def main():
    if not os.environ.get("ANTHROPIC_API_KEY"):
        raise SystemExit("환경변수 ANTHROPIC_API_KEY 를 먼저 설정하세요.")
    client = Anthropic()

    field_hits = field_total = 0
    for i, s in enumerate(SAMPLES, 1):
        print(f"\n{'='*70}\n[샘플 {i}] {s['input'][:40]}...")
        got = extract(s["input"], client)
        print(json.dumps(got, ensure_ascii=False, indent=2))

        print("  -- 필드별 채점 --")
        for path, ok in score(got, s["gold"]):
            if isinstance(ok, str):                       # 라인아이템 n/m
                c, t = map(int, ok.split("/"))
                field_hits += c; field_total += t
                mark = "OK" if c == t else "  "
                print(f"   [{mark}] {path:<28} {ok}")
            else:
                field_hits += int(ok); field_total += 1
                print(f"   [{'OK' if ok else 'XX'}] {path:<28} {got_at(got, path)!r}")

    print(f"\n{'='*70}\n전체 필드 정확도: {field_hits}/{field_total} "
          f"({100*field_hits/field_total:.1f}%)")


def got_at(d, path):
    cur = d
    for part in path.split("."):
        cur = (cur or {}).get(part) if isinstance(cur, dict) else None
    return cur


# ---------------------------------------------------------------------------
# STT_ATTACH_POINT — (나) 음성 단계는 여기서 시작된다. (가) 검증 끝나면 주석 해제.
# ---------------------------------------------------------------------------
# def stt(audio_path: str) -> str:
#     """오디오 -> 전사 텍스트. Whisper / 클로바 등 상용 엔진 한 함수로 교체."""
#     ...
#
# def run_from_voice(audio_path: str, client):
#     transcript = stt(audio_path)     # <- 새로 생기는 단계
#     return extract(transcript, client)   # <- 그 아래는 (가)와 완전히 동일


if __name__ == "__main__":
    main()
