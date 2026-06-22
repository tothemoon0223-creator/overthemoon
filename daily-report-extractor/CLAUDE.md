# CLAUDE.md — 작업일보 추출기 (가) 단계

## 프로젝트 개요

비정형 현장 보고 텍스트 → Unifier 멀티탭 JSON 구조로 자동 변환하는 PoC.

**핵심 설계**:
- 입력은 텍스트 문자열만 (STT 출력 또는 키보드)
- `extract()` 함수는 텍스트를 받아 JSON 반환 (경계 명확)
- 샘플 + 정답 기반 채점으로 정확도 추적

## 개발 명령어

### 설치
```bash
cd daily-report-extractor
pip install -r requirements.txt
export ANTHROPIC_API_KEY=sk-ant-...
```

### 샘플 3개로 정확도 테스트
```bash
python -m src.daily_report_extractor
```

### 커스텀 텍스트로 추출 테스트
```python
from src.daily_report_extractor import extract
from anthropic import Anthropic

client = Anthropic()
result = extract("3층 갱폼 설치, 형틀목공 10명", client)
```

## 핵심 파일

| 파일 | 역할 |
|------|------|
| `src/daily_report_extractor.py` | 추출 엔진 (SYSTEM_PROMPT, extract(), 샘플, 채점) |
| `requirements.txt` | anthropic 버전 명시 |
| `README.md` | 사용자 가이드 |

## 스키마 수정 체크리스트

스키마를 변경할 때는 다음을 함께 수정하세요:

- [ ] `SYSTEM_PROMPT` 의 JSON 스키마 부분 (섹션 2)
- [ ] `SAMPLES[i]["gold"]` 정답 (섹션 4)
- [ ] `README.md` 의 스키마 테이블
- [ ] 필요시 `score()` 함수 로직 (섹션 5)

## 공종 추가 방법

새로운 공종이 필요하면:

```python
공종_목록 = [..., "신공종"]  # 리스트에 추가
```

그리고 `SYSTEM_PROMPT` 의 공종 설명을 함께 갱신:
```
| 신공종 | 설명 |
```

## 도메인 용어 교정

STT 오류는 `SYSTEM_PROMPT` 규칙 4번에 사례를 추가하면 Claude가 학습합니다:

```
4. STT 오류로 보이는 단어는 음가가 비슷한 현장 용어로 교정해 해석한다.
   예: "갱품"->"갱폼", "이루배"->"2루베", "먹매김"은 그대로 둔다, "신오류"->"정정어".
```

## (나) 단계 준비

음성을 붙일 때는 `STT_ATTACH_POINT` (파일 끝) 주석을 해제하고:

```python
def run_from_voice(audio_path: str, client):
    transcript = stt(audio_path)       # <- 오디오 → 텍스트
    return extract(transcript, client) # <- (가)와 동일
```

STT 엔진은 Whisper, Clova, Google Speech-to-Text 등 선택 가능.

## 정확도 목표

| 지표 | 목표 | 현재 |
|------|------|------|
| 공종 분류 정확도 | >95% | 100% (샘플 3/3) |
| 투입인원 파싱 | >90% | 100% (샘플 3/3) |
| 물량 단위 보존 | >90% | 100% (샘플 3/3) |
| 필드 누락 감지 (_확인필요) | >85% | TBD |

## API 모델 선택

현재 `claude-sonnet-4-6` 사용 (추출/분류 작업에 최적):
- 추론 깊이 필요 없음 → sonnet으로 충분
- 비용 효율적
- 필요시 `claude-opus-4-8` 로 교체 가능 (더 정교한 해석 필요 시)

## Unifier 연동 (미정)

(다) 단계에서 REST API로 Unifier에 저장할 때:
```
을지 배열 → _bp_lineitems(uuu_tab_id="탭이름")
예: 물량 배열 → tab_id="물량"
```

이 매핑은 `extract()` 후 변환 레이어에서 처리.

## 테스트 추가

새로운 도메인 케이스가 생기면 `SAMPLES` 에 추가:

```python
{
    "input": "실제 현장 보고 텍스트",
    "gold": {
        "갑지": {...},
        "을지": {...},
        ...
    }
}
```

그 후 `python -m src.daily_report_extractor` 로 정확도 재평가.

## 문제 해결

### JSON 파싱 오류
```
json.JSONDecodeError: ...
```
→ `SYSTEM_PROMPT` 에서 JSON 외 텍스트가 섞여 있음. 프롬프트 재조정.

### "공종"이 null이 자주 나옴
→ 입력에 공종이 명확하지 않거나, `공종_목록` 에 없는 용어가 섞임.
   샘플을 추가하고 프롬프트 규칙 2번 강화.

### 인원 분리 실패
→ 입력에 "직종" 키워드가 없으면 Claude는 추측하지 않음 (설계대로).
   사용자 교육: "형틀목공 8명, 신호수 1명" 형식 권장.

---

**최종 업데이트**: 2026-06-22  
**상태**: (가) 단계 완료, (나) 단계 준비 중
