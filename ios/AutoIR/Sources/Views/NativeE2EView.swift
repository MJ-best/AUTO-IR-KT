import SwiftUI
import Charts

struct NativeE2EView: View {
    @ObservedObject var store: AutoIRStore
    @State private var selectedSegment: String? = nil
    @State private var searchText: String = ""
    @State private var showGlossary: Bool = false

    private let slatePrimary = Color(red: 0.12, green: 0.16, blue: 0.23)
    private let tealAccent = Color(red: 0.06, green: 0.46, blue: 0.43)
    private let roseAccent = Color(red: 0.75, green: 0.07, blue: 0.24)

    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 16) {
                // Company Segmented Switcher
                Picker("기업 선택", selection: $store.selectedStock) {
                    ForEach(TrackedCompany.all) { item in
                        Text("\(item.shortName) (\(item.stockCode))").tag(item.stockCode)
                    }
                }
                .pickerStyle(.segmented)
                .onChange(of: store.selectedStock) { _ in
                    selectedSegment = nil
                }

                if let doc = store.currentDocument {
                    aiBriefCard(doc)
                    kpiGrid(doc)
                    if let ts = doc.l1Timeseries, !ts.isEmpty {
                        timeseriesCard(ts)
                    }
                    segmentDrilldownCard(doc)
                    subsidiariesCard(doc)
                    projectsCard(doc)
                } else {
                    ProgressView("DART 재무 데이터를 불러오는 중...")
                        .frame(maxWidth: .infinity, minHeight: 200)
                }
            }
            .padding()
        }
        .background(Color(uiColor: .systemGroupedBackground))
        .navigationTitle(store.currentDocument?.company.name ?? "AUTO-IR")
        .toolbar {
            ToolbarItem(placement: .navigationBarTrailing) {
                Button {
                    showGlossary = true
                } label: {
                    Label("용어 사전", systemImage: "book")
                }
            }
        }
        .refreshable {
            await store.refreshFromHosting()
        }
        .sheet(isPresented: $showGlossary) {
            GlossarySheetView()
        }
    }

    // MARK: - AI Brief
    @ViewBuilder
    private func aiBriefCard(_ doc: AutoIRDocument) -> some View {
        VStack(alignment: .leading, spacing: 8) {
            HStack {
                Text("AI 투자자 핵심 브리핑")
                    .font(.headline)
                    .foregroundStyle(slatePrimary)
                Spacer()
                Text(doc.period)
                    .font(.caption.bold())
                    .padding(.horizontal, 8)
                    .padding(.vertical, 3)
                    .background(Color(uiColor: .secondarySystemFill))
                    .clipShape(Capsule())
            }
            ForEach(doc.aiInsights?.executiveBrief ?? [], id: \.self) { line in
                HStack(alignment: .top, spacing: 6) {
                    Text("•").foregroundStyle(.secondary)
                    Text(line).font(.subheadline).foregroundStyle(.primary)
                }
            }
        }
        .padding()
        .background(Color(uiColor: .secondarySystemGroupedBackground))
        .clipShape(RoundedRectangle(cornerRadius: 16))
    }

    // MARK: - L1 KPI Grid
    @ViewBuilder
    private func kpiGrid(_ doc: AutoIRDocument) -> some View {
        let inc = doc.l1Financials.incomeStatement
        let bs = doc.l1Financials.balanceSheet
        let dp = doc.l1Financials.dupontRoe
        let ccc = doc.l1Financials.cccMetrics

        LazyVGrid(columns: [GridItem(.flexible()), GridItem(.flexible())], spacing: 10) {
            kpiTile("3Q 연결 매출", KRWFormat.eok(inc.revenue3m), "누적 \(KRWFormat.eok(inc.revenueYtd))")
            kpiTile("3Q 영업이익", KRWFormat.eok(inc.operatingIncome3m), "OPM \(String(format: "%.2f%%", inc.operatingMargin3mPct ?? 0))")
            kpiTile("연율화 ROE", String(format: "%.2f%%", dp?.roeAnnualizedPct ?? 0), "순이익률 \(String(format: "%.1f%%", dp?.netMarginPct ?? 0))")
            kpiTile("총자산 / CCC", KRWFormat.jo(bs.totalAssets), "CCC \(String(format: "%.1f일", ccc?.cccDays ?? 0))")
        }
    }

    private func kpiTile(_ title: String, _ value: String, _ sub: String) -> some View {
        VStack(alignment: .leading, spacing: 4) {
            Text(title).font(.caption).foregroundStyle(.secondary)
            Text(value).font(.title3.bold()).foregroundStyle(slatePrimary)
            Text(sub).font(.caption2).foregroundStyle(.secondary)
        }
        .frame(maxWidth: .infinity, alignment: .leading)
        .padding(12)
        .background(Color(uiColor: .secondarySystemGroupedBackground))
        .clipShape(RoundedRectangle(cornerRadius: 12))
    }

    // MARK: - 7-Quarter Swift Charts Timeseries
    @ViewBuilder
    private func timeseriesCard(_ ts: [QuarterPoint]) -> some View {
        VStack(alignment: .leading, spacing: 10) {
            Text("최근 7개 분기 영업이익률(OPM %) 추이")
                .font(.headline)
                .foregroundStyle(slatePrimary)
            Chart(ts) { pt in
                LineMark(
                    x: .value("분기", pt.shortLabel),
                    y: .value("OPM %", pt.operatingMarginPct ?? 0)
                )
                .foregroundStyle(tealAccent)
                .lineStyle(StrokeStyle(lineWidth: 2.5))

                PointMark(
                    x: .value("분기", pt.shortLabel),
                    y: .value("OPM %", pt.operatingMarginPct ?? 0)
                )
                .foregroundStyle(slatePrimary)
            }
            .frame(height: 180)
        }
        .padding()
        .background(Color(uiColor: .secondarySystemGroupedBackground))
        .clipShape(RoundedRectangle(cornerRadius: 16))
    }

    // MARK: - L2 Segment Drilldown
    @ViewBuilder
    private func segmentDrilldownCard(_ doc: AutoIRDocument) -> some View {
        VStack(alignment: .leading, spacing: 10) {
            HStack {
                Text("L2 사업부문 드릴다운")
                    .font(.headline)
                    .foregroundStyle(slatePrimary)
                Spacer()
                if selectedSegment != nil {
                    Button("필터 해제") { selectedSegment = nil }
                        .font(.caption.bold())
                }
            }
            ForEach(doc.l2Segments.segments) { seg in
                let isSelected = selectedSegment == seg.name
                Button {
                    selectedSegment = isSelected ? nil : seg.name
                } label: {
                    HStack {
                        VStack(alignment: .leading, spacing: 2) {
                            Text(seg.name).font(.subheadline.bold()).foregroundStyle(.primary)
                            if let desc = seg.description, !desc.isEmpty {
                                Text(desc).font(.caption2).foregroundStyle(.secondary).lineLimit(1)
                            }
                        }
                        Spacer()
                        VStack(alignment: .trailing, spacing: 2) {
                            Text("매출 \(KRWFormat.eok(seg.revenue3m))").font(.caption.bold()).foregroundStyle(.primary)
                            HStack(spacing: 4) {
                                Text("OP \(KRWFormat.eok(seg.operatingIncome3m))").font(.caption2).foregroundStyle(.secondary)
                                if let yoy = seg.operatingIncome3mYoyPct {
                                    Text(String(format: "%+.1f%%", yoy))
                                        .font(.caption2.bold())
                                        .foregroundStyle(yoy >= 0 ? tealAccent : roseAccent)
                                }
                            }
                        }
                    }
                    .padding(12)
                    .background(isSelected ? tealAccent.opacity(0.12) : Color(uiColor: .tertiarySystemGroupedBackground))
                    .clipShape(RoundedRectangle(cornerRadius: 10))
                }
                .buttonStyle(.plain)
            }
        }
        .padding()
        .background(Color(uiColor: .secondarySystemGroupedBackground))
        .clipShape(RoundedRectangle(cornerRadius: 16))
    }

    // MARK: - L2.5 Subsidiaries
    @ViewBuilder
    private func subsidiariesCard(_ doc: AutoIRDocument) -> some View {
        let allSubs = doc.l25Subsidiaries ?? []
        let filtered = selectedSegment == nil ? allSubs : allSubs.filter { $0.parentSegment == selectedSegment }
        if !filtered.isEmpty {
            VStack(alignment: .leading, spacing: 8) {
                Text("L2.5 자회사 세부 매출 (\(filtered.count)개사)")
                    .font(.headline)
                    .foregroundStyle(slatePrimary)
                ForEach(filtered) { sub in
                    HStack {
                        VStack(alignment: .leading, spacing: 2) {
                            Text(sub.entity).font(.subheadline.bold())
                            Text(sub.parentSegment).font(.caption2).foregroundStyle(.secondary)
                        }
                        Spacer()
                        VStack(alignment: .trailing, spacing: 2) {
                            Text(KRWFormat.eok(sub.revenue2026Ytd)).font(.subheadline.bold())
                            if let pace = sub.ytdVsPrevFyPct {
                                Text("전년 연간 대비 \(String(format: "%.1f%%", pace))")
                                    .font(.caption2)
                                    .foregroundStyle(pace >= 100 ? tealAccent : .secondary)
                            }
                        }
                    }
                    .padding(.vertical, 4)
                    Divider()
                }
            }
            .padding()
            .background(Color(uiColor: .secondarySystemGroupedBackground))
            .clipShape(RoundedRectangle(cornerRadius: 16))
        }
    }

    // MARK: - L4 Orders & R&D Projects
    @ViewBuilder
    private func projectsCard(_ doc: AutoIRDocument) -> some View {
        let orders = (doc.l4OrderProjects ?? []).filter {
            selectedSegment == nil || $0.parentSegment.contains((selectedSegment ?? "").replacingOccurrences(of: "부문", with: ""))
        }
        let rds = (doc.l4RdProjects ?? []).filter { proj in
            let segOk = selectedSegment == nil || (proj.mappedSegment ?? "").contains((selectedSegment ?? "").replacingOccurrences(of: "부문", with: ""))
            let qOk = searchText.isEmpty || proj.title.localizedCaseInsensitiveContains(searchText)
            return segOk && qOk
        }

        if !orders.isEmpty || !rds.isEmpty {
            VStack(alignment: .leading, spacing: 10) {
                Text("L4 수주 & R&D 프로젝트 (수주 \(orders.count) · R&D \(rds.count))")
                    .font(.headline)
                    .foregroundStyle(slatePrimary)

                TextField("프로젝트 검색 (예: AI, 클라우드, Open RAN)...", text: $searchText)
                    .textFieldStyle(.roundedBorder)

                ForEach(orders) { ord in
                    VStack(alignment: .leading, spacing: 4) {
                        HStack {
                            Text("수주 · \(ord.entity)").font(.caption2.bold()).foregroundStyle(tealAccent)
                            Spacer()
                            if let pct = ord.progressPct {
                                Text("진행률 \(String(format: "%.1f%%", pct))").font(.caption2.bold())
                            }
                        }
                        Text(ord.title).font(.subheadline.bold())
                        Text("총액 \(KRWFormat.eok(ord.totalContractKrwM)) · 잔고 \(KRWFormat.eok(ord.backlogKrwM))")
                            .font(.caption).foregroundStyle(.secondary)
                    }
                    .padding(10)
                    .frame(maxWidth: .infinity, alignment: .leading)
                    .background(Color(uiColor: .tertiarySystemGroupedBackground))
                    .clipShape(RoundedRectangle(cornerRadius: 10))
                }

                ForEach(rds.prefix(15)) { proj in
                    VStack(alignment: .leading, spacing: 4) {
                        Text(proj.title).font(.subheadline.bold())
                        if let imp = proj.expectedImpact {
                            Text(imp).font(.caption).foregroundStyle(.secondary).lineLimit(2)
                        }
                        if let urlStr = proj.citation?.url, let url = URL(string: urlStr) {
                            Link("DART 공시 원문 보기 ↗", destination: url)
                                .font(.caption2.bold())
                                .foregroundStyle(slatePrimary)
                        }
                    }
                    .padding(10)
                    .frame(maxWidth: .infinity, alignment: .leading)
                    .background(Color(uiColor: .tertiarySystemGroupedBackground))
                    .clipShape(RoundedRectangle(cornerRadius: 10))
                }
            }
            .padding()
            .background(Color(uiColor: .secondarySystemGroupedBackground))
            .clipShape(RoundedRectangle(cornerRadius: 16))
        }
    }
}

struct GlossarySheetView: View {
    @Environment(\.dismiss) private var dismiss
    @State private var query = ""

    var filtered: [GlossaryTerm] {
        guard !query.isEmpty else { return GlossaryTerm.all }
        return GlossaryTerm.all.filter {
            $0.title.localizedCaseInsensitiveContains(query) || $0.plain.localizedCaseInsensitiveContains(query)
        }
    }

    var body: some View {
        NavigationStack {
            List(filtered) { item in
                VStack(alignment: .leading, spacing: 4) {
                    HStack {
                        Text(item.title).font(.subheadline.bold())
                        Spacer()
                        Text(item.category).font(.caption2).foregroundStyle(.secondary)
                    }
                    Text(item.plain).font(.caption)
                    Text("💡 \(item.tip)").font(.caption2).foregroundStyle(.secondary)
                }
                .padding(.vertical, 2)
            }
            .searchable(text: $query, prompt: "회계·재무·세무 용어 검색")
            .navigationTitle("용어 쉬운 해설")
            .toolbar {
                ToolbarItem(placement: .confirmationAction) {
                    Button("닫기") { dismiss() }
                }
            }
        }
    }
}
