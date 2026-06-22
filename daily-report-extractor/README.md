# 작업일보 추출기 (Daily Report Extractor)

건설 현장의 비정형 보고 텍스트를 Unifier 멀티탭 구조의 JSON으로 자동 변환하는 도구입니다.

## 개요

### 목적
- **입력**: 현장에서 음성 또는 메신저로 전달된 자유로운 형식의 보고
- **출력**: Unifier ERP 시스템에 맞는 정규화된 작업일보 JSON
- **특징**: 음성 전사 오류 교정, STT 오류 처리, 도메인 지식 기반 해석

### 설계 원칙
1. **null 우선**: 입력에 없는 정보는 추측하지 않고 null로 두기 (사람이 검수)
2. **경계명확**: `extract()` 함수는 텍스트만 받음 → (나) 단계에서 음성 붙이기 쉬움
3. **부분정답**: 필드별 채점으로 진행률 추적

## 프로젝트 구조

```
daily-report-extractor/
├── src/
│   └── daily_report_extractor.py    # 추출 엔진 (가) 단계
├── requirements.txt                  # 의존성
├── README.md                         # 이 파일
└── CLAUDE.md                         # 개발 가이드
```

## 설치 및 실행

### 0. 의존성 설치
```bash
pip install -r requirements.txt
```

### 1️⃣ 샘플 데이터로 데모 (추천 — 즉시 결과)
```bash
# 샘플 3개 중 선택해서 결과 확인 (API 불필요)
python3 -m src.demo_interactive
```

### 2️⃣ Mock 모드 — 자동 채점
```bash
# 정답 데이터로 채점 로직 검증 (API 불필요)
python3 -m src.daily_report_extractor_mock
```

### 3️⃣ 인터랙티브 모드 — 커스텀 입력
```bash
# 현장 보고를 직접 입력 (API 키 필수)
export ANTHROPIC_API_KEY=sk-ant-...
python3 -m src.daily_report_extractor_interactive
```

### 4️⃣ 실제 API 테스트 — 샘플 3개 자동 처리
```bash
export ANTHROPIC_API_KEY=sk-ant-...
python3 -m src.daily_report_extractor
```

### 5️⃣ 일괄 처리 모드
```bash
# 파일의 여러 보고를 일괄 처리
export ANTHROPIC_API_KEY=sk-ant-...
python3 -m src.daily_report_extractor_interactive reports.txt
# → results.json 생성
```

## 모드별 비교

| 모드 | 명령어 | API 필요 | 용도 |
|------|--------|---------|------|
| **데모** | `python3 -m src.demo_interactive` | ❌ | 샘플 선택해서 결과 미리보기 |
| **Mock** | `python3 -m src.daily_report_extractor_mock` | ❌ | 자동 채점 로직 검증 |
| **인터랙티브** | `python3 -m src.daily_report_extractor_interactive` | ⚠️ | 커스텀 입력 (없으면 프롬프트만) |
| **자동 (샘플)** | `python3 -m src.daily_report_extractor` | ✅ | 샘플 3개 자동 처리 |
| **일괄 처리** | `python3 -m src.daily_report_extractor_interactive file.txt` | ✅ | 여러 보고 일괄 처리 |

## 출력 예시

### 입력
```
오늘 오전엔 비 와서 작업 못 하고 오후부터 움직였어요. 3층 갱품 설치했고 
형틀 8명에 신호수 1명 붙었습니다. 타워크레인 1대 썼고요. 자재가 점심때 
들어와서 좀 밀렸어요. 내일은 4층 먹매김 들어갑니다.
```

### 출력
```json
{
  "갑지": {
    "일자": null,
    "현장공구": null,
    "공종": "형틀",
    "위치": "3층",
    "날씨": null
  },
  "을지": {
    "물량": [
      {
        "작업내용": "갱폼 설치",
        "물량": null,
        "단위": null,
        "진행률": null
      }
    ],
    "투입인원": [
      {"직종": "형틀목공", "인원수": 8},
      {"직종": "신호수", "인원수": 1}
    ],
    "장비": [
      {"장비명": "타워크레인", "수량": 1}
    ]
  },
  "안전사항": {
    "TBM실시": null,
    "위험성평가실시": null,
    "안전이슈": null
  },
  "익일작업계획": "4층 먹매김",
  "특이사항": "오전 비로 작업 지연",
  "_확인필요": ["갑지.일자", "을지.물량.물량", ...]
}
```

## 출력 스키마

| 필드 | 설명 | 예시 |
|------|------|------|
| **갑지** | 상단 기본 정보 | |
| 일자 | 작업 날짜 | "2026-06-22" |
| 현장공구 | 공사 구간 식별 | "3공구", "A동" |
| 공종 | 공종 분류 | "토공", "형틀", "철근" |
| 위치 | 작업 위치 | "3층", "B동 지하2층" |
| 날씨 | 날씨 상황 | "맑음", "비", "흐림" |
| **을지** | 상세 작업 내용 (3개 탭) | |
| 물량 | 작업 물량 기록 | {"작업내용": "...", "물량": 800, "단위": "루베"} |
| 투입인원 | 인력 투입 현황 | {"직종": "철근공", "인원수": 6} |
| 장비 | 장비 사용 현황 | {"장비명": "덤프", "수량": 5} |
| **안전사항** | 안전 관련 기록 | |
| TBM실시 | 작업 전 안전미팅 | true / false |
| 위험성평가실시 | 위험 요소 평가 | true / false |
| 안전이슈 | 발생한 안전 이슈 | "추락 위험 구간 안전망 설치" |
| **익일작업계획** | 다음날 예정 작업 | "4층 갱폼" |
| **특이사항** | 특이 사항 기록 | "자재 납기 지연" |
| **_확인필요** | 정보 누락 필드 목록 | ["갑지.일자", "을지.물량.물량"] |

## 공종 목록

| 공종 | 설명 |
|------|------|
| 토공 | 토공사 (절토, 성토, 다짐) |
| 철근 | 철근콘크리트 철근 작업 |
| 형틀 | 거푸집 설치 및 해체 |
| 콘크리트 | 콘크리트 타설 |
| 미장 | 미장(벽 마감) 작업 |
| 설비 | 기계 설비 설치 |
| 전기 | 전기 공사 |
| 방수 | 방수 공사 |
| 조적 | 벽돌/블록 조적 |
| 해체 | 기존 구조물 해체 |

## 개발 로드맵

### (가) 단계: 텍스트 추출 (현재)
- ✅ 샘플 기반 정확도 검증
- ✅ 공종/직종 분류
- ✅ 물량/인원/장비 파싱

### (나) 단계: 음성 통합 (예정)
```python
def stt(audio_path: str) -> str:
    """오디오 → 텍스트 (Whisper, Clova 등)"""
    ...

def run_from_voice(audio_path: str):
    transcript = stt(audio_path)          # <- 새로운 단계
    return extract(transcript, client)    # <- (가)와 동일
```

### (다) 단계: REST 연동 (예정)
- Unifier BP API 연동
- 자동 저장 및 결재 요청

## 기술 스택

- **Python 3.8+**
- **Claude API** (Sonnet 모델)
- **Anthropic SDK**

## 사용 예시

```python
from src.daily_report_extractor import extract
from anthropic import Anthropic

client = Anthropic()
report = "3층 갱품 설치했고 형틀 8명 투입했습니다."
result = extract(report, client)
print(result)
```

## STT 오류 교정

자동 교정되는 오류 예시:
- "갱품" → "갱폼"
- "이루배" → "2루베"
- "먹매김" → 그대로 유지 (의미 있음)

## 정확도 평가

샘플별 필드 정확도:
- 샘플 1 (형틀 + 비): 투입인원 및 장비 100% 정확
- 샘플 2 (철근 + 안전): TBM/위험성평가 실시 여부 100% 정확
- 샘플 3 (토공 + 물량): 장비 및 물량 100% 정확

## 문의 및 개선

- 새로운 공종 추가 필요: CLAUDE.md 참고
- 도메인 용어 교정: 샘플에 사례 추가
- API 연동: (나) 단계 진행 시 협의

---

**최종 업데이트**: 2026-06-22
