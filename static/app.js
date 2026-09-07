const state = {
  view: "imports",
  status: null,
  settings: null,
  lang: localStorage.getItem("joybuy-lang") || "zh",
  countryPeriod: 7,
  countryOverview: null,
  countryExpanded: new Set(),
  queryOptions: null,
  repContext: {site: "", erp: "", ready: false},
  appleContext: {site: "", erp: "", ready: false},
  appleExpanded: new Set(["iPhone"]),
  promoContext: {site: "", erp: "", ready: false},
  promoMsrpEvent: null,
  selectedPromoEvents: new Set(),
  showAllPromoCalendar: false,
  claimedPromoEvents: new Set(JSON.parse(localStorage.getItem("joybuy-claimed-promo-events") || "[]")),
};

const i18n = {
  zh: {
    appName: "运营工作台", navOverview: "总览", navCountry: "国家信息纵览", navImports: "数据维护",
    navReplenishment: "补货建议", navApple: "品牌专项", navPromotion: "价格与促销", navReporting: "品牌报数", navSettings: "参数配置",
    localOnly: "数据仅保存在本机", heroTitle: "先处理需要行动的商品",
    heroText: "补货、寻源和价格异常集中在一个页面里。", updateData: "更新今日数据",
    recentImports: "最近导入", importTracked: "每次更新都有记录", importsTitle: "数据维护",
    importsText: "按业务规则更新数据。文件可拖入，也可点击选择。", daily: "每日",
    baseTable: "基础底表", baseHelp: "整表替换；优先从内置 EasyBI 数据源下载最新底表。", chooseBase: "选择 base 文件",
    openBaseSource: "打开底表数据源", downloadBaseTemplate: "下载底表模板",
    inventoryAgingTable: "真实库存/库龄底表", inventoryAgingHelp: "独立来源，整表替换；自动识别包含库龄金额字段的库存底表工作表。",
    chooseInventoryAging: "选择库存库龄文件",
    startImport: "开始导入", asNeeded: "按需", supplierQuotes: "供应商报价",
    quoteHelp: "前四列识别；相同 EAN + 供应商覆盖，其余保留。", chooseQuote: "选择报价文件", downloadQuoteTemplate: "下载报价模板",
    clearQuotes: "清空报价", maintain: "维护", directRules: "直供规则",
    appleMaster: "品牌主数据", appleMasterHelp: "按本次文件涉及品牌替换，用于品牌专项补货和型号、子系列、NPI、Part Number 维度。",
    chooseAppleMaster: "选择品牌主数据文件", downloadCurrentAppleMaster: "下载当前品牌主数据", downloadBrandMasterTemplate: "下载品牌主数据模板",
    directHelp: "下载当前规则修改；导入后整表替换，不保留旧规则。", downloadTemplate: "下载模板", downloadDirectTemplate: "下载直供规则模板",
    downloadCurrentRules: "下载当前规则", chooseRule: "选择规则文件",
    soaHelp: "可按SKU或EAN导入，二选一即可；本次涉及品牌的历史 SOA 全部替换。", chooseSoa: "选择 SOA 文件",
    repTitle: "补货建议", repText: "默认隐藏无需补货商品，搜索时仍可查询。",
    exportClean: "仅导出无风险补货", exportCurrent: "导出当前结果",
    searchPlaceholder: "搜索 SKU、名称、品牌或 EAN", allSuppliers: "全部建议供应商",
    allRisks: "全部风险类型", sourcingOnly: "只看需要寻源", showAll: "显示全部",
    allHeroTypes: "全部SKU类型", heroOnly: "仅HERO SKU", nonHeroOnly: "仅非HERO SKU",
    heroSku: "HERO SKU", heroInventory: "库存金额榜", heroFcstSales: "FCST销售金额榜",
    promoTitle: "价格与促销", promoText: "识别价格异常，以及库存/在途与上下架状态不匹配的商品。",
    settingsTitle: "参数配置", settingsText: "修改后会影响下一次页面计算和导出。",
    saveSettings: "保存参数", overview: ["总览", "查看数据状态和今日待办"],
    country: ["国家信息纵览", "按 Site、Team 和品牌分析经营表现"],
    imports: ["数据维护", "更新底表、报价、直供规则和 SOA"],
    replenishment: ["补货建议", "决定补什么、补多少、从哪里补"],
    apple: ["品牌专项", "Apple 维度补货与供应商市场价趋势"],
    promotion: ["价格与促销", "发现需要调价和促销异常的商品"],
    reporting: ["品牌报数", "生成周度销售与库存报数并追溯调整"],
    settings: ["参数配置", "集中维护预测、毛利和价格规则"],
    dataDate: "底表日期", baseRows: "底表记录", quoteRows: "供应商报价", agingRows: "库龄记录",
    directRows: "直供品牌规则", soaRows: "SOA 规则", appleRows: "品牌主数据", noLogs: "暂无导入记录",
    quoteSummaryTitle: "当前报价供应商", quoteSupplierCount: "供应商数", quoteLastUpdated: "报价最后更新",
    quoteCount: "报价数", quoteLatestFile: "最近文件", noQuoteSummary: "暂无供应商报价",
    success: "成功", skipped: "跳过", selectFile: "请先选择文件", importing: "正在导入...",
    clearConfirm: "确认清空全部供应商报价？底表、直供规则、SOA 和参数不会受到影响。",
    clearDone: "供应商报价已清空", deleteSupplierQuotes: "删除", supplierClearConfirm: "确认删除该供应商的全部报价？", supplierClearDone: "供应商报价已删除",
    calculatingRep: "正在计算补货建议...",
    calculatingPromo: "正在计算价格建议...", noResults: "当前筛选下没有结果",
    direct: "直供", sourcing: "需要寻源", perDay: "/天", rank1: "第1名", rank2: "第2名",
    rank3: "第3名", unqualified: "毛利未达标", settingsSaved: "参数已保存",
    netQuote: "未税", grossQuote: "含税",
    countryTitle: "各国家信息纵览", countryText: "按站点、团队和品牌查看经营表现。",
    last7: "最近7天", last14: "最近14天", last30: "最近30天", allSites: "全部 Site", allTeams: "全部 Team",
    allErps: "全部 ERP", allFirstCategories: "全部一级类目",
    allBrands: "全部品牌", groupBrand: "按品牌展示", groupSite: "按 Site 展示",
    groupThirdCategory: "按三级类目展示",
    groupTeam: "按 Team 展示", resetFilters: "重置筛选", topGmv: "GMV 排名",
    multiSelectHint: "按住 Command/Ctrl 可多选筛选项。",
    topGmvText: "当前筛选条件下的前十名", aggregateDetail: "聚合明细",
    totalGmv: "总 GMV", totalSales: "总销量", marginAmount: "毛利额",
    inventoryAmount: "库存金额", intransitAmount: "在途金额",
    fcstSalesAmount: "FCST销售金额", fcstTurnover: "FCST周转",
    marginRate: "加权毛利率", dimension: "维度", skuRows: "底表行数",
    aggregatedRows: "个聚合结果", noOverviewData: "当前筛选下没有经营数据",
    countryComparisonTitle: "国家经营对比",
    countryComparisonText: "选择两个国家，对比核心品牌和产品的 GMV 贡献与利润表现。",
    countryA: "国家 A", countryB: "国家 B",
    compareBy: "对比维度", compareBrand: "品牌", compareThirdCategory: "三级类目", compareProduct: "核心产品",
    sortByContribution: "按 GMV 贡献排序", sortByProfit: "按毛利额排序",
    brandCountryComparison: "品牌国家对比", brandCountryComparisonText: "每个国家最多展示十个核心品牌",
    categoryCountryComparison: "三级类目国家对比", categoryCountryComparisonText: "每个国家最多展示十个核心三级类目",
    productCountryComparison: "核心产品国家对比", productCountryComparisonText: "每个国家最多展示十五个高 GMV 产品",
    gmvContribution: "本国 GMV 贡献", profit: "毛利额", product: "核心产品", category: "三级类目",
    queryScope: "先选择查询范围", queryScopeHelp: "国家和 ERP 均为必填项。",
    chooseCountry: "选择国家", erpPlaceholder: "输入 ERP 账号", startCalculation: "开始计算",
    queryRequired: "请选择国家并输入 ERP 账号", waitingQuery: "请选择国家并输入 ERP 后开始计算",
    queryResult: "查询范围",
    appleTitle: "品牌专项", appleText: "按品牌、型号、子系列、NPI 和 Part Number 复核补货，并观察供应商市场价趋势。",
    appleQueryHelp: "国家和 ERP 必填；专项视角会沿用当前补货逻辑，再叠加品牌主数据。",
    appleDesignTitle: "建议实现方式",
    appleDesignText: "该模块独立于普通补货：先用底表和报价计算补货，再用品牌主数据识别品牌、型号、NPI、大促属性和 Part Number，并用报价历史展示市场价日变化。",
    appleSearchPlaceholder: "搜索 SKU、型号、Part Number、EAN 或名称",
    allMasterBrands: "全部品牌", allModels: "全部型号", allMarketingFlags: "全部子系列/Marketing Flag", allNpi: "全部 NPI", onlyNeeded: "只看需要补货",
    appleSkuCount: "专项SKU", appleSuggestedAmount: "建议补货金额", appleMatchedMaster: "已匹配主数据", appleMarketUpdates: "有报价趋势",
    appleAvailableTurnover: "可用周转", appleTotalTurnover: "含在途周转", appleFcstMix: "FCST Mix",
    appleHeaders: ["产品系列 / SKU", "品牌维度", "FCST / 当前价", "库存 / 补货", "周转 / FCST Mix", "仓报价", "建议供应商", "市场价趋势", "提示"],
    latestMarket: "最新市场价", previousMarket: "上次", marketChange: "变化", noTrend: "暂无历史变化",
    seriesSummary: "系列汇总", skuCount: "SKU数", storageCapacity: "容量",
    promoCalendarTitle: "促销日历", promoCalendarHelp: "按品牌查看 SOA/MSRP 活动，点击品牌筛选下方 SKU。",
    promoCalendarEmpty: "暂无带 MSRP 的促销活动", promoCalendarSkuCount: "MSRP SKU",
    activeCalendarFilter: "当前日历筛选", clearCalendarFilter: "清除日历筛选",
    claimPromoEvent: "标记已 claim", unclaimPromoEvent: "取消 claim", showAllPromoCalendar: "显示全部日历",
    showOpenPromoCalendar: "隐藏已 claim", claimedStatus: "已 claim", calendarMsrp: "活动MSRP",
    calendarSoaAmount: "SOA未税", calendarSoaCostVat: "SOA后含税成本",
    exportSelectedSoa: "导出选中SOA", selectedSoaCount: "已选择SOA", selectSoa: "选择",
    allPromotionTags: "全部推广标签", promotionTagOnly: "仅推广标签", noPromotionTag: "无推广标签",
    repHeaders: ["SKU / 商品", "品牌", "FCST", "可用", "在途", "建议补货", "建议供应商与参考报价", "毛利", "提示"],
    promoHeaders: ["SKU / 商品", "品牌", "可用 / 在途", "含在途库存金额", "长库龄金额", "含税成本", "FCST周转", "当前价", "历史价", "MSRP", "建议价", "当前 / 建议毛利", "推广标签", "提示"],
    reportingTitle: "品牌报数看板", reportingText: "维护周度报数、自动联动库存并保留全部调数记录。",
    exportBrandPackage: "导出品牌历史周报",
    initialOrNewSku: "初始 / 新SKU", reportingBaseline: "报数基线与SKU清单",
    reportingBaselineHelp: "首次导入全部报数SKU；后续可用相同模板新增SKU。",
    chooseReportingBaseline: "选择基线或新SKU文件", weekly: "每周", weeklyInbound: "本周入库明细",
    weeklyInboundHelp: "相同周次、PO、国家和SKU覆盖，不重复累计。", chooseInbound: "选择本周入库文件",
    generateWeek: "生成新一周报数", generateWeekHelp: "使用上一周报数、本周入库和最新base近7天数据。",
    generate: "生成", chooseWeek: "选择周次", reportingSearch: "搜索SKU、商品或品牌",
    reportingDetail: "本周报数明细", adjustmentHistory: "调数记录",
    adjustmentHistoryHelp: "保存每次调整前后销售、库存、原因和时间。",
    adjustReporting: "调整本周报数", reportedSalesWeek: "本周报数销售",
    adjustReason: "调数原因", cancel: "取消", saveAdjustment: "保存调整",
    reportingSkuCount: "报数SKU", inboundWeek: "导入/确认入库", actualSalesWeek: "实际销量",
    pendingInbound: "最近3周待匹配入库",
    reportedSalesWeekTotal: "报数销量", reportedInventory: "报数库存", warningRows: "异常SKU",
    salesCap: "销售上限", actualInventory: "实际库存", inventoryGap: "报数-实际库存",
    previousSales: "上周销售 报数/实际", previousInventory: "上周库存 报数/实际",
    inventoryChange: "本周库存变化 报数/实际", rollingCheck: "滚动勾稽 报数/实际",
    adjustment: "调数",
    days: "天",
  },
  en: {
    appName: "Operations Console", navOverview: "Overview", navCountry: "Country Overview", navImports: "Data",
    navReplenishment: "Replenishment", navApple: "Brand Focus", navPromotion: "Pricing & Promotion", navReporting: "Brand Reporting", navSettings: "Settings",
    localOnly: "Data stays on this computer", heroTitle: "Start with products that need action",
    heroText: "Replenishment, sourcing, and pricing exceptions in one place.", updateData: "Update Data",
    recentImports: "Recent Imports", importTracked: "Every update is logged", importsTitle: "Data Management",
    importsText: "Update each dataset according to its business rule.", daily: "Daily",
    baseTable: "Base Table", baseHelp: "Full replacement; download the latest base from the built-in EasyBI source first.", chooseBase: "Choose base file",
    openBaseSource: "Open Base Data Source", downloadBaseTemplate: "Download Base Template",
    inventoryAgingTable: "True Inventory / Aging Base", inventoryAgingHelp: "Independent source, full replacement; automatically detects the inventory-aging worksheet with aging amount fields.",
    chooseInventoryAging: "Choose inventory aging file",
    startImport: "Import", asNeeded: "As needed", supplierQuotes: "Supplier Quotes",
    quoteHelp: "Reads the first four columns; same EAN + supplier is overwritten.", chooseQuote: "Choose quote file", downloadQuoteTemplate: "Download Quote Template",
    clearQuotes: "Clear Quotes", maintain: "Maintain", directRules: "Direct-Supply Rules",
    appleMaster: "Brand Master Data", appleMasterHelp: "Replaces only brands included in the imported file; used for Brand Focus dimensions: model, variant, NPI, and Part Number.",
    chooseAppleMaster: "Choose brand master file", downloadCurrentAppleMaster: "Download Current Brand Master", downloadBrandMasterTemplate: "Download Brand Master Template",
    directHelp: "Download and edit current rules; import replaces all existing rules.",
    downloadTemplate: "Download Template", downloadCurrentRules: "Download Current Rules", downloadDirectTemplate: "Download Direct Rules Template", chooseRule: "Choose rule file",
    soaHelp: "Import by SKU or EAN; only one is required. All prior SOA rows for brands in this file are replaced.", chooseSoa: "Choose SOA file",
    repTitle: "Replenishment", repText: "Items not needing replenishment stay hidden but remain searchable.",
    exportClean: "Export Risk-Free Replenishment", exportCurrent: "Export Current Results",
    searchPlaceholder: "Search SKU, name, brand, or EAN", allSuppliers: "All Recommended Suppliers",
    allRisks: "All Risk Types", sourcingOnly: "Sourcing required only", showAll: "Show all",
    allHeroTypes: "All SKU Types", heroOnly: "HERO SKUs Only", nonHeroOnly: "Non-HERO SKUs Only",
    heroSku: "HERO SKU", heroInventory: "Inventory Value Rank", heroFcstSales: "FCST Sales Value Rank",
    promoTitle: "Pricing & Promotion", promoText: "Detect pricing exceptions and inventory/listing status mismatches.",
    settingsTitle: "Settings", settingsText: "Changes apply to the next calculation and export.",
    saveSettings: "Save Settings", overview: ["Overview", "Review data status and today's actions"],
    country: ["Country Overview", "Analyze performance by Site, Team, and brand"],
    imports: ["Data Management", "Update base, quotes, direct-supply rules, and SOA"],
    replenishment: ["Replenishment", "Decide what to buy, how much, and from whom"],
    apple: ["Brand Focus", "Apple-dimensional replenishment and supplier market price trends"],
    promotion: ["Pricing & Promotion", "Find price changes and promotion exceptions"],
    reporting: ["Brand Reporting", "Generate weekly reported sales and inventory with adjustment history"],
    settings: ["Settings", "Manage forecast, margin, and pricing rules"],
    dataDate: "Base date", baseRows: "Base rows", quoteRows: "Supplier quotes", agingRows: "Aging rows",
    directRows: "Direct-supply rules", soaRows: "SOA rules", appleRows: "Brand master rows", noLogs: "No imports yet",
    quoteSummaryTitle: "Current Quote Suppliers", quoteSupplierCount: "Suppliers", quoteLastUpdated: "Last quote update",
    quoteCount: "Quotes", quoteLatestFile: "Latest file", noQuoteSummary: "No supplier quotes yet",
    success: "Imported", skipped: "Skipped", selectFile: "Select a file first", importing: "Importing...",
    clearConfirm: "Clear all supplier quotes? Base data, direct-supply rules, SOA, and settings will not be changed.",
    clearDone: "Supplier quotes cleared", deleteSupplierQuotes: "Delete", supplierClearConfirm: "Delete all quotes for this supplier?", supplierClearDone: "Supplier quotes deleted",
    calculatingRep: "Calculating replenishment...",
    calculatingPromo: "Calculating price recommendations...", noResults: "No results for the current filters",
    direct: "Direct", sourcing: "Sourcing required", perDay: "/day", rank1: "1st", rank2: "2nd",
    rank3: "3rd", unqualified: "Below margin target", settingsSaved: "Settings saved",
    netQuote: "Net", grossQuote: "Gross",
    countryTitle: "Country Performance Overview", countryText: "Review performance by site, team, and brand.",
    last7: "Last 7 Days", last14: "Last 14 Days", last30: "Last 30 Days", allSites: "All Sites", allTeams: "All Teams",
    allErps: "All ERP", allFirstCategories: "All First Categories",
    allBrands: "All Brands", groupBrand: "Group by Brand", groupSite: "Group by Site",
    groupThirdCategory: "Group by Third Category",
    groupTeam: "Group by Team", resetFilters: "Reset Filters", topGmv: "GMV Ranking",
    multiSelectHint: "Hold Command/Ctrl to select multiple filter values.",
    topGmvText: "Top ten under the current filters", aggregateDetail: "Aggregate Detail",
    totalGmv: "Total GMV", totalSales: "Units Sold", marginAmount: "Gross Margin",
    inventoryAmount: "Inventory Value", intransitAmount: "In-Transit Value",
    fcstSalesAmount: "FCST Sales Value", fcstTurnover: "FCST Turnover",
    marginRate: "Weighted Margin Rate", dimension: "Dimension", skuRows: "Base Rows",
    aggregatedRows: "aggregate results", noOverviewData: "No performance data for the current filters",
    countryComparisonTitle: "Country Performance Comparison",
    countryComparisonText: "Select two countries to compare core brands and products by GMV contribution and profitability.",
    countryA: "Country A", countryB: "Country B",
    compareBy: "Compare by", compareBrand: "Brand", compareThirdCategory: "Third Category", compareProduct: "Core Product",
    sortByContribution: "Sort by GMV Contribution", sortByProfit: "Sort by Gross Margin",
    brandCountryComparison: "Brand Comparison by Country", brandCountryComparisonText: "Up to ten core brands per country",
    categoryCountryComparison: "Third Category Comparison", categoryCountryComparisonText: "Up to ten core third categories per country",
    productCountryComparison: "Core Product Comparison", productCountryComparisonText: "Up to fifteen high-GMV products per country",
    gmvContribution: "Country GMV Share", profit: "Gross Margin", product: "Core Product", category: "Third Category",
    queryScope: "Choose the query scope first", queryScopeHelp: "Country and ERP are both required.",
    chooseCountry: "Select Country", erpPlaceholder: "Enter ERP account", startCalculation: "Calculate",
    queryRequired: "Select a country and enter an ERP account", waitingQuery: "Select a country and enter ERP, then calculate",
    queryResult: "Query scope",
    appleTitle: "Brand Focus", appleText: "Review replenishment by brand, model, variant, NPI, and Part Number, with supplier market price trends.",
    appleQueryHelp: "Country and ERP are required; this view reuses replenishment logic and adds brand master data.",
    appleDesignTitle: "Recommended implementation",
    appleDesignText: "Keep this module separate from standard replenishment: calculate demand from base and quotes, enrich with brand master dimensions, then use quote history to show daily market price movement.",
    appleSearchPlaceholder: "Search SKU, model, Part Number, EAN, or name",
    allMasterBrands: "All Brands", allModels: "All Models", allMarketingFlags: "All Variants / Marketing Flags", allNpi: "All NPI", onlyNeeded: "Needs replenishment only",
    appleSkuCount: "Focus SKUs", appleSuggestedAmount: "Suggested Replenishment Value", appleMatchedMaster: "Master Data Matched", appleMarketUpdates: "With Quote Trend",
    appleAvailableTurnover: "Available Turnover", appleTotalTurnover: "Turnover incl. In-Transit", appleFcstMix: "FCST Mix",
    appleHeaders: ["Product Series / SKU", "Brand Dimensions", "FCST / Current Price", "Inventory / Replenishment", "Turnover / FCST Mix", "Warehouse Quote", "Recommended Supplier", "Market Price Trend", "Risk"],
    latestMarket: "Latest Market", previousMarket: "Previous", marketChange: "Change", noTrend: "No historical movement yet",
    seriesSummary: "Series Summary", skuCount: "SKU Count", storageCapacity: "Capacity",
    promoCalendarTitle: "Promotion Calendar", promoCalendarHelp: "Review SOA/MSRP campaigns by brand. Click a brand to filter SKUs below.",
    promoCalendarEmpty: "No MSRP promotion campaigns yet", promoCalendarSkuCount: "MSRP SKUs",
    activeCalendarFilter: "Active calendar filter", clearCalendarFilter: "Clear calendar filter",
    claimPromoEvent: "Mark claimed", unclaimPromoEvent: "Unclaim", showAllPromoCalendar: "Show all calendar",
    showOpenPromoCalendar: "Hide claimed", claimedStatus: "Claimed", calendarMsrp: "Calendar MSRP",
    calendarSoaAmount: "SOA Net", calendarSoaCostVat: "Gross Cost after SOA",
    exportSelectedSoa: "Export Selected SOA", selectedSoaCount: "Selected SOA", selectSoa: "Select",
    allPromotionTags: "All Promotion Tags", promotionTagOnly: "Promotion Tag Only", noPromotionTag: "No Promotion Tag",
    repHeaders: ["SKU / Product", "Brand", "FCST", "Available", "In Transit", "Suggested Qty", "Recommended Supplier & Quote References", "Margin", "Risk"],
    promoHeaders: ["SKU / Product", "Brand", "Available / In Transit", "Inventory Value incl. In Transit", "Aged Inventory Value", "Gross Cost", "FCST Turnover", "Current Price", "Historical Price", "MSRP", "Recommended Price", "Current / Recommended Margin", "Promotion Tag", "Risk"],
    reportingTitle: "Brand Reporting Dashboard", reportingText: "Maintain weekly reported sales and inventory with a full adjustment trail.",
    exportBrandPackage: "Export Brand History Package",
    initialOrNewSku: "Initial / New SKU", reportingBaseline: "Reporting Baseline & SKU List",
    reportingBaselineHelp: "Import all reporting SKUs initially; reuse the template to add new SKUs.",
    chooseReportingBaseline: "Choose baseline or new-SKU file", weekly: "Weekly", weeklyInbound: "Weekly Inbound Detail",
    weeklyInboundHelp: "Same week, PO, country, and SKU is overwritten rather than duplicated.", chooseInbound: "Choose weekly inbound file",
    generateWeek: "Generate New Reporting Week", generateWeekHelp: "Uses prior reported values, weekly inbound, and the latest base 7-day data.",
    generate: "Generate", chooseWeek: "Select Week", reportingSearch: "Search SKU, product, or brand",
    reportingDetail: "Weekly Reporting Detail", adjustmentHistory: "Adjustment History",
    adjustmentHistoryHelp: "Keeps before/after sales, inventory, reason, and timestamp.",
    adjustReporting: "Adjust Weekly Reporting", reportedSalesWeek: "Reported Sales This Week",
    adjustReason: "Adjustment Reason", cancel: "Cancel", saveAdjustment: "Save Adjustment",
    reportingSkuCount: "Reporting SKUs", inboundWeek: "Imported/Recognized Inbound", actualSalesWeek: "Actual Sales",
    pendingInbound: "Unmatched Inbound from Last 3 Weeks",
    reportedSalesWeekTotal: "Reported Sales", reportedInventory: "Reported Inventory", warningRows: "Exception SKUs",
    salesCap: "Sales Cap", actualInventory: "Actual Inventory", inventoryGap: "Reported - Actual Inventory",
    previousSales: "Prior Sales Reported/Actual", previousInventory: "Prior Inventory Reported/Actual",
    inventoryChange: "Weekly Inventory Change Reported/Actual", rollingCheck: "Rolling Check Reported/Actual",
    adjustment: "Adjust",
    days: "days",
  },
};

const settingDefs = [
  ["forecast_days", ["FCST 覆盖天数", "FCST Coverage Days"], ["预测需要覆盖的库存天数", "Inventory coverage horizon"], "number", 1],
  ["forecast_weight_7", ["近 7 天权重", "Last 7 Days Weight"], ["近期销量变化更敏感", "Most responsive to recent demand"], "number", 0.05],
  ["forecast_weight_8_14", ["第 8-14 天权重", "Days 8-14 Weight"], ["中短期销量参考", "Mid-short-term demand"], "number", 0.05],
  ["forecast_weight_15_30", ["第 15-30 天权重", "Days 15-30 Weight"], ["较稳定的历史基线", "Stable historical baseline"], "number", 0.05],
  ["forecast_floor_ratio", ["预测下限倍数", "Forecast Floor Ratio"], ["相对 30 天有效日均", "Relative to valid 30-day daily sales"], "number", 0.1],
  ["forecast_cap_ratio", ["预测上限倍数", "Forecast Cap Ratio"], ["限制短期销量异常放大", "Caps short-term spikes"], "number", 0.1],
  ["min_effective_days", ["最低有效天数", "Minimum Valid Days"], ["近期毛利和销量采用的最少天数", "Minimum days for recent margin and sales"], "number", 1],
  ["min_effective_sales", ["最低有效销量", "Minimum Valid Sales"], ["低于该销量时扩大观察周期", "Expands the lookback when sales are lower"], "number", 1],
  ["nondirect_margin_floor", ["非直供补货毛利底线", "Non-Direct Margin Floor"], ["可填写负数，例如 -0.10", "Negative values are allowed"], "percent", 0.01],
  ["apple_quote_margin_min", ["苹果报价最低毛利", "Apple Quote Margin"], ["筛选合格供应商报价", "Qualifies supplier quotes"], "percent", 0.01],
  ["price_competitiveness_turnover_days", ["价格竞争力周转上限", "Price Competitiveness Turnover Limit"], ["超过该 FCST 周转天数时提示当前价格竞争力存疑", "Flags questionable price competitiveness above this FCST turnover"], "number", 1],
  ["aged_inventory_days_min", ["长库龄风险阈值天数", "Aged Inventory Risk Days"], ["大于等于该库龄桶起始天数的金额会触发价格与促销风险", "Flags Pricing & Promotion rows with aging-bucket value at or above this day threshold"], "number", 1],
  ["promotion_tag_margin_min", ["推广标签最低毛利率", "Promotion Tag Margin Min"], ["当前毛利率高于该值才打推广标签", "Tags SKUs only when current margin is above this value"], "percent", 0.01],
  ["promotion_tag_inventory_min", ["推广标签库存金额下限", "Promotion Tag Inventory Value Min"], ["含库存与在途金额高于该值才打推广标签", "Tags SKUs only when inventory value incl. in-transit exceeds this value"], "number", 100],
  ["promotion_tag_turnover_min", ["推广标签周转天数下限", "Promotion Tag Turnover Min"], ["FCST周转天数高于该值才打推广标签", "Tags SKUs only when FCST turnover days exceeds this value"], "number", 1],
  ["hero_inventory_top_percent", ["HERO库存金额前X%", "HERO Inventory Value Top %"], ["按含库存与在途金额排名，进入该比例即为HERO", "HERO threshold by inventory plus in-transit value rank"], "percent", 1],
  ["hero_fcst_sales_top_percent", ["HERO FCST销售金额前X%", "HERO FCST Sales Value Top %"], ["按FCST数量乘当前销售价排名，进入该比例即为HERO", "HERO threshold by FCST units times current selling price"], "percent", 1],
  ["vat_rate", ["VAT 税率", "VAT Rate"], ["销售价转未税口径", "Converts gross selling price to net"], "percent", 0.01],
  ["soa_expiry_alert_days", ["SOA 到期提醒天数", "SOA Expiry Alert Days"], ["临近到期时提醒", "Alerts before expiry"], "number", 1],
  ["price_rounding", ["价格尾数", "Price Ending"], ["建议价格的尾数规则", "Ending rule for recommendations"], "select", null],
];

function tr(key) { return i18n[state.lang][key] ?? key; }

async function api(url, options = {}) {
  const response = await fetch(url, options);
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(data.error || "Request failed");
  return data;
}

function toast(message, error = false) {
  const el = document.querySelector("#toast");
  el.textContent = message;
  el.className = `toast show${error ? " error" : ""}`;
  clearTimeout(toast.timer);
  toast.timer = setTimeout(() => el.className = "toast", 3200);
}

function applyLanguage() {
  document.documentElement.lang = state.lang === "en" ? "en" : "zh-CN";
  document.querySelectorAll("[data-i18n]").forEach(el => el.textContent = tr(el.dataset.i18n));
  document.querySelectorAll("[data-i18n-placeholder]").forEach(el => el.placeholder = tr(el.dataset.i18nPlaceholder));
  document.querySelector("#language-toggle").textContent = state.lang === "zh" ? "EN" : "中文";
  const [title, subtitle] = tr(state.view);
  document.querySelector("#page-title").textContent = title;
  document.querySelector("#page-subtitle").textContent = subtitle;
  if (state.status) renderStatus(state.status);
  if (state.view === "replenishment") renderReplenishmentState();
  if (state.view === "apple") renderAppleState();
  if (state.view === "promotion") renderPromotionState();
  if (state.view === "settings") renderSettings();
}

function setView(view) {
  if (!document.querySelector(`#view-${view}`)) view = "imports";
  state.view = view;
  document.querySelectorAll(".view").forEach(el => el.classList.toggle("active", el.id === `view-${view}`));
  document.querySelectorAll(".nav-item").forEach(el => el.classList.toggle("active", el.dataset.view === view));
  const [title, subtitle] = tr(view);
  document.querySelector("#page-title").textContent = title;
  document.querySelector("#page-subtitle").textContent = subtitle;
  if (view === "replenishment") renderReplenishmentState();
  if (view === "apple") renderAppleState();
  if (view === "promotion") renderPromotionState();
  if (view === "settings") loadSettings();
}

async function loadStatus() {
  try {
    state.status = await api("/api/status");
    renderStatus(state.status);
  } catch (error) { toast(error.message, true); }
}

function renderStatus(data) {
  document.querySelector("#data-date").textContent = `${tr("dataDate")} ${data.base_data_date || "--"}`;
  const metrics = [
    [tr("baseRows"), data.counts.base_rows], [tr("quoteRows"), data.counts.supplier_quotes],
    [tr("directRows"), data.counts.direct_rules], [tr("soaRows"), data.counts.soa_rules],
    [tr("appleRows"), data.counts.apple_product_master], [tr("agingRows"), data.counts.inventory_aging_rows],
  ];
  const overviewMetrics = document.querySelector("#overview-metrics");
  if (overviewMetrics) {
    overviewMetrics.innerHTML = metrics.map(
      ([label, value]) => `<div class="metric"><span>${label}</span><strong>${Number(value).toLocaleString()}</strong></div>`
    ).join("");
  }
  renderQuoteSummary(data.quote_summary);
  const logs = document.querySelector("#recent-logs");
  if (!logs) return;
  logs.className = data.logs.length ? "log-list" : "log-list empty";
  logs.innerHTML = data.logs.length ? data.logs.map(log => `
    <div class="log-row">
      <span class="pill">${typeLabel(log.import_type)}</span>
      <div><strong>${escapeHtml(log.filename || "—")}</strong><br><small>${escapeHtml(log.detail || "")} · ${tr("success")} ${log.imported_rows} · ${tr("skipped")} ${log.skipped_rows}</small></div>
      <time>${formatDateTime(log.created_at)}</time>
    </div>`).join("") : tr("noLogs");
}

function renderQuoteSummary(summary) {
  const target = document.querySelector("#quote-summary");
  if (!target) return;
  const suppliers = summary?.suppliers || [];
  target.className = suppliers.length ? "quote-summary" : "quote-summary empty";
  if (!suppliers.length) {
    target.innerHTML = `<div class="quote-summary-title">${tr("quoteSummaryTitle")}</div><p>${tr("noQuoteSummary")}</p>`;
    return;
  }
  target.innerHTML = `
    <div class="quote-summary-title">
      <span>${tr("quoteSummaryTitle")}</span>
      <small>${tr("quoteSupplierCount")}: ${metricNumber(summary.supplier_count, 0)} · ${tr("quoteLastUpdated")}: ${formatDateTime(summary.last_updated_at) || "—"}</small>
    </div>
    <div class="quote-summary-list">
      ${suppliers.map(row => `
        <div class="quote-summary-row">
          <strong title="${escapeHtml(row.supplier)}">${escapeHtml(row.supplier)}</strong>
          <span>${tr("quoteCount")} ${metricNumber(row.quote_count, 0)}</span>
          <button type="button" class="quote-summary-delete" data-supplier="${escapeHtml(row.supplier)}">${tr("deleteSupplierQuotes")}</button>
          <small>${formatDateTime(row.last_updated_at) || "—"}${row.latest_source_file ? ` · ${tr("quoteLatestFile")}: ${escapeHtml(row.latest_source_file)}` : ""}</small>
        </div>`).join("")}
    </div>`;
  document.querySelectorAll(".quote-summary-delete").forEach(button => {
    button.addEventListener("click", () => clearSupplierQuotes(button.dataset.supplier));
  });
}

function typeLabel(type) {
  const labels = state.lang === "en"
    ? {base: "Base", inventory_aging: "Inventory Aging", quotes: "Quotes", quotes_reset: "Quote Reset", apple_master: "Brand Master", brand_master: "Brand Master", direct: "Direct", soa: "SOA", reporting_baseline: "Reporting Baseline", reporting_inbound: "Weekly Inbound"}
    : {base: "底表", inventory_aging: "库存库龄", quotes: "报价", quotes_reset: "报价重置", apple_master: "品牌主数据", brand_master: "品牌主数据", direct: "直供", soa: "SOA", reporting_baseline: "报数基线", reporting_inbound: "周度入库"};
  return labels[type] || type;
}

function formatDateTime(value) { return value ? value.replace("T", " ") : ""; }
function escapeHtml(value) {
  return String(value ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;","\"":"&quot;","'":"&#039;"}[c]));
}
function money(value) { return value == null ? "—" : Number(value).toFixed(2); }
function pct(value) { return value == null ? "—" : `${(Number(value) * 100).toFixed(1)}%`; }
function number(value, digits = 1) { return value == null ? "—" : Number(value).toFixed(digits); }
function metricNumber(value, digits = 0) {
  return new Intl.NumberFormat(state.lang === "en" ? "en-GB" : "zh-CN", {
    maximumFractionDigits: digits,
  }).format(Number(value || 0));
}

function selectedValues(selectorOrElement) {
  const element = typeof selectorOrElement === "string"
    ? document.querySelector(selectorOrElement)
    : selectorOrElement;
  if (!element) return [];
  return [...element.selectedOptions].map(option => option.value).filter(Boolean);
}

function appendMultiParam(params, key, selector) {
  selectedValues(selector).forEach(value => params.append(key, value));
}

function countryQuery() {
  const params = new URLSearchParams();
  params.set("period", String(state.countryPeriod));
  appendMultiParam(params, "site", "#country-site");
  appendMultiParam(params, "team", "#country-team");
  appendMultiParam(params, "brand", "#country-brand");
  appendMultiParam(params, "first_category", "#country-first-category");
  appendMultiParam(params, "erp", "#country-erp");
  params.set("group_by", document.querySelector("#country-group").value);
  return params.toString();
}

async function loadCountryOverview() {
  const table = document.querySelector("#country-table");
  table.innerHTML = `<tbody><tr><td>${state.lang === "en" ? "Loading overview..." : "正在汇总经营数据..."}</td></tr></tbody>`;
  try {
    const data = await api(`/api/country-overview?${countryQuery()}`);
    updateMultiSelect("#country-site", data.dimensions.sites, tr("allSites"));
    updateMultiSelect("#country-team", data.dimensions.teams, tr("allTeams"));
    updateMultiSelect("#country-brand", data.dimensions.brands, tr("allBrands"));
    updateMultiSelect("#country-first-category", data.dimensions.first_categories || [], tr("allFirstCategories"));
    updateMultiSelect("#country-erp", data.dimensions.erps, tr("allErps"));
    state.countryOverview = data;
    updateCountryPairSelectors(data.dimensions.sites);
    renderCountryOverview(data);
  } catch (error) {
    table.innerHTML = "";
    toast(error.message, true);
  }
}

function renderCountryOverview(data) {
  const summary = data.summary;
  const canExpandBrands = data.group_by === "brand";
  const metrics = [
    [tr("totalGmv"), metricNumber(summary.gmv, 2)],
    [tr("totalSales"), metricNumber(summary.sales, 0)],
    [tr("marginAmount"), metricNumber(summary.margin_amount, 2)],
    [tr("marginRate"), pct(summary.margin_rate)],
    [tr("inventoryAmount"), metricNumber(summary.inventory_amount, 2)],
    [tr("intransitAmount"), metricNumber(summary.intransit_amount, 2)],
    [tr("fcstSalesAmount"), metricNumber(summary.fcst_sales_amount, 2)],
    [tr("fcstTurnover"), summary.fcst_turnover_days == null ? "—" : `${metricNumber(summary.fcst_turnover_days, 1)} ${tr("days")}`],
  ];
  document.querySelector("#country-metrics").innerHTML = metrics.map(
    ([label, value]) => `<div class="metric"><span>${label}</span><strong>${value}</strong></div>`
  ).join("");
  document.querySelector("#country-result-note").textContent = `${data.rows.length} ${tr("aggregatedRows")}`;

  const maxGmv = Math.max(...data.rows.slice(0, 10).map(row => row.gmv), 0);
  document.querySelector("#country-chart").innerHTML = data.rows.length
    ? data.rows.slice(0, 10).map(row => `
      <div class="bar-row">
        <div class="bar-label" title="${escapeHtml(row.dimension)}">${escapeHtml(row.dimension)}</div>
        <div class="bar-track"><span style="width:${maxGmv ? Math.max(1, row.gmv / maxGmv * 100) : 0}%"></span></div>
        <div class="bar-value">${metricNumber(row.gmv, 0)}</div>
      </div>`).join("")
    : `<div class="empty">${tr("noOverviewData")}</div>`;

  const countryCells = row => `
      <td class="number">${metricNumber(row.gmv, 2)}</td>
      <td class="number">${metricNumber(row.sales, 0)}</td>
      <td class="number">${metricNumber(row.margin_amount, 2)}</td>
      <td class="number">${pct(row.margin_rate)}</td>
      <td class="number">${metricNumber(row.inventory_amount, 2)}</td>
      <td class="number">${metricNumber(row.intransit_amount, 2)}</td>
      <td class="number">${metricNumber(row.fcst_sales_amount, 2)}</td>
      <td class="number">${row.fcst_turnover_days == null ? "—" : `${metricNumber(row.fcst_turnover_days, 1)} ${tr("days")}`}</td>
      <td class="number">${metricNumber(row.sku_rows, 0)}</td>`;
  document.querySelector("#country-table").innerHTML = `
    <thead><tr><th class="sticky-col">${tr("dimension")}</th><th class="number">GMV</th><th class="number">${tr("totalSales")}</th><th class="number">${tr("marginAmount")}</th><th class="number">${tr("marginRate")}</th><th class="number">${tr("inventoryAmount")}</th><th class="number">${tr("intransitAmount")}</th><th class="number">${tr("fcstSalesAmount")}</th><th class="number">${tr("fcstTurnover")}</th><th class="number">${tr("skuRows")}</th></tr></thead>
    <tbody>${data.rows.length ? data.rows.map(row => {
      const expanded = state.countryExpanded.has(row.dimension);
      const details = canExpandBrands && expanded ? (row.site_breakdown || []).map(siteRow => `
        <tr class="country-detail-row">
          <td class="sticky-col"><span class="country-detail-label">${escapeHtml(siteRow.site)}</span></td>
          ${countryCells(siteRow)}
        </tr>`).join("") : "";
      return `
      <tr>
      <td class="sticky-col">${canExpandBrands
        ? `<button class="country-expand" data-brand="${escapeHtml(row.dimension)}" aria-expanded="${expanded}"><span>${expanded ? "−" : "+"}</span><strong>${escapeHtml(row.dimension)}</strong></button>`
        : `<strong>${escapeHtml(row.dimension)}</strong>`}</td>
      ${countryCells(row)}</tr>${details}`;
    }).join("")
      : `<tr><td colspan="10" class="empty">${tr("noOverviewData")}</td></tr>`}</tbody>`;
  document.querySelectorAll(".country-expand").forEach(button => {
    button.addEventListener("click", () => {
      const brand = button.dataset.brand;
      if (state.countryExpanded.has(brand)) state.countryExpanded.delete(brand);
      else state.countryExpanded.add(brand);
      renderCountryOverview(state.countryOverview);
    });
  });

  renderCountryComparisons(data);
}

function comparisonSort(rows) {
  const metric = document.querySelector("#country-compare-metric").value;
  return [...rows].sort((a, b) => {
    if (a.site !== b.site) return a.site.localeCompare(b.site);
    return Number(b[metric] || 0) - Number(a[metric] || 0);
  });
}

function updateCountryPairSelectors(sites) {
  const selectA = document.querySelector("#country-compare-a");
  const selectB = document.querySelector("#country-compare-b");
  const currentA = selectA.value;
  const currentB = selectB.value;
  const options = sites.map(site => `<option value="${escapeHtml(site)}">${escapeHtml(site)}</option>`).join("");
  selectA.innerHTML = options;
  selectB.innerHTML = options;

  const preferredA = sites.includes(currentA) ? currentA : (sites.includes("DE") ? "DE" : sites[0]);
  const preferredB = sites.includes(currentB) && currentB !== preferredA
    ? currentB
    : (sites.find(site => site === "FR" && site !== preferredA)
      || sites.find(site => site !== preferredA)
      || preferredA);
  selectA.value = preferredA || "";
  selectB.value = preferredB || "";
}

function selectedComparisonSites() {
  return [
    document.querySelector("#country-compare-a").value,
    document.querySelector("#country-compare-b").value,
  ].filter(Boolean);
}

function renderCountryComparisons(data) {
  const selectedSites = selectedComparisonSites();
  const compareGroup = document.querySelector("#country-compare-group").value;
  const comparisonCard = (rows, labelKey) => `
    <div class="comparison-cards">
      <section class="country-compare-card">
        ${rows.length ? rows.map(row => {
          const label = row[labelKey] || "—";
          return `
          <div class="compare-row">
            <div class="compare-label" title="${escapeHtml(label)}">${escapeHtml(label)}</div>
            <div class="compare-track"><span style="width:${Math.max(1, Math.min(100, Number(row.gmv_share || 0) * 100))}%"></span></div>
            <div class="compare-values">
              <strong>${pct(row.gmv_share)}</strong>
              <small>GMV ${metricNumber(row.gmv, 0)}</small>
              <small class="${Number(row.margin_amount) < 0 ? "negative" : "positive"}">${metricNumber(row.margin_amount, 0)} · ${pct(row.margin_rate)}</small>
            </div>
          </div>`;
        }).join("") : `<div class="empty">${tr("noOverviewData")}</div>`}
      </section>
    </div>`;
  const productTable = productRows => `
    <div class="table-wrap comparison-table-wrap"><table>
      <thead><tr><th>${tr("product")}</th><th>${state.lang === "en" ? "Brand" : "品牌"}</th>
      <th class="number">GMV</th><th class="number">${tr("gmvContribution")}</th>
      <th class="number">${tr("profit")}</th><th class="number">${tr("marginRate")}</th></tr></thead>
      <tbody>${productRows.length ? productRows.map(row => `
        <tr><td class="name"><strong>${escapeHtml(row.sku)}</strong><br>${escapeHtml(row.product)}</td>
        <td>${escapeHtml(row.brand)}</td>
        <td class="number">${metricNumber(row.gmv, 2)}</td>
        <td class="number">${pct(row.gmv_share)}</td>
        <td class="number ${Number(row.margin_amount) < 0 ? "negative" : "positive"}">${metricNumber(row.margin_amount, 2)}</td>
        <td class="number">${pct(row.margin_rate)}</td></tr>`).join("")
        : `<tr><td colspan="6" class="empty">${tr("noOverviewData")}</td></tr>`}</tbody>
    </table></div>`;
  selectedSites.forEach((site, index) => {
    const summary = (data.site_summary || []).find(row => row.site === site);
    const brandRows = comparisonSort(
      (data.brand_comparison || []).filter(row => row.site === site)
    );
    const categoryRows = comparisonSort(
      (data.category_comparison || []).filter(row => row.site === site)
    );
    const productRows = comparisonSort(
      (data.product_comparison || []).filter(row => row.site === site)
    );
    const detail = compareGroup === "product"
      ? {
        panelClass: "country-product-panel",
        title: tr("productCountryComparison"),
        text: tr("productCountryComparisonText"),
        body: productTable(productRows),
      }
      : compareGroup === "third_category"
        ? {
          panelClass: "country-category-panel",
          title: tr("categoryCountryComparison"),
          text: tr("categoryCountryComparisonText"),
          body: comparisonCard(categoryRows, "category"),
        }
        : {
          panelClass: "country-brand-panel",
          title: tr("brandCountryComparison"),
          text: tr("brandCountryComparisonText"),
          body: comparisonCard(brandRows, "brand"),
        };
    const target = document.querySelector(index === 0 ? "#country-column-a" : "#country-column-b");
    target.innerHTML = summary ? `
      <div class="country-column-summary">
        <div class="country-column-title">
          <span>${index === 0 ? tr("countryA") : tr("countryB")}</span>
          <strong>${escapeHtml(site)}</strong>
        </div>
        <div><small>GMV</small><strong>${metricNumber(summary.gmv, 2)}</strong></div>
        <div><small>${tr("profit")}</small><strong class="${Number(summary.margin_amount) < 0 ? "negative" : "positive"}">${metricNumber(summary.margin_amount, 2)}</strong></div>
        <div><small>${tr("marginRate")}</small><strong>${pct(summary.margin_rate)}</strong></div>
      </div>
      <div class="panel ${detail.panelClass}">
        <div class="panel-head">
          <div><h3>${detail.title}</h3><p>${detail.text}</p></div>
        </div>
        ${detail.body}
      </div>` : `<div class="panel empty">${tr("noOverviewData")}</div>`;
  });
}

function queryString(module, overrides = {}) {
  const promo = module === "promotion";
  const context = promo ? state.promoContext : state.repContext;
  const params = new URLSearchParams();
  params.set("site", context.site);
  params.set("erp", context.erp);
  params.set("search", document.querySelector(promo ? "#promo-search" : "#rep-search").value);
  params.set("needed_only", document.querySelector(promo ? "#promo-all" : "#rep-all").checked ? "0" : "1");
  params.set("risk", document.querySelector(promo ? "#promo-risk-type" : "#rep-risk-type").value);
  params.set("hero", document.querySelector(promo ? "#promo-hero" : "#rep-hero").value);
  params.set("lang", state.lang);
  if (promo) {
    params.set("promotion_tag", document.querySelector("#promo-tag").value);
    if (state.promoMsrpEvent) params.set("msrp_event", state.promoMsrpEvent.key);
  }
  if (!promo) {
    params.set("sourcing_only", document.querySelector("#rep-sourcing").checked ? "1" : "0");
    params.set("supplier", document.querySelector("#rep-supplier").value);
  }
  Object.entries(overrides).forEach(([key, value]) => params.set(key, value));
  return params.toString();
}

async function loadQueryOptions(force = false) {
  if (force || !state.queryOptions) state.queryOptions = await api("/api/query-options");
  updateSelect("#rep-query-site", state.queryOptions.sites, tr("chooseCountry"));
  updateSelect("#apple-query-site", state.queryOptions.sites, tr("chooseCountry"));
  updateSelect("#promo-query-site", state.queryOptions.sites, tr("chooseCountry"));
}

function renderQueryPrompt(tableId) {
  document.querySelector(tableId).innerHTML =
    `<tbody><tr><td class="query-empty">${tr("waitingQuery")}</td></tr></tbody>`;
}

function setExportEnabled(module, enabled) {
  document.querySelectorAll(`.export-btn[data-module="${module}"]`).forEach(button => button.disabled = !enabled);
  if (module === "replenishment") document.querySelector("#export-clean").disabled = !enabled;
}

function renderReplenishmentState() {
  loadQueryOptions().catch(error => toast(error.message, true));
  if (state.repContext.ready) loadReplenishment();
  else {
    setExportEnabled("replenishment", false);
    renderQueryPrompt("#rep-table");
  }
}

function appleQueryString() {
  const params = new URLSearchParams();
  params.set("site", state.appleContext.site);
  params.set("erp", state.appleContext.erp);
  params.set("search", document.querySelector("#apple-search").value);
  params.set("brand", document.querySelector("#apple-master-brand").value);
  params.set("model", document.querySelector("#apple-model").value);
  params.set("marketing_flag", document.querySelector("#apple-flag").value);
  params.set("npi", document.querySelector("#apple-npi").value);
  params.set("supplier", document.querySelector("#apple-supplier").value);
  params.set("needed_only", document.querySelector("#apple-needed").checked ? "1" : "0");
  params.set("lang", state.lang);
  return params.toString();
}

function renderAppleState() {
  loadQueryOptions().catch(error => toast(error.message, true));
  if (state.appleContext.ready) loadAppleFocus();
  else {
    document.querySelector("#apple-export").disabled = true;
    document.querySelector("#apple-metrics").innerHTML = "";
    renderQueryPrompt("#apple-table");
  }
}

function renderPromotionState() {
  loadQueryOptions().catch(error => toast(error.message, true));
  loadPromotionCalendar().catch(error => toast(error.message, true));
  if (state.promoContext.ready) loadPromotions();
  else {
    setExportEnabled("promotion", false);
    renderQueryPrompt("#promo-table");
  }
}

function renderPromoCalendarFilter() {
  const target = document.querySelector("#promo-calendar-filter");
  target.innerHTML = state.promoMsrpEvent ? `
    <div class="calendar-filter-pill">
      <span>${tr("activeCalendarFilter")}: <strong>${escapeHtml(state.promoMsrpEvent.brand)}</strong>
      · ${escapeHtml(state.promoMsrpEvent.start_date || "—")} - ${escapeHtml(state.promoMsrpEvent.end_date || "—")}</span>
      <button id="promo-calendar-clear" type="button">${tr("clearCalendarFilter")}</button>
    </div>` : "";
  const clear = document.querySelector("#promo-calendar-clear");
  if (clear) clear.addEventListener("click", () => {
    state.promoMsrpEvent = null;
    renderPromoCalendarFilter();
    if (state.promoContext.ready) loadPromotions();
  });
}

async function loadPromotionCalendar() {
  const target = document.querySelector("#promo-calendar");
  target.innerHTML = `<div class="empty">${state.lang === "en" ? "Loading promotion calendar..." : "正在加载促销日历..."}</div>`;
  const data = await api(`/api/promotion-calendar?lang=${encodeURIComponent(state.lang)}`);
  const allEvents = data.events || [];
  const allEventKeys = new Set(allEvents.map(event => event.key));
  state.selectedPromoEvents = new Set([...state.selectedPromoEvents].filter(key => allEventKeys.has(key)));
  const events = state.showAllPromoCalendar
    ? allEvents
    : allEvents.filter(event => !state.claimedPromoEvents.has(event.key));
  target.innerHTML = `
    <div class="promo-calendar-actions">
      <button class="secondary" id="promo-calendar-export" type="button" ${state.selectedPromoEvents.size ? "" : "disabled"}>
        ${tr("exportSelectedSoa")}
      </button>
      <button class="secondary" id="promo-calendar-show-all" type="button">
        ${state.showAllPromoCalendar ? tr("showOpenPromoCalendar") : tr("showAllPromoCalendar")}
      </button>
      <small>${tr("selectedSoaCount")}: ${metricNumber(state.selectedPromoEvents.size, 0)} · ${metricNumber(events.length, 0)} / ${metricNumber(allEvents.length, 0)}</small>
    </div>
    ${events.length ? `<div class="promo-calendar-grid">${events.map(event => {
      const claimed = state.claimedPromoEvents.has(event.key);
      const selected = state.selectedPromoEvents.has(event.key);
      return `
      <article class="promo-calendar-card ${claimed ? "claimed" : ""}">
        <div class="promo-calendar-card-head">
          <label class="promo-calendar-select">
            <input type="checkbox" data-event="${escapeHtml(event.key)}" ${selected ? "checked" : ""}>
            <span>${tr("selectSoa")}</span>
          </label>
          <button class="promo-calendar-claim" data-event="${escapeHtml(event.key)}">${claimed ? tr("unclaimPromoEvent") : tr("claimPromoEvent")}</button>
        </div>
        <button class="promo-calendar-brand" data-event="${escapeHtml(event.key)}">${escapeHtml(event.brand)}</button>
        ${claimed ? `<div class="promo-calendar-status">${tr("claimedStatus")}</div>` : ""}
        <div class="promo-calendar-dates">${escapeHtml(event.start_date || "—")} - ${escapeHtml(event.end_date || "—")}</div>
        <div class="promo-calendar-meta">
          <span>${escapeHtml(event.week_label)}</span>
          <span>${metricNumber(event.sku_count, 0)} ${tr("promoCalendarSkuCount")}</span>
        </div>
      </article>`;
    }).join("")}</div>` : `<div class="empty">${tr("promoCalendarEmpty")}</div>`}`;
  const exportButton = document.querySelector("#promo-calendar-export");
  if (exportButton) exportButton.addEventListener("click", exportSelectedPromoSoa);
  const showAllButton = document.querySelector("#promo-calendar-show-all");
  if (showAllButton) showAllButton.addEventListener("click", () => {
    state.showAllPromoCalendar = !state.showAllPromoCalendar;
    loadPromotionCalendar().catch(error => toast(error.message, true));
  });
  document.querySelectorAll(".promo-calendar-select input").forEach(input => {
    input.addEventListener("change", () => {
      const key = input.dataset.event;
      if (input.checked) state.selectedPromoEvents.add(key);
      else state.selectedPromoEvents.delete(key);
      loadPromotionCalendar().catch(error => toast(error.message, true));
    });
  });
  document.querySelectorAll(".promo-calendar-brand").forEach(button => {
    button.addEventListener("click", () => {
      const event = events.find(item => item.key === button.dataset.event);
      if (!event) return;
      state.promoMsrpEvent = event;
      document.querySelector("#promo-search").value = "";
      document.querySelector("#promo-risk-type").value = "";
      document.querySelector("#promo-hero").value = "";
      document.querySelector("#promo-tag").value = "";
      document.querySelector("#promo-all").checked = true;
      renderPromoCalendarFilter();
      if (!state.promoContext.ready) return toast(tr("queryRequired"), true);
      loadPromotions();
    });
  });
  document.querySelectorAll(".promo-calendar-claim").forEach(button => {
    button.addEventListener("click", () => {
      const key = button.dataset.event;
      if (state.claimedPromoEvents.has(key)) state.claimedPromoEvents.delete(key);
      else state.claimedPromoEvents.add(key);
      localStorage.setItem("joybuy-claimed-promo-events", JSON.stringify([...state.claimedPromoEvents]));
      if (state.promoMsrpEvent?.key === key) {
        state.promoMsrpEvent = null;
        renderPromoCalendarFilter();
        if (state.promoContext.ready) loadPromotions();
      }
      loadPromotionCalendar().catch(error => toast(error.message, true));
    });
  });
  renderPromoCalendarFilter();
}

function exportSelectedPromoSoa() {
  if (!state.selectedPromoEvents.size) return toast(state.lang === "en" ? "Select at least one SOA event" : "请至少选择一个SOA项目", true);
  if (!state.promoContext.ready) return toast(tr("queryRequired"), true);
  const params = new URLSearchParams({
    site: state.promoContext.site,
    erp: state.promoContext.erp,
  });
  [...state.selectedPromoEvents].forEach(key => params.append("event", key));
  window.location.href = `/api/promotion-calendar/export?${params.toString()}`;
}

function runScopedQuery(module) {
  const promo = module === "promotion";
  const apple = module === "apple";
  const siteSelector = promo ? "#promo-query-site" : (apple ? "#apple-query-site" : "#rep-query-site");
  const erpSelector = promo ? "#promo-query-erp" : (apple ? "#apple-query-erp" : "#rep-query-erp");
  const site = document.querySelector(siteSelector).value;
  const erp = document.querySelector(erpSelector).value.trim();
  if (!site || !erp) return toast(tr("queryRequired"), true);
  const context = promo ? state.promoContext : (apple ? state.appleContext : state.repContext);
  context.site = site;
  context.erp = erp;
  context.ready = true;
  setExportEnabled(module, true);
  if (apple) document.querySelector("#apple-export").disabled = false;
  if (promo) loadPromotions();
  else if (apple) loadAppleFocus();
  else loadReplenishment();
}

function invalidateScopedQuery(module) {
  const context = module === "promotion" ? state.promoContext : (module === "apple" ? state.appleContext : state.repContext);
  context.ready = false;
  setExportEnabled(module, false);
  if (module === "apple") document.querySelector("#apple-export").disabled = true;
  renderQueryPrompt(module === "promotion" ? "#promo-table" : (module === "apple" ? "#apple-table" : "#rep-table"));
}

function updateSelect(id, options, placeholder, valueKey = "value", labelKey = "label") {
  const select = document.querySelector(id);
  const current = select.value;
  select.innerHTML = `<option value="">${escapeHtml(placeholder)}</option>` + options.map(option => {
    const value = typeof option === "string" ? option : option[valueKey];
    const label = typeof option === "string" ? option : option[labelKey];
    return `<option value="${escapeHtml(value)}">${escapeHtml(label)}</option>`;
  }).join("");
  if ([...select.options].some(option => option.value === current)) select.value = current;
}

function updateMultiSelect(id, options, placeholder, valueKey = "value", labelKey = "label") {
  const select = document.querySelector(id);
  const current = new Set(selectedValues(select));
  select.innerHTML = `<option value="">${escapeHtml(placeholder)}</option>` + options.map(option => {
    const value = typeof option === "string" ? option : option[valueKey];
    const label = typeof option === "string" ? option : option[labelKey];
    return `<option value="${escapeHtml(value)}">${escapeHtml(label)}</option>`;
  }).join("");
  let restored = 0;
  [...select.options].forEach(option => {
    option.selected = current.has(option.value);
    if (option.selected) restored += 1;
  });
  if (!restored && select.options.length) select.options[0].selected = true;
}

function normalizeMultiSelect(select) {
  const selected = selectedValues(select);
  if (selected.length) {
    [...select.options].forEach(option => {
      if (!option.value) option.selected = false;
    });
  } else if (select.options.length) {
    select.options[0].selected = true;
  }
}

function clearMultiSelect(selector) {
  const select = document.querySelector(selector);
  if (!select) return;
  [...select.options].forEach(option => {
    option.selected = !option.value;
  });
}

function quoteReferences(row) {
  const refs = row.quote_rankings || [];
  const visibleRefs = row.supplier ? refs.slice(1, 3) : refs.slice(0, 3);
  return visibleRefs.map(quote => `
    <small class="quote-ref">${quote.rank === 1 ? tr("rank1") : quote.rank === 2 ? tr("rank2") : tr("rank3")} · ${escapeHtml(quote.supplier)} · ${tr("netQuote")} ${money(quote.price)} / ${tr("grossQuote")} ${money(quote.price_gross)}
    ${quote.qualified ? "" : ` · <span class="bad">${tr("unqualified")}</span>`}</small>`).join("");
}

function heroBadge(row) {
  if (!row.is_hero) return "";
  const ranks = [];
  if (row.hero_inventory_rank) ranks.push(`${tr("heroInventory")} #${row.hero_inventory_rank}`);
  if (row.hero_fcst_sales_rank) ranks.push(`${tr("heroFcstSales")} #${row.hero_fcst_sales_rank}`);
  return `<br><span class="pill">${tr("heroSku")}</span>${ranks.length ? `<br><small>${escapeHtml(ranks.join(" · "))}</small>` : ""}`;
}

function calendarMsrpDetail(row) {
  if (!row.calendar_msrp_active) return "";
  const lines = [
    `<small class="msrp-calendar">*</small><small class="msrp-calendar">${tr("calendarMsrp")}</small>`,
  ];
  if (row.calendar_soa_amount != null) {
    lines.push(`<small class="msrp-calendar">${tr("calendarSoaAmount")}: ${money(row.calendar_soa_amount)}</small>`);
  }
  if (row.calendar_soa_cost_vat != null) {
    lines.push(`<small class="msrp-calendar">${tr("calendarSoaCostVat")}: ${money(row.calendar_soa_cost_vat)}</small>`);
  }
  return `<br>${lines.join("<br>")}`;
}

async function loadReplenishment() {
  if (!state.repContext.ready) return renderReplenishmentState();
  const table = document.querySelector("#rep-table");
  table.innerHTML = `<tbody><tr><td>${tr("calculatingRep")}</td></tr></tbody>`;
  try {
    const data = await api(`/api/replenishment?${queryString("replenishment")}`);
    updateSelect("#rep-supplier", data.suppliers, tr("allSuppliers"));
    updateSelect("#rep-risk-type", data.risk_types, tr("allRisks"), "code", "label");
    setExportEnabled("replenishment", true);
    table.innerHTML = `
      <thead><tr>${tr("repHeaders").map((header, index) => `<th class="${[2,3,4,5,7].includes(index) ? "number" : ""}">${header}</th>`).join("")}</tr></thead>
      <tbody>${data.rows.length ? data.rows.map(row => `
        <tr>
          <td class="name"><strong>${escapeHtml(row.sku)}</strong><br>${escapeHtml(row.name)}<br><small>${escapeHtml(row.eans)}</small></td>
          <td>${escapeHtml(row.brand)}${row.is_direct ? `<br><span class="pill">${tr("direct")}</span>` : ""}${heroBadge(row)}</td>
          <td class="number">${row.forecast_units ?? "—"}<br><small>${row.forecast_daily == null ? "" : `${number(row.forecast_daily, 2)}${tr("perDay")}`}</small></td>
          <td class="number">${row.canuse}</td><td class="number">${row.intransit}</td>
          <td class="number"><strong>${row.suggested_qty}</strong><br><small>${money(row.suggested_amount)}</small></td>
          <td class="supplier-cell">${row.supplier
            ? `<strong>${escapeHtml(row.supplier)}</strong><br><small>${tr("netQuote")} ${money(row.supplier_price)} / ${tr("grossQuote")} ${money(row.supplier_price_gross)}</small>${quoteReferences(row)}`
            : `<span class="pill warn">${tr("sourcing")}</span>${quoteReferences(row)}`}</td>
          <td class="number">${pct(row.supplier_margin)}</td>
          <td class="risk">${escapeHtml(row.risk) || "—"}</td>
        </tr>`).join("") : `<tr><td colspan="9" class="empty">${tr("noResults")}</td></tr>`}</tbody>`;
  } catch (error) { table.innerHTML = ""; toast(error.message, true); }
}

function trendReferences(row) {
  const items = row.trend_suppliers || [];
  if (!items.length) return `<small>${tr("noTrend")}</small>`;
  return `<div class="quote-refs">${items.slice(0, 3).map(item => {
    const delta = item.delta == null ? "" : ` · ${tr("marketChange")} ${number(item.delta, 2)} (${pct(item.delta_pct)})`;
    return `<small>${escapeHtml(item.supplier)}: ${money(item.latest_price)}${delta}</small>`;
  }).join("")}</div>`;
}

function appleTurnoverText(value) {
  return value == null ? "—" : `${number(value, 1)} ${tr("days")}`;
}

function appleMixText(value) {
  return value == null ? "—" : pct(value);
}

function appleTurnoverMixCell(item) {
  const availableLabel = state.lang === "en" ? "Avail" : "可用";
  const totalLabel = state.lang === "en" ? "Incl. transit" : "含在途";
  return `${availableLabel}: ${appleTurnoverText(item.available_turnover_days)}<br><small>${totalLabel}: ${appleTurnoverText(item.total_turnover_days)}</small><br><small>FCST Mix: ${appleMixText(item.fcst_mix)}</small>`;
}

function appleSeriesGroups(rows) {
  const groups = new Map();
  const totalFcstUnits = rows.reduce((sum, row) => sum + Number(row.forecast_units || 0), 0);
  rows.forEach(row => {
    const brand = row.master_brand || row.brand || "Brand";
    const seriesName = row.apple_series || row.apple_model || "Unassigned";
    const series = `${brand} / ${seriesName}`;
    if (!groups.has(series)) {
      groups.set(series, {
        series,
        brand,
        rows: [],
        suggested_qty: 0,
        suggested_amount: 0,
        forecast_daily: 0,
        forecast_units: 0,
        available_turnover_days: null,
        total_turnover_days: null,
        fcst_mix: null,
        canuse: 0,
        intransit: 0,
        latest_market_price: null,
      });
    }
    const group = groups.get(series);
    group.rows.push(row);
    group.suggested_qty += Number(row.suggested_qty || 0);
    group.suggested_amount += Number(row.suggested_amount || 0);
    group.forecast_daily += Number(row.forecast_daily || 0);
    group.forecast_units += Number(row.forecast_units || 0);
    group.canuse += Number(row.canuse || 0);
    group.intransit += Number(row.intransit || 0);
    if (row.latest_market_price != null) {
      const price = Number(row.latest_market_price);
      group.latest_market_price = group.latest_market_price == null ? price : Math.min(group.latest_market_price, price);
    }
  });
  const groupList = [...groups.values()];
  groupList.forEach(group => {
    group.available_turnover_days = group.forecast_daily > 0 ? group.canuse / group.forecast_daily : null;
    group.total_turnover_days = group.forecast_daily > 0 ? (group.canuse + group.intransit) / group.forecast_daily : null;
    group.fcst_mix = totalFcstUnits > 0 ? group.forecast_units / totalFcstUnits : null;
    group.rows.sort((a, b) =>
      String(a.apple_variant || "").localeCompare(String(b.apple_variant || ""), undefined, {numeric: true})
      || Number(a.storage_sort ?? 999999) - Number(b.storage_sort ?? 999999)
      || String(a.name || "").localeCompare(String(b.name || ""), undefined, {numeric: true})
    );
  });
  return groupList.sort((a, b) => Number(b.suggested_amount || 0) - Number(a.suggested_amount || 0)
    || a.series.localeCompare(b.series, undefined, {numeric: true}));
}

function appleDetailRow(row) {
  return `
    <tr class="apple-detail-row">
      <td class="name"><strong>${escapeHtml(row.sku)}</strong><br>${escapeHtml(row.name)}<br><small>EAN: ${escapeHtml(row.eans || "—")}</small></td>
      <td>
        <strong>${escapeHtml(row.apple_variant || row.apple_model || "—")}</strong><br>
        <small>${escapeHtml(row.master_brand || "—")} · ${tr("storageCapacity")}: ${escapeHtml(row.storage_label || "—")} · NPI ${escapeHtml(row.npi || "—")}</small><br>
        <small>PN: ${escapeHtml(row.part_number || "—")}</small>
      </td>
      <td class="number">${row.forecast_units ?? "—"}<br><small>${row.forecast_daily == null ? "" : `${number(row.forecast_daily, 2)}${tr("perDay")}`}</small><br><small>${money(row.current_price)}</small></td>
      <td class="number">${row.canuse} / ${row.intransit}<br><strong>${row.suggested_qty}</strong><br><small>${money(row.suggested_amount)}</small></td>
      <td class="number">${appleTurnoverMixCell(row)}</td>
      <td class="number"><small>${tr("netQuote")} ${money(row.warehouse_quote_net)}</small><br><small>${tr("grossQuote")} ${money(row.warehouse_quote_gross)}</small></td>
      <td>${row.supplier
        ? `<strong>${escapeHtml(row.supplier)}</strong><br><small>${tr("netQuote")} ${money(row.supplier_price)} / ${tr("grossQuote")} ${money(row.supplier_price_gross)}</small>`
        : `<span class="pill warn">${tr("sourcing")}</span>`}</td>
      <td class="number"><strong>${money(row.latest_market_price)}</strong><br><small>${tr("previousMarket")}: ${money(row.previous_market_price)}</small><br><small>${tr("marketChange")}: ${row.market_delta == null ? "—" : `${number(row.market_delta, 2)} (${pct(row.market_delta_pct)})`}</small>${trendReferences(row)}</td>
      <td class="risk">${escapeHtml(row.risk) || "—"}</td>
    </tr>`;
}

function renderAppleGroupedRows(rows) {
  const searchActive = Boolean(document.querySelector("#apple-search").value.trim());
  const groups = appleSeriesGroups(rows);
  return groups.map(group => {
    const key = group.series;
    const expanded = searchActive || state.appleExpanded.has(key);
    const toggle = expanded ? "−" : "+";
    const groupRow = `
      <tr class="apple-series-row">
        <td class="name">
          <button type="button" class="apple-series-toggle" data-series="${escapeHtml(key)}"><span>${toggle}</span><strong>${escapeHtml(key)}</strong></button>
          <small>${tr("seriesSummary")} · ${tr("skuCount")} ${group.rows.length}</small>
        </td>
        <td>${[...new Set(group.rows.map(row => row.apple_variant).filter(Boolean))].slice(0, 4).map(escapeHtml).join("<br>") || "—"}</td>
        <td class="number">—</td>
        <td class="number">${number(group.canuse, 0)} / ${number(group.intransit, 0)}<br><strong>${number(group.suggested_qty, 0)}</strong><br><small>${money(group.suggested_amount)}</small></td>
        <td class="number">${appleTurnoverMixCell(group)}</td>
        <td class="number">—</td>
        <td>—</td>
        <td class="number">${money(group.latest_market_price)}</td>
        <td></td>
      </tr>`;
    return groupRow + (expanded ? group.rows.map(appleDetailRow).join("") : "");
  }).join("");
}

async function loadAppleFocus() {
  if (!state.appleContext.ready) return renderAppleState();
  const table = document.querySelector("#apple-table");
  table.innerHTML = `<tbody><tr><td>${tr("calculatingRep")}</td></tr></tbody>`;
  try {
    const data = await api(`/api/apple-focus?${appleQueryString()}`);
    document.querySelector("#apple-export").disabled = false;
    updateSelect("#apple-master-brand", data.options.brands, tr("allMasterBrands"));
    updateSelect("#apple-model", data.options.models, tr("allModels"));
    updateSelect("#apple-flag", data.options.marketing_flags, tr("allMarketingFlags"));
    updateSelect("#apple-npi", data.options.npis, tr("allNpi"));
    updateSelect("#apple-supplier", data.options.suppliers, tr("allSuppliers"));
    const rows = data.rows || [];
    const suggestedAmount = rows.reduce((sum, row) => sum + Number(row.suggested_amount || 0), 0);
    const totalForecastDaily = rows.reduce((sum, row) => sum + Number(row.forecast_daily || 0), 0);
    const totalAvailableUnits = rows.reduce((sum, row) => sum + Number(row.canuse || 0), 0);
    const totalInventoryUnits = rows.reduce((sum, row) => sum + Number(row.canuse || 0) + Number(row.intransit || 0), 0);
    const availableTurnoverDays = totalForecastDaily > 0 ? totalAvailableUnits / totalForecastDaily : null;
    const totalTurnoverDays = totalForecastDaily > 0 ? totalInventoryUnits / totalForecastDaily : null;
    document.querySelector("#apple-metrics").innerHTML = [
      [tr("appleSkuCount"), rows.length],
      [tr("appleSuggestedAmount"), money(suggestedAmount)],
      [tr("appleAvailableTurnover"), appleTurnoverText(availableTurnoverDays)],
      [tr("appleTotalTurnover"), appleTurnoverText(totalTurnoverDays)],
    ].map(([label, value]) => `<div class="metric"><span>${label}</span><strong>${value}</strong></div>`).join("");
    table.innerHTML = `
      <thead><tr>${tr("appleHeaders").map((header, index) => `<th class="${[2,3,4,5,7].includes(index) ? "number" : ""}">${header}</th>`).join("")}</tr></thead>
      <tbody>${rows.length ? renderAppleGroupedRows(rows) : `<tr><td colspan="9" class="empty">${tr("noResults")}</td></tr>`}</tbody>`;
  } catch (error) { table.innerHTML = ""; toast(error.message, true); }
}

async function loadPromotions() {
  if (!state.promoContext.ready) return renderPromotionState();
  const table = document.querySelector("#promo-table");
  table.innerHTML = `<tbody><tr><td>${tr("calculatingPromo")}</td></tr></tbody>`;
  try {
    const data = await api(`/api/promotions?${queryString("promotion")}`);
    updateSelect("#promo-risk-type", data.risk_types, tr("allRisks"), "code", "label");
    setExportEnabled("promotion", true);
    table.innerHTML = `
      <thead><tr>${tr("promoHeaders").map((header, index) => `<th class="${index >= 2 && index <= 11 ? "number" : ""}">${header}</th>`).join("")}</tr></thead>
      <tbody>${data.rows.length ? data.rows.map(row => `
        <tr>
          <td class="name"><strong>${escapeHtml(row.sku)}</strong><br>${escapeHtml(row.name)}<br><small>EAN: ${escapeHtml(row.eans || "—")}</small><br><small>${escapeHtml(row.reason)}</small></td>
          <td>${escapeHtml(row.brand)}${row.is_direct ? `<br><span class="pill">${tr("direct")}</span>` : ""}${heroBadge(row)}</td>
          <td class="number">${row.stock} / ${row.intransit}</td>
          <td class="number">${money(row.inventory_cost)}</td>
          <td class="number">${money(row.aged_inventory_amount)}</td>
          <td class="number">${money(row.cost_vat)}</td>
          <td class="number">${row.turnover_days == null ? "—" : `${number(row.turnover_days)} ${tr("days")}`}</td>
          <td class="number">${money(row.current_price)}</td>
          <td class="number">${money(row.history_price)}</td><td class="number">${money(row.msrp)}${calendarMsrpDetail(row)}</td>
          <td class="number"><strong>${money(row.recommended_price)}</strong></td>
          <td class="number">${pct(row.current_margin)} / ${pct(row.recommended_margin)}</td>
          <td>${row.promotion_tag ? `<span class="pill">${escapeHtml(row.promotion_tag)}</span>` : "—"}</td>
          <td class="risk">${escapeHtml(row.risk) || "—"}</td>
        </tr>`).join("") : `<tr><td colspan="14" class="empty">${tr("noResults")}</td></tr>`}</tbody>`;
  } catch (error) { table.innerHTML = ""; toast(error.message, true); }
}

async function upload(card) {
  const input = card.querySelector("input[type=file]");
  const button = card.querySelector(".upload-btn");
  if (!input.files.length) return toast(tr("selectFile"), true);
  const form = new FormData();
  form.append("file", input.files[0]);
  button.disabled = true;
  button.textContent = tr("importing");
  try {
    const result = await api(`/api/import/${card.dataset.kind}`, {method: "POST", body: form});
    const summary = state.lang === "en" ? typeLabel(card.dataset.kind) : result.message;
    toast(`${summary}: ${tr("success")} ${result.imported}, ${tr("skipped")} ${result.skipped}`);
    input.value = "";
    await loadStatus();
    if (card.dataset.kind === "base") {
      state.queryOptions = null;
      await loadQueryOptions(true);
    }
  } catch (error) { toast(error.message, true); }
  finally { button.disabled = false; button.textContent = tr("startImport"); }
}

async function clearQuotes() {
  if (!window.confirm(tr("clearConfirm"))) return;
  try {
    const result = await api("/api/quotes", {method: "DELETE"});
    toast(`${tr("clearDone")} (${Number(result.cleared).toLocaleString()})`);
    await loadStatus();
  } catch (error) { toast(error.message, true); }
}

async function clearSupplierQuotes(supplier) {
  if (!supplier) return;
  if (!window.confirm(`${tr("supplierClearConfirm")}\n${supplier}`)) return;
  try {
    const params = new URLSearchParams({supplier});
    const result = await api(`/api/quotes?${params.toString()}`, {method: "DELETE"});
    toast(`${tr("supplierClearDone")}: ${supplier} (${Number(result.cleared).toLocaleString()})`);
    await loadStatus();
  } catch (error) { toast(error.message, true); }
}

async function loadSettings() {
  try {
    state.settings = await api("/api/settings");
    renderSettings();
  } catch (error) { toast(error.message, true); }
}

function renderSettings() {
  if (!state.settings) return;
  const languageIndex = state.lang === "en" ? 1 : 0;
  document.querySelector("#settings-form").innerHTML = settingDefs.map(([key, labels, helps, type, step]) => {
    const value = state.settings[key];
    const control = type === "select"
      ? `<select name="${key}"><option ${value === "0.99" ? "selected" : ""}>0.99</option><option ${value === "0.90" ? "selected" : ""}>0.90</option><option value="整数" ${value === "整数" ? "selected" : ""}>${state.lang === "en" ? "Integer" : "整数"}</option></select>`
      : `<input name="${key}" type="number" step="${step}" value="${type === "percent" ? Number(value) * 100 : value}">`;
    return `<div class="setting-card"><label>${labels[languageIndex]}</label><small>${helps[languageIndex]}${type === "percent" ? " (%)" : ""}</small>${control}</div>`;
  }).join("");
}

async function saveSettings() {
  const form = new FormData(document.querySelector("#settings-form"));
  const payload = {};
  for (const [key, , , type] of settingDefs) {
    const value = form.get(key);
    payload[key] = type === "select" ? value : Number(value) / (type === "percent" ? 100 : 1);
  }
  try {
    await api("/api/settings", {
      method: "PUT", headers: {"Content-Type": "application/json"}, body: JSON.stringify(payload),
    });
    toast(tr("settingsSaved"));
  } catch (error) { toast(error.message, true); }
}

document.querySelector("#nav").addEventListener("click", event => {
  const button = event.target.closest("[data-view]");
  if (button) setView(button.dataset.view);
});
document.querySelectorAll("[data-go]").forEach(button => button.addEventListener("click", () => setView(button.dataset.go)));
document.querySelectorAll(".import-card").forEach(card => card.querySelector(".upload-btn").addEventListener("click", () => upload(card)));
document.querySelector("#clear-quotes").addEventListener("click", clearQuotes);
document.querySelector("#save-settings").addEventListener("click", saveSettings);
document.querySelector("#language-toggle").addEventListener("click", () => {
  state.lang = state.lang === "zh" ? "en" : "zh";
  localStorage.setItem("joybuy-lang", state.lang);
  applyLanguage();
});
document.querySelector("#rep-run").addEventListener("click", () => runScopedQuery("replenishment"));
document.querySelector("#apple-run").addEventListener("click", () => runScopedQuery("apple"));
document.querySelector("#promo-run").addEventListener("click", () => runScopedQuery("promotion"));
document.querySelector("#rep-query-erp").addEventListener("keydown", event => {
  if (event.key === "Enter") runScopedQuery("replenishment");
});
document.querySelector("#apple-query-erp").addEventListener("keydown", event => {
  if (event.key === "Enter") runScopedQuery("apple");
});
document.querySelector("#promo-query-erp").addEventListener("keydown", event => {
  if (event.key === "Enter") runScopedQuery("promotion");
});
document.querySelector("#rep-query-site").addEventListener("change", () => invalidateScopedQuery("replenishment"));
document.querySelector("#rep-query-erp").addEventListener("input", () => invalidateScopedQuery("replenishment"));
document.querySelector("#apple-query-site").addEventListener("change", () => invalidateScopedQuery("apple"));
document.querySelector("#apple-query-erp").addEventListener("input", () => invalidateScopedQuery("apple"));
document.querySelector("#promo-query-site").addEventListener("change", () => invalidateScopedQuery("promotion"));
document.querySelector("#promo-query-erp").addEventListener("input", () => invalidateScopedQuery("promotion"));
document.querySelectorAll(".period-btn").forEach(button => button.addEventListener("click", () => {
  state.countryPeriod = Number(button.dataset.period);
  document.querySelectorAll(".period-btn").forEach(item => item.classList.toggle("active", item === button));
  loadCountryOverview();
}));
document.querySelectorAll("#country-site,#country-team,#country-brand,#country-first-category,#country-erp,#country-group").forEach(el => {
  el.addEventListener("change", () => {
    if (el.multiple) normalizeMultiSelect(el);
    loadCountryOverview();
  });
});
const countryCompareMetric = document.querySelector("#country-compare-metric");
if (countryCompareMetric) countryCompareMetric.addEventListener("change", loadCountryOverview);
const countryCompareGroup = document.querySelector("#country-compare-group");
if (countryCompareGroup) countryCompareGroup.addEventListener("change", () => {
  if (state.countryOverview) renderCountryComparisons(state.countryOverview);
});
document.querySelectorAll("#country-compare-a,#country-compare-b").forEach(select => {
  select.addEventListener("change", event => {
    const other = document.querySelector(event.target.id === "country-compare-a"
      ? "#country-compare-b"
      : "#country-compare-a");
    if (other.value === event.target.value) {
      const alternative = [...other.options].find(option => option.value !== event.target.value);
      if (alternative) other.value = alternative.value;
    }
    if (state.countryOverview) renderCountryComparisons(state.countryOverview);
  });
});
const countryReset = document.querySelector("#country-reset");
if (countryReset) countryReset.addEventListener("click", () => {
  clearMultiSelect("#country-site");
  clearMultiSelect("#country-team");
  clearMultiSelect("#country-brand");
  clearMultiSelect("#country-first-category");
  clearMultiSelect("#country-erp");
  document.querySelector("#country-group").value = "brand";
  loadCountryOverview();
});
document.querySelectorAll("#rep-search,#rep-sourcing,#rep-all,#rep-supplier,#rep-risk-type,#rep-hero").forEach(el => {
  el.addEventListener(el.type === "search" ? "input" : "change", debounce(loadReplenishment, 250));
});
document.querySelectorAll("#apple-search,#apple-master-brand,#apple-model,#apple-flag,#apple-npi,#apple-supplier,#apple-needed").forEach(el => {
  el.addEventListener(el.type === "search" ? "input" : "change", debounce(loadAppleFocus, 250));
});
document.querySelector("#apple-table").addEventListener("click", event => {
  const button = event.target.closest(".apple-series-toggle");
  if (!button) return;
  const series = button.dataset.series;
  if (state.appleExpanded.has(series)) state.appleExpanded.delete(series);
  else state.appleExpanded.add(series);
  loadAppleFocus();
});
document.querySelector("#apple-export").addEventListener("click", () => {
  if (!state.appleContext.ready) return toast(tr("queryRequired"), true);
  window.location.href = `/api/apple-focus/export?${appleQueryString()}`;
});
document.querySelectorAll("#promo-search,#promo-all,#promo-risk-type,#promo-hero,#promo-tag").forEach(el => {
  el.addEventListener(el.type === "search" ? "input" : "change", debounce(loadPromotions, 250));
});
document.querySelectorAll(".export-btn").forEach(button => button.addEventListener("click", () => {
  window.location.href = `/api/export?module=${button.dataset.module}&${queryString(button.dataset.module)}`;
}));
document.querySelector("#export-clean").addEventListener("click", () => {
  window.location.href = `/api/export?module=replenishment&${queryString("replenishment", {
    needed_only: "1", clean_only: "1", search: "", risk: "", hero: "", supplier: "", sourcing_only: "0",
  })}`;
});

function debounce(fn, wait) {
  let timer;
  return (...args) => { clearTimeout(timer); timer = setTimeout(() => fn(...args), wait); };
}

applyLanguage();
loadStatus();
loadQueryOptions().catch(error => toast(error.message, true));
