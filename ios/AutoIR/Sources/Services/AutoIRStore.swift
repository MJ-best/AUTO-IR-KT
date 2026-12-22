import Foundation

struct TrackedCompany: Identifiable, Hashable {
    let stockCode: String
    let shortName: String
    let fileName: String
    var id: String { stockCode }

    static let all: [TrackedCompany] = [
        TrackedCompany(stockCode: "030200", shortName: "KT", fileName: "030200_2026Q3_e2e_enriched"),
        TrackedCompany(stockCode: "017670", shortName: "SKT", fileName: "017670_2026Q3_e2e_enriched"),
        TrackedCompany(stockCode: "032640", shortName: "LGU+", fileName: "032640_2026Q3_e2e_enriched"),
    ]
}

@MainActor
final class AutoIRStore: ObservableObject {
    @Published var selectedStock: String = "030200"
    @Published var documents: [String: AutoIRDocument] = [:]
    @Published var isLoading: Bool = false
    @Published var errorMessage: String?

    static let hostingBaseURL = "https://auto-ir-kt.web.app/data"

    var currentDocument: AutoIRDocument? {
        documents[selectedStock]
    }

    init() {
        loadBundledData()
    }

    func loadBundledData() {
        let decoder = JSONDecoder()
        for item in TrackedCompany.all {
            if let url = Bundle.main.url(forResource: item.fileName, withExtension: "json", subdirectory: "data")
                ?? Bundle.main.url(forResource: item.fileName, withExtension: "json") {
                if let data = try? Data(contentsOf: url),
                   let doc = try? decoder.decode(AutoIRDocument.self, from: data) {
                    documents[item.stockCode] = doc
                }
            }
        }
    }

    func refreshFromHosting() async {
        isLoading = true
        errorMessage = nil
        defer { isLoading = false }

        let decoder = JSONDecoder()
        for item in TrackedCompany.all {
            guard let url = URL(string: "\(Self.hostingBaseURL)/\(item.fileName).json") else { continue }
            do {
                let (data, _) = try await URLSession.shared.data(from: url)
                let doc = try decoder.decode(AutoIRDocument.self, from: data)
                documents[item.stockCode] = doc
            } catch {
                errorMessage = "오프라인 번들 데이터로 표시 중 (\(error.localizedDescription))"
            }
        }
    }
}
