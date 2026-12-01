import { useCallback, useEffect, useState } from "react";

import { AiAuditPanel } from "@/components/AiAuditPanel";
import { AnomaliesTable } from "@/components/AnomaliesTable";
import { ChartsSection } from "@/components/ChartsSection";
import { HeaderBar } from "@/components/HeaderBar";
import { LoginPage } from "@/components/LoginPage";
import { PrivacyBanner } from "@/components/PrivacyBanner";
import { StatementModals } from "@/components/StatementModals";
import { TaxSimulatorSection } from "@/components/TaxSimulatorSection";
import { useTranslation } from "@/i18n/I18nContext";
import type {
  CompanyCatalogItem,
  FxRatesResponse,
  IngestResponse,
  UsStateCode
} from "@/types/fintech";

const US_STATES: { code: UsStateCode; name: string }[] = [
  { code: "DE", name: "Delaware (DE)" },
  { code: "WY", name: "Wyoming (WY)" },
  { code: "TX", name: "Texas (TX)" },
  { code: "CA", name: "California (CA)" },
  { code: "NY", name: "New York (NY)" }
];

export function App() {
  const { locale, t, formatUsd } = useTranslation();
  const [authChecked, setAuthChecked] = useState<boolean>(false);
  const [authUser, setAuthUser] = useState<string | null>(null);
  const [demoMode, setDemoMode] = useState<boolean>(false);
  const [fxRates, setFxRates] = useState<FxRatesResponse | null>(null);
  const [fxLoading, setFxLoading] = useState<boolean>(false);
  const [companies, setCompanies] = useState<CompanyCatalogItem[]>([]);
  const [selectedCompany, setSelectedCompany] = useState<string>("none");
  const [selectedState, setSelectedState] = useState<UsStateCode>("DE");
  const [activeCompanyName, setActiveCompanyName] = useState<string>("");
  const [activePeriod, setActivePeriod] = useState<string>("November 2026");
  const [ingestData, setIngestData] = useState<IngestResponse | null>(null);
  const [alertMessage, setAlertMessage] = useState<string>("");

  const notify = useCallback((msg: string) => {
    setAlertMessage(msg);
  }, []);

  useEffect(() => {
    let active = true;
    void fetch("/api/v1/auth/me")
      .then((res) => res.json())
      .then((json: { authenticated: boolean; username: string | null; demo_mode: boolean }) => {
        if (!active) return;
        setAuthUser(json.authenticated ? json.username : null);
        setDemoMode(Boolean(json.demo_mode));
      })
      .catch(() => {
        if (!active) return;
        setAuthUser(null);
      })
      .finally(() => {
        if (active) setAuthChecked(true);
      });
    return () => {
      active = false;
    };
  }, []);

  const fetchRates = useCallback(
    async (isManual: boolean) => {
      setFxLoading(true);
      try {
        const res = await fetch(`/api/v1/rates/fx?lang=${locale}`);
        const json = (await res.json()) as FxRatesResponse;
        setFxRates(json);
        if (isManual) {
          notify(
            json.status === "success"
              ? t("dashboard.header.ratesRefreshedToast")
              : t("dashboard.header.ratesUnavailableToast")
          );
        }
      } catch {
        setFxRates(null);
        if (isManual) notify(t("dashboard.header.ratesUnavailableToast"));
      } finally {
        setFxLoading(false);
      }
    },
    [locale, notify, t]
  );

  useEffect(() => {
    if (!authUser) return;
    void fetchRates(false);
  }, [authUser, fetchRates]);

  useEffect(() => {
    if (!authUser) return;
    void fetch(`/api/v1/datasets?lang=${locale}`)
      .then((res) => {
        if (res.status === 401) {
          setAuthUser(null);
          return null;
        }
        return res.json() as Promise<{ companies: CompanyCatalogItem[] }>;
      })
      .then((json) => {
        if (json?.companies) setCompanies(json.companies);
      })
      .catch(() => setCompanies([]));
  }, [authUser, locale]);

  const handleLogout = async () => {
    await fetch("/api/v1/auth/logout", { method: "POST" });
    setAuthUser(null);
    setSelectedCompany("none");
    setActiveCompanyName("");
    setIngestData(null);
    setAlertMessage("");
  };

  const loadDatasetForCompany = async (key: string, stateOverride?: UsStateCode) => {
    const matched = companies.find((c) => c.key === key);
    const targetState = stateOverride ?? matched?.default_state ?? selectedState;
    setSelectedState(targetState);

    const res = await fetch(`/api/v1/datasets/${key}?state=${targetState}&lang=${locale}`);
    if (res.status === 401) {
      setAuthUser(null);
      return;
    }
    const data = (await res.json()) as {
      company_name: string;
      period: string;
      state_code: UsStateCode;
      ingest: IngestResponse;
    };
    setActiveCompanyName(data.company_name);
    setActivePeriod(data.period);
    setIngestData(data.ingest);
  };

  const handleCompanySelect = async (key: string) => {
    setSelectedCompany(key);
    if (key === "none") {
      setIngestData(null);
      setActiveCompanyName("");
      notify(t("dashboard.toolbar.resetNotice"));
      return;
    }
    await loadDatasetForCompany(key);
  };

  const handleStateChange = async (nextState: UsStateCode) => {
    setSelectedState(nextState);
    if (selectedCompany !== "none" && selectedCompany !== "custom") {
      await loadDatasetForCompany(selectedCompany, nextState);
    }
  };

  const handleExternalIngest = (label: string, resp: IngestResponse) => {
    setSelectedCompany("custom");
    setActiveCompanyName(label);
    setActivePeriod(
      locale === "he" ? "נובמבר 2026" : locale === "ru" ? "Ноябрь 2026" : "November 2026"
    );
    setIngestData(resp);
  };

  if (!authChecked) {
    return (
      <div className="min-h-screen flex items-center justify-center p-6 text-xs opacity-75">
        {t("dashboard.auth.checkingSession")}
      </div>
    );
  }

  if (!authUser) {
    return (
      <LoginPage
        demoMode={demoMode}
        onSuccess={(user, isDemo) => {
          setAuthUser(user);
          setDemoMode(isDemo);
        }}
      />
    );
  }

  const summary = ingestData?.financial_summary ?? null;
  const optimalTaxValue = summary
    ? Math.min(
        Number(summary.tax_llc_schedule_c_usd),
        Number(summary.tax_scorp_1120s_usd),
        Number(summary.tax_ccorp_1120_usd)
      )
    : 0;
  const taxShieldValue = summary
    ? Math.max(
        Number(summary.tax_deduction_details.qbi_199a_deduction_usd),
        Number(summary.tax_deduction_details.scorp_fica_savings_usd)
      )
    : 0;

  return (
    <div className="min-h-screen p-4 md:p-8">
      <HeaderBar
        fxRates={fxRates}
        fxLoading={fxLoading}
        onRefreshRates={() => void fetchRates(true)}
        username={authUser}
        onLogout={() => void handleLogout()}
      />

      <main className="max-w-7xl mx-auto mt-6">
        <div className="themed-card rounded-2xl p-4 flex flex-col lg:flex-row justify-between items-start lg:items-center gap-4">
          <div className="flex flex-col sm:flex-row items-start sm:items-center gap-3 flex-wrap">
            <h1 id="main-heading" tabIndex={-1} className="text-lg font-bold">
              {t("app.title")}
            </h1>
            <div className="flex flex-col gap-1">
              <label htmlFor="companySelect" className="text-xs font-semibold opacity-80">
                {t("dashboard.toolbar.companySelectLabel")}
              </label>
              <select
                id="companySelect"
                value={selectedCompany}
                onChange={(e) => void handleCompanySelect(e.target.value)}
                className="themed-muted rounded-xl px-3 py-1.5 text-xs font-medium"
              >
                <option value="none">{t("dashboard.toolbar.noDataOption")}</option>
                {companies.map((c) => (
                  <option key={c.key} value={c.key}>
                    {c.label}
                  </option>
                ))}
              </select>
            </div>
            <div className="flex flex-col gap-1">
              <label htmlFor="toolbarStateSelect" className="text-xs font-semibold opacity-80">
                {t("dashboard.toolbar.stateSelectLabel")}
              </label>
              <select
                id="toolbarStateSelect"
                value={selectedState}
                onChange={(e) => void handleStateChange(e.target.value as UsStateCode)}
                className="themed-muted rounded-xl px-3 py-1.5 text-xs font-medium"
              >
                {US_STATES.map((st) => (
                  <option key={st.code} value={st.code}>
                    {st.name}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              {...({
                commandfor: "manualModal",
                command: "show-modal"
              } as Record<string, string>)}
              className="px-4 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-semibold cursor-pointer"
            >
              {t("dashboard.toolbar.manualUploadBtn")}
            </button>
            <button
              type="button"
              {...({
                commandfor: "apiModal",
                command: "show-modal"
              } as Record<string, string>)}
              className="px-4 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-semibold cursor-pointer"
            >
              {t("dashboard.toolbar.apiIntegrationBtn")}
            </button>
            <button
              type="button"
              onClick={() => void handleCompanySelect("none")}
              disabled={selectedCompany === "none"}
              className="px-3.5 py-2 rounded-xl themed-muted text-xs font-semibold cursor-pointer hover:opacity-80 disabled:opacity-45"
            >
              {t("dashboard.toolbar.resetBtn")}
            </button>
          </div>
        </div>

        <div aria-live="polite" className="mt-3 min-h-6 text-xs text-blue-500 font-medium">
          {alertMessage}
        </div>

        <div className="themed-muted rounded-xl px-4 py-2.5 mt-2 flex flex-wrap justify-between items-center gap-2 text-xs">
          <span>
            {t("dashboard.statusBar.activeCompany")}{" "}
            <strong>{activeCompanyName || t("dashboard.statusBar.waitingDataset")}</strong>
          </span>
          <span>
            {t("dashboard.statusBar.recordsProcessed")}{" "}
            <strong>{ingestData?.records_processed ?? 0}</strong>
          </span>
        </div>

        <section className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 mt-6">
          <article className="themed-card rounded-2xl p-4 border-blue-500/40">
            <div className="flex items-center justify-between gap-2">
              <h2 className="text-xs font-semibold opacity-75">{t("dashboard.kpi.grossRevenue")}</h2>
              <span aria-hidden="true" className="text-base">💳</span>
            </div>
            <p className="text-2xl font-bold font-mono mt-2">{formatUsd(summary?.gross_revenue_usd)}</p>
            <p className="text-xs text-emerald-500 font-medium mt-1">
              {summary && Number(summary.gross_revenue_usd) > 0
                ? t("dashboard.kpi.revenueConfirmed")
                : t("dashboard.kpi.awaitingData")}
            </p>
          </article>
          <article className="themed-card rounded-2xl p-4 border-rose-500/40">
            <div className="flex items-center justify-between gap-2">
              <h2 className="text-xs font-semibold opacity-75">{t("dashboard.kpi.opex")}</h2>
              <span aria-hidden="true" className="text-base">🧾</span>
            </div>
            <p className="text-2xl font-bold font-mono mt-2">{formatUsd(summary?.opex_usd)}</p>
            <p className="text-xs opacity-75 mt-1">
              {t("dashboard.kpi.expenseShare")}{" "}
              <strong className="text-amber-500">{summary?.expense_share_pct ?? "0.0"}%</strong>
            </p>
          </article>
          <article className="themed-card rounded-2xl p-4 border-amber-500/40">
            <div className="flex items-center justify-between gap-2">
              <h2 className="text-xs font-semibold opacity-75">{t("dashboard.kpi.taxDue")}</h2>
              <span aria-hidden="true" className="text-base">⚖️</span>
            </div>
            <p className="text-2xl font-bold font-mono text-amber-500 mt-2">
              {formatUsd(optimalTaxValue)}
            </p>
            <p className="text-xs opacity-75 mt-1">
              {t("dashboard.kpi.qbiDeduction")}{" "}
              <span className="text-emerald-500 font-semibold">
                {formatUsd(taxShieldValue)}
              </span>
            </p>
          </article>
          <article className="themed-card rounded-2xl p-4 border-emerald-500/40">
            <div className="flex items-center justify-between gap-2">
              <h2 className="text-xs font-semibold opacity-75">{t("dashboard.kpi.netProfit")}</h2>
              <span aria-hidden="true" className="text-base">💎</span>
            </div>
            <p className="text-2xl font-bold font-mono text-emerald-500 mt-2">
              {formatUsd(summary?.net_profit_usd)}
            </p>
            <p className="text-xs opacity-75 mt-1">
              {t("dashboard.kpi.netMargin")}{" "}
              <strong className="text-emerald-500">{summary?.net_margin_pct ?? "0.0"}%</strong>
            </p>
          </article>
        </section>

        <ChartsSection summary={summary} />
        <TaxSimulatorSection
          summary={summary}
          companyName={activeCompanyName || t("common.noData")}
          stateCode={selectedState}
          onStateChange={(st) => void handleStateChange(st)}
        />
        <AiAuditPanel
          companyName={activeCompanyName || t("common.noData")}
          period={activePeriod}
          summary={summary}
          anomalies={ingestData?.anomalies_detected ?? []}
          appliedRates={ingestData?.applied_fx_rates ?? null}
          onNotify={notify}
        />
        <AnomaliesTable
          anomalies={ingestData?.anomalies_detected ?? []}
          quarantined={ingestData?.dlq.quarantined_records ?? []}
        />
        <StatementModals
          stateCode={selectedState}
          onIngestComplete={handleExternalIngest}
          onNotify={notify}
        />
      </main>

      <PrivacyBanner onNotify={notify} />
    </div>
  );
}
