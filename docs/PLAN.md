# AUTO-IR: E2E 기업 재무·사업·프로젝트 인텔리전스 기획서

## 1. 제품 비전
**100% 공개 데이터(DART 공시, 기업 IR 자료, 보도자료)**를 자동 수집·구조화하여, 투자자와 애널리스트가 **전사 재무제표(L1) → 사업부문/자회사(L2) → 조직/사업영역(L3) → 핵심 프로젝트 및 원문 근거(L4)**까지 아이폰 앱에서 직관적으로 드릴다운 탐색할 수 있는 리서치 플랫폼.

- **1호 레퍼런스 기업**: KT (`030200`)
- **확장성**: 모든 국내 상장사로 확장 가능한 멀티-기업(Multi-Company) 표준 스키마 및 어댑터 아키텍처

---

## 2. E2E 데이터 계층 구조 (4-Level Hierarchy)

| 계층 | 명칭 | 데이터 성격 | 주요 출처 |
| :--- | :--- | :--- | :--- |
| **L1** | 전사 재무제표 (IS / BS / CF / KPI) | 정량 (표준 계정) | DART OpenAPI (`fnlttSinglAcntAll`) |
| **L2** | 사업부문 & 주요 자회사 | 정량 (부문별 매출/이익) | IR 실적발표 PDF / 팩트북 Excel / 사업보고서 주석 |
| **L3** | 사업영역 & 조직 (부문·본부·팀) | 반정량/정성 | 사업보고서('사업의 내용') / IR / 조직개편 보도자료 |
| **L4** | 핵심 프로젝트 & 이니셔티브 | 정성 + 원문 근거 | 보도자료 / 단일판매·공급계약 공시 / IR Q&A |

### 신뢰성 원칙 (Citation-First)
AI가 추출한 모든 L3~L4 항목은 반드시 **검증 가능한 원문 근거**(`source_type`, `source_title`, `published_at`, `source_url` 또는 `rcept_no`, `quote`)와 **재무 영향 태그**(`revenue_driver`, `cost_efficiency`, `capex`, `risk`)를 함께 저장한다.

---

## 3. 시스템 아키텍처

- **iOS 클라이언트**: SwiftUI 네이티브 + Swift Charts
- **데이터베이스 & 백엔드**: Firebase (Firestore + Cloud Functions)
- **자동화 파이프라인**: Python (`pipeline/`)
  - `adapters/dart.py`: 공통 DART OpenAPI 클라이언트 (기업 고유번호, 재무제표, 공시 목록, 원문 XML/HTML)
  - `adapters/kt_ir.py`: KT IR 전용 어댑터 (향후 타 기업 어댑터 플러그인 확장)
  - `extractors/`: LLM 기반 L2~L4 구조화 및 근거 매핑 엔진

### Firestore 멀티-기업 스키마 (초안)
```text
companies/{corp_code}
  ├── profile (종목코드, 기업명, 업종, 최신 기준 분기)
  ├── periods/{period_id}                 # 예: 2025Q4, 2026Q1
  │     ├── financials/summary            # L1 손익/재무상태/현금흐름 표준화 데이터
  │     ├── segments/{segment_id}         # L2 사업부문·자회사 실적 + L1 대사 정보
  │     └── highlights/ai_brief           # AI 3줄 요약 및 주요 변동 시그널
  ├── org_units/{unit_id}                 # L3 사업영역/조직 (매핑된 segment_id 포함)
  └── projects/{project_id}               # L4 프로젝트/이니셔티브 + impact_tags + citations[]
```

---

## 4. 단계별 로드맵

- **Phase 0 (현재)**: KT 최신 DART·IR 실데이터 수집 및 L1~L4 E2E 추출 PoC 검증
- **Phase 1**: Firestore 스키마 확정, Cloud Functions / 스케줄러 연동, Python 자동화 파이프라인 구축
- **Phase 2**: SwiftUI iOS 앱 MVP (기업 홈 → 재무 워터폴 드릴다운 → 조직/프로젝트 카드 & 원문 근거 뷰)
- **Phase 3**: 타 상장사(SKT, LGU+ 등) 어댑터 추가 및 동종업계 비교 기능 확장
