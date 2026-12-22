# AUTO-IR iOS / iPadOS SwiftUI App

iPhone(`TabView`)과 iPad(`NavigationSplitView`)에 자동 대응하며, 웹(`https://auto-ir-kt.web.app`)과 동일한 E2E 데이터·도식 스튜디오를 제공하는 네이티브 SwiftUI 앱입니다.

## 프로젝트 구조
- `Sources/AutoIRApp.swift`: iPhone / iPad 반응형 진입점 (`horizontalSizeClass`)
- `Sources/Models/AutoIRModels.swift`: DART E2E JSON 전체 `Codable` 모델 및 세무·회계·재무 용어 사전
- `Sources/Services/AutoIRStore.swift`: 오프라인 번들 로드 + Firebase Hosting(`https://auto-ir-kt.web.app/data/`) 실시간 새로고침
- `Sources/Views/NativeE2EView.swift`: Swift Charts 7분기 추이, L2 사업부문 드릴다운, L2.5 자회사, L4 수주·프로젝트 검색, DART 원문 링크
- `Sources/Views/DiagramWebView.swift`: 8종 SVG 도식 스튜디오 · BS/CF 워터폴 · 3사 비교 웹 동일 화면 임베드
- `Resources/data/`: KT(`030200`), SKT(`017670`), LGU+(`032640`) 2026Q3 번들 JSON

## Xcode로 열기 및 실행 방법 (macOS)
1. Mac App Store에서 Xcode 설치 후 활성화:
   ```bash
   sudo xcode-select -s /Applications/Xcode.app/Contents/Developer
   ```
2. XcodeGen으로 `.xcodeproj` 생성 후 열기:
   ```bash
   brew install xcodegen
   cd ios/AutoIR
   xcodegen generate
   open AutoIR.xcodeproj
   ```
3. Xcode 상단에서 iPhone 또는 iPad 시뮬레이터를 선택하고 `Cmd + R`로 실행합니다.
