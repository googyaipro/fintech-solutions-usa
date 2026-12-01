export type SupportedLocale = "en" | "ru" | "he";

export type ColorSchemePreference = "system" | "light" | "dark";

export type UsStateCode = "DE" | "WY" | "TX" | "CA" | "NY";

export interface FxRatesResponse {
  status: "success" | "unavailable";
  rates_source: string;
  synced_at: string;
  date_fx: string | null;
  rates: Record<string, string | number> | null;
  fed_funds_rate: string | number;
  message?: string | null;
}

export interface AnomalyItem {
  tx_id: string;
  date: string;
  category: string;
  amount_usd: string | number;
  reason: string;
}

export interface DlqRecord {
  tx_id: string;
  date: string;
  amount: unknown;
  currency: unknown;
  type: unknown;
  category: string;
  counterparty: string;
  quarantine_reason: string;
  quarantined_at: string;
}

export interface DlqSummary {
  status: "HEALTHY" | "PARTIAL_QUARANTINE" | "ALL_RECORDS_QUARANTINED" | "EMPTY";
  total_incoming: number;
  valid_records_count: number;
  quarantined_count: number;
  quarantined_records: DlqRecord[];
}

export interface UsTaxDeductionDetails {
  qbi_199a_deduction_usd: string | number;
  se_tax_half_deduction_usd: string | number;
  scorp_reasonable_salary_usd: string | number;
  scorp_fica_savings_usd: string | number;
  estimated_quarterly_tax_usd: string | number;
  state_code: UsStateCode;
  state_corp_rate_pct: string | number;
  state_personal_rate_pct: string | number;
  law_references: string;
}

export interface SalesTaxNexusSummary {
  law_reference: string;
  threshold_usd: string | number;
  projected_annual_usd: string | number;
  utilization_pct: string | number;
  risk_level: "SAFE" | "WARNING" | "CRITICAL";
  estimated_sales_tax_annual_usd: string | number;
  estimated_sales_tax_monthly_usd: string | number;
  recommendation: string;
}

export interface FinancialSummary {
  gross_revenue_usd: string | number;
  opex_usd: string | number;
  ebitda_usd: string | number;
  expense_share_pct: string | number;
  net_profit_usd: string | number;
  net_margin_pct: string | number;
  tax_llc_schedule_c_usd: string | number;
  tax_scorp_1120s_usd: string | number;
  tax_ccorp_1120_usd: string | number;
  tax_savings_optimal_usd: string | number;
  recommended_regime: string;
  tax_advice: string;
  runway_months: string | number;
  cash_on_hand_usd: string | number;
  tax_deduction_details: UsTaxDeductionDetails;
  category_breakdown: Record<string, string | number>;
  nexus_compliance: SalesTaxNexusSummary;
}

export interface IngestResponse {
  status: "success" | "quarantined" | "insufficient_data";
  idempotent_replayed: boolean;
  idempotency_key: string | null;
  snapshot_id: string | null;
  message: string;
  records_processed: number;
  applied_fx_rates: Record<string, string | number> | null;
  financial_summary: FinancialSummary;
  anomalies_detected: AnomalyItem[];
  dlq: DlqSummary;
  timestamp: string;
}

export interface CompanyCatalogItem {
  key: string;
  label: string;
  name: string;
  period: string;
  default_state: UsStateCode;
}

export interface AiAuditResponse {
  status: "success" | "unavailable" | "insufficient_data";
  model_used: string;
  locale: SupportedLocale;
  company_name: string;
  period: string;
  ai_audit_report: string;
  generated_at: string;
}
