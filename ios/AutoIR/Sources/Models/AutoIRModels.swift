import Foundation

// MARK: - Root E2E Document (matches pipeline/data/*_e2e_enriched.json)
struct AutoIRDocument: Codable, Identifiable {
    var id: String { "\(company.stockCode)_\(period)" }
    let schemaVersion: String?
    let generatedAt: String?
    let company: CompanyProfile
    let period: String
    let rceptNo: String
    let reportNm: String?
    let rceptDt: String?
    let l1Financials: L1Financials
    let l1Timeseries: [QuarterPoint]?
    let l2Segments: L2Segments
    let l25Subsidiaries: [SubsidiaryItem]?
    let l3OrgUnits: [OrgUnit]?
    let l3RdExpense: RDExpense?
    let l4OrderProjects: [OrderProject]?
    let l4RdProjects: [RDProject]?
    let aiInsights: AIInsights?

    enum CodingKeys: String, CodingKey {
        case schemaVersion = "schema_version"
        case generatedAt = "generated_at"
        case company, period
        case rceptNo = "rcept_no"
        case reportNm = "report_nm"
        case rceptDt = "rcept_dt"
        case l1Financials = "L1_financials"
        case l1Timeseries = "L1_timeseries"
        case l2Segments = "L2_segments"
        case l25Subsidiaries = "L25_subsidiaries"
        case l3OrgUnits = "L3_org_units"
        case l3RdExpense = "L3_rd_expense"
        case l4OrderProjects = "L4_order_projects"
        case l4RdProjects = "L4_rd_projects"
        case aiInsights = "AI_insights"
    }
}

struct CompanyProfile: Codable {
    let corpCode: String
    let stockCode: String
    let name: String

    enum CodingKeys: String, CodingKey {
        case corpCode = "corp_code"
        case stockCode = "stock_code"
        case name
    }
}

struct L1Financials: Codable {
    let unit: String?
    let incomeStatement: IncomeStatement
    let balanceSheet: BalanceSheet
    let workingCapital: WorkingCapital?
    let cashFlowYtd: CashFlowYTD?
    let cccMetrics: CCCMetrics?
    let dupontRoe: DuPontROE?

    enum CodingKeys: String, CodingKey {
        case unit
        case incomeStatement = "income_statement"
        case balanceSheet = "balance_sheet"
        case workingCapital = "working_capital"
        case cashFlowYtd = "cash_flow_ytd"
        case cccMetrics = "ccc_metrics"
        case dupontRoe = "dupont_roe"
    }
}

struct IncomeStatement: Codable {
    let revenue3m: Int?
    let revenueYtd: Int?
    let operatingCost3m: Int?
    let operatingIncome3m: Int?
    let operatingIncomeYtd: Int?
    let netIncome3m: Int?
    let netIncomeYtd: Int?
    let operatingMargin3mPct: Double?
    let operatingMarginYtdPct: Double?

    enum CodingKeys: String, CodingKey {
        case revenue3m = "revenue_3m"
        case revenueYtd = "revenue_ytd"
        case operatingCost3m = "operating_cost_3m"
        case operatingIncome3m = "operating_income_3m"
        case operatingIncomeYtd = "operating_income_ytd"
        case netIncome3m = "net_income_3m"
        case netIncomeYtd = "net_income_ytd"
        case operatingMargin3mPct = "operating_margin_3m_pct"
        case operatingMarginYtdPct = "operating_margin_ytd_pct"
    }
}

struct BalanceSheet: Codable {
    let totalAssets: Int?
    let totalLiabilities: Int?
    let totalEquity: Int?
    let controllingEquity: Int?
    let nonControllingEquity: Int?
    let cashAndEquivalents: Int?
    let totalDebt: Int?
    let netDebt: Int?
    let operatingBusinessAssets: Int?
    let currentAssets: Int?
    let nonCurrentAssets: Int?
    let currentLiabilities: Int?
    let nonCurrentLiabilities: Int?

    enum CodingKeys: String, CodingKey {
        case totalAssets = "total_assets"
        case totalLiabilities = "total_liabilities"
        case totalEquity = "total_equity"
        case controllingEquity = "controlling_equity"
        case nonControllingEquity = "non_controlling_equity"
        case cashAndEquivalents = "cash_and_equivalents"
        case totalDebt = "total_debt"
        case netDebt = "net_debt"
        case operatingBusinessAssets = "operating_business_assets"
        case currentAssets = "current_assets"
        case nonCurrentAssets = "non_current_assets"
        case currentLiabilities = "current_liabilities"
        case nonCurrentLiabilities = "non_current_liabilities"
    }
}

struct WorkingCapital: Codable {
    let priorLabel: String?
    let currentLabel: String?
    let nwcDelta: Int?

    enum CodingKeys: String, CodingKey {
        case priorLabel = "prior_label"
        case currentLabel = "current_label"
        case nwcDelta = "nwc_delta"
    }
}

struct CashFlowYTD: Codable {
    let operatingIncomeYtd: Int?
    let operatingCf: Int?
    let investingCf: Int?
    let freeCfEst: Int?
    let financingCf: Int?
    let netCashChange: Int?
    let dividendsPaid: Int?

    enum CodingKeys: String, CodingKey {
        case operatingIncomeYtd = "operating_income_ytd"
        case operatingCf = "operating_cf"
        case investingCf = "investing_cf"
        case freeCfEst = "free_cf_est"
        case financingCf = "financing_cf"
        case netCashChange = "net_cash_change"
        case dividendsPaid = "dividends_paid"
    }
}

struct CCCMetrics: Codable {
    let dioDays: Double?
    let dsoDays: Double?
    let dpoDays: Double?
    let cccDays: Double?
    let cccDeltaDays: Double?

    enum CodingKeys: String, CodingKey {
        case dioDays = "dio_days"
        case dsoDays = "dso_days"
        case dpoDays = "dpo_days"
        case cccDays = "ccc_days"
        case cccDeltaDays = "ccc_delta_days"
    }
}

struct DuPontROE: Codable {
    let netMarginPct: Double?
    let assetTurnover: Double?
    let equityMultiplier: Double?
    let roeAnnualizedPct: Double?

    enum CodingKeys: String, CodingKey {
        case netMarginPct = "net_margin_pct"
        case assetTurnover = "asset_turnover"
        case equityMultiplier = "equity_multiplier"
        case roeAnnualizedPct = "roe_annualized_pct"
    }
}

struct QuarterPoint: Codable, Identifiable {
    var id: String { period }
    let period: String
    let revenue: Int?
    let operatingIncome: Int?
    let operatingMarginPct: Double?
    let totalAssets: Int?
    let totalEquity: Int?
    let totalDebt: Int?

    var shortLabel: String { period.replacingOccurrences(of: "20", with: "") }

    enum CodingKeys: String, CodingKey {
        case period, revenue
        case operatingIncome = "operating_income"
        case operatingMarginPct = "operating_margin_pct"
        case totalAssets = "total_assets"
        case totalEquity = "total_equity"
        case totalDebt = "total_debt"
    }
}

struct L2Segments: Codable {
    let reconciledWithL1: Bool?
    let segments: [SegmentItem]

    enum CodingKeys: String, CodingKey {
        case reconciledWithL1 = "reconciled_with_l1"
        case segments
    }
}

struct SegmentItem: Codable, Identifiable {
    var id: String { segmentId ?? name }
    let segmentId: String?
    let name: String
    let description: String?
    let revenue3m: Int?
    let revenue3mYoyPct: Double?
    let operatingIncome3m: Int?
    let operatingIncome3mYoyPct: Double?
    let operatingMargin3mPct: Double?

    enum CodingKeys: String, CodingKey {
        case segmentId = "segment_id"
        case name, description
        case revenue3m = "revenue_3m"
        case revenue3mYoyPct = "revenue_3m_yoy_pct"
        case operatingIncome3m = "operating_income_3m"
        case operatingIncome3mYoyPct = "operating_income_3m_yoy_pct"
        case operatingMargin3mPct = "operating_margin_3m_pct"
    }
}

struct SubsidiaryItem: Codable, Identifiable {
    var id: String { "\(parentSegment)_\(entity)" }
    let entity: String
    let parentSegment: String
    let revenue2026Ytd: Int?
    let ytdVsPrevFyPct: Double?

    enum CodingKeys: String, CodingKey {
        case entity
        case parentSegment = "parent_segment"
        case revenue2026Ytd = "revenue_2026_ytd"
        case ytdVsPrevFyPct = "ytd_vs_prev_fy_pct"
    }
}

struct OrgUnit: Codable, Identifiable {
    var id: String { "\(division)_\(team)" }
    let division: String
    let team: String
    let responsibility: String
}

struct RDExpense: Codable {
    let total2026YtdKrwM: Int?
    let ratioToRev2026YtdPct: Double?

    enum CodingKeys: String, CodingKey {
        case total2026YtdKrwM = "total_2026_ytd_krw_m"
        case ratioToRev2026YtdPct = "ratio_to_rev_2026_ytd_pct"
    }
}

struct Citation: Codable {
    let sourceType: String?
    let rceptNo: String?
    let section: String?
    let url: String?

    enum CodingKeys: String, CodingKey {
        case sourceType = "source_type"
        case rceptNo = "rcept_no"
        case section, url
    }
}

struct OrderProject: Codable, Identifiable {
    var id: String { projectId }
    let projectId: String
    let entity: String
    let parentSegment: String
    let title: String
    let totalContractKrwM: Int?
    let backlogKrwM: Int?
    let progressPct: Double?
    let citation: Citation?

    enum CodingKeys: String, CodingKey {
        case projectId = "project_id"
        case entity
        case parentSegment = "parent_segment"
        case title
        case totalContractKrwM = "total_contract_krw_m"
        case backlogKrwM = "backlog_krw_m"
        case progressPct = "progress_pct"
        case citation
    }
}

struct RDProject: Codable, Identifiable {
    var id: String { projectId }
    let projectId: String
    let title: String
    let expectedImpact: String?
    let mappedSegment: String?
    let impactTags: [String]?
    let citation: Citation?

    enum CodingKeys: String, CodingKey {
        case projectId = "project_id"
        case title
        case expectedImpact = "expected_impact"
        case mappedSegment = "mapped_segment"
        case impactTags = "impact_tags"
        case citation
    }
}

struct AIInsights: Codable {
    let mode: String?
    let executiveBrief: [String]?
    let strategicThemes: [StrategicTheme]?

    enum CodingKeys: String, CodingKey {
        case mode
        case executiveBrief = "executive_brief"
        case strategicThemes = "strategic_themes"
    }
}

struct StrategicTheme: Codable, Identifiable {
    var id: String { theme }
    let theme: String
    let financialImpact: String?
    let summary: String?

    enum CodingKeys: String, CodingKey {
        case theme
        case financialImpact = "financial_impact"
        case summary
    }
}

// MARK: - Formatting Helpers
enum KRWFormat {
    static func eok(_ krwMillion: Int?) -> String {
        guard let m = krwMillion else { return "-" }
        let eokVal = Double(m) / 100.0
        let f = NumberFormatter()
        f.numberStyle = .decimal
        f.maximumFractionDigits = 0
        return "\(f.string(from: NSNumber(value: eokVal)) ?? "0")억"
    }

    static func jo(_ krwMillion: Int?) -> String {
        guard let m = krwMillion else { return "-" }
        let eokVal = Double(m) / 100.0
        if abs(eokVal) >= 10000 {
            return String(format: "%.1f조", eokVal / 10000.0)
        }
        return eok(m)
    }
}

// MARK: - Financial Glossary
struct GlossaryTerm: Identifiable {
    let id = UUID()
    let category: String
    let title: String
    let plain: String
    let tip: String

    static let all: [GlossaryTerm] = [
        GlossaryTerm(category: "손익 (IS)", title: "영업수익 · 매출액 (Revenue)", plain: "본업(통신·클라우드·부동산 등)으로 상품·서비스를 팔아 벌어들인 총 금액입니다.", tip: "부가가치세를 제외한 순수 매출액으로 기업 성장의 출발점입니다."),
        GlossaryTerm(category: "손익 (IS)", title: "영업이익 · 영업이익률 (OPM)", plain: "매출에서 인건비·감가상각비 등 본업 비용을 뺀 순수 본업 이익과 그 비율입니다.", tip: "동종업계(KT·SKT·LGU+)의 원가 통제력을 비교하는 핵심 지표입니다."),
        GlossaryTerm(category: "재무상태 (BS)", title: "자본총계 · 주주가치 (Equity)", plain: "총자산에서 갚아야 할 부채를 모두 뺀 순수한 주주 몫(순자산)입니다.", tip: "지배주주지분과 비지배지분으로 나뉩니다."),
        GlossaryTerm(category: "운전자본 (NWC)", title: "순운전자본 (NWC)", plain: "[매출채권(받을 돈) + 재고자산 - 매입채무(줄 돈)]으로 영업에 묶여있는 단기 자금입니다.", tip: "NWC가 증가하면 현금이 묶이고, 감소하면 현금이 회수됩니다."),
        GlossaryTerm(category: "현금흐름 (CF)", title: "영업활동현금흐름 (OCF)", plain: "장부상 이익이 아니라 실제 본업을 통해 통장에 들어온 현금입니다.", tip: "영업이익 + 비현금비용(감가상각) ± 운전자본변동으로 산출됩니다."),
        GlossaryTerm(category: "현금흐름 (CF)", title: "잉여현금흐름 (FCF)", plain: "OCF에서 설비투자(ICF)를 빼고 배당·부채상환에 자유롭게 쓸 수 있는 현금입니다.", tip: "지속 가능한 배당 여력을 판단하는 핵심 지표입니다."),
        GlossaryTerm(category: "현금효율 (CCC)", title: "현금전환주기 (CCC)", plain: "재고(DIO) + 채권회수(DSO) - 매입지급유예(DPO)로 현금이 돌아오기까지의 일수입니다.", tip: "짧을수록 현금 회전력이 우수합니다."),
        GlossaryTerm(category: "수익성 (DuPont)", title: "자기자본이익률 (ROE)", plain: "주주 자본으로 1년간 몇 %의 순이익을 냈는지 보여줍니다 (순이익률×회전율×레버리지).", tip: "듀퐁 분해를 통해 마진·효율·레버리지 중 핵심 원인을 파악합니다."),
    ]
}
