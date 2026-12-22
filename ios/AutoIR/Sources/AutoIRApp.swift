import SwiftUI

@main
struct AutoIRApp: App {
    @StateObject private var store = AutoIRStore()

    var body: some Scene {
        WindowGroup {
            RootAdaptiveView(store: store)
        }
    }
}

/// Adaptive root: NavigationSplitView sidebar on iPadOS, TabView on iOS (iPhone).
struct RootAdaptiveView: View {
    @ObservedObject var store: AutoIRStore
    @Environment(\.horizontalSizeClass) private var sizeClass
    @State private var selectedSection: AppSection? = .nativeE2E

    enum AppSection: String, CaseIterable, Identifiable {
        case nativeE2E = "네이티브 E2E"
        case diagramStudio = "도식 스튜디오 (웹 동일)"

        var id: String { rawValue }
        var icon: String {
            switch self {
            case .nativeE2E: return "chart.xyaxis.line"
            case .diagramStudio: return "rectangle.3.group"
            }
        }
    }

    var body: some View {
        if sizeClass == .regular {
            // iPadOS Layout
            NavigationSplitView {
                List(AppSection.allCases, selection: $selectedSection) { sec in
                    Label(sec.rawValue, systemImage: sec.icon).tag(sec)
                }
                .navigationTitle("AUTO-IR")
            } detail: {
                switch selectedSection ?? .nativeE2E {
                case .nativeE2E:
                    NavigationStack { NativeE2EView(store: store) }
                case .diagramStudio:
                    DiagramWebView(urlString: "https://auto-ir-kt.web.app")
                        .ignoresSafeArea(edges: .bottom)
                }
            }
        } else {
            // iPhone Layout
            TabView {
                NavigationStack {
                    NativeE2EView(store: store)
                }
                .tabItem {
                    Label("E2E 분석", systemImage: "chart.xyaxis.line")
                }

                DiagramWebView(urlString: "https://auto-ir-kt.web.app")
                    .ignoresSafeArea(edges: .bottom)
                    .tabItem {
                        Label("도식 · 3사비교", systemImage: "rectangle.3.group")
                    }
            }
        }
    }
}
