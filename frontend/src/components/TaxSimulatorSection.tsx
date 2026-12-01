import { useEffect, useState } from "react";

import { useTranslation } from "@/i18n/I18nContext";
import type { FinancialSummary, UsStateCode } from "@/types/fintech";

interface TaxSimulatorSectionProps {
  summary: FinancialSummary | null;
  companyName: string;
  stateCode: UsStateCode;
  onStateChange: (nextState: UsStateCode) => void;
}

type UsEntityMode = "llc" | "scorp" | "ccorp";

const STATE_TAX_CONFIG: Record<UsStateCode, { corp: number; personal: number; label: string }> = {
  DE: { corp: 0.087, personal: 0.066, label: "Delaware (DE)" },
  WY: { corp: 0.0, personal: 0.0, label: "Wyoming (WY)" },
  TX: { corp: 0.0, personal: 0.0, label: "Texas (TX)" },
  CA: { corp: 0.0884, personal: 0.093, label: "California (CA)" },
  NY: { corp: 0.065, personal: 0.0685, label: "New York (NY)" }
};

const SS_MONTHLY_CAP = 14675;

export function TaxSimulatorSection({
  summary,
  companyName,
  stateCode,
  onStateChange
}: TaxSimulatorSectionProps) {
  const { t, formatUsd } = useTranslation();

  const revenue = Number(summary?.gross_revenue_usd ?? 0);
  const actualOpex = Number(summary?.opex_usd ?? 0);
  const hasData = summary !== null && revenue > 0;
  const rawSharePct =
    revenue > 0
      ? Number(summary?.expense_share_pct ?? (actualOpex / revenue) * 100)
      : 42;
  const actualShare = Math.min(90, Math.max(10, Math.round(rawSharePct)));

  const [simSharePct, setSimSharePct] = useState<number>(actualShare);
  const [scorpSalaryPct, setScorpSalaryPct] = useState<number>(40);

  useEffect(() => {
    setSimSharePct(actualShare);
    setScorpSalaryPct(40);
  }, [summary, actualShare]);

  const isAtActual =
    hasData &&
    simSharePct === actualShare &&
    scorpSalaryPct === 40 &&
    summary?.tax_deduction_details.state_code === stateCode;

  const simOpex = simSharePct === actualShare && hasData ? actualOpex : revenue * (simSharePct / 100);
  const profit = Math.max(0, revenue - simOpex);
  const stateRates = STATE_TAX_CONFIG[stateCode];

  // 1. LLC (Schedule C)
  const seBase = profit * 0.9235;
  const seTax = Math.min(seBase, SS_MONTHLY_CAP) * 0.124 + seBase * 0.029;
  const seHalf = seTax * 0.5;
  const qbiBaseLlc = Math.max(0, profit - seHalf);
  const qbiLlc = qbiBaseLlc * 0.2;
  const computedLlcTax =
    seTax + Math.max(0, qbiBaseLlc - qbiLlc) * 0.24 + qbiBaseLlc * stateRates.personal;

  // 2. S-Corp (Form 1120-S)
  const salary = profit * (scorpSalaryPct / 100);
  const distributions = Math.max(0, profit - salary);
  const scorpFica = Math.min(salary, SS_MONTHLY_CAP) * 0.124 + salary * 0.029;
  const qbiScorp = distributions * 0.2;
  const computedScorpTax =
    scorpFica + Math.max(0, profit - qbiScorp) * 0.24 + profit * stateRates.personal;
  const ficaSavings = Math.max(0, seTax - scorpFica);

  // 3. C-Corp (Form 1120)
  const computedCcorpTax = profit * (0.21 + stateRates.corp);

  const simLlcTax = isAtActual ? Number(summary.tax_llc_schedule_c_usd) : computedLlcTax;
  const simScorpTax = isAtActual ? Number(summary.tax_scorp_1120s_usd) : computedScorpTax;
  const simCcorpTax = isAtActual ? Number(summary.tax_ccorp_1120_usd) : computedCcorpTax;

  const minTax = Math.min(simLlcTax, simScorpTax, simCcorpTax);
  const maxTax = Math.max(simLlcTax, simScorpTax, simCcorpTax);
  const savings = isAtActual ? Number(summary.tax_savings_optimal_usd) : Math.max(0, maxTax - minTax);

  const optimalMode: UsEntityMode | "parity" =
    !hasData || savings < 1
      ? "parity"
      : simLlcTax === minTax
        ? "llc"
        : simScorpTax === minTax
          ? "scorp"
          : "ccorp";

  const optimalRegimeLabel =
    optimalMode === "scorp"
      ? t("tax.scorpName")
      : optimalMode === "ccorp"
        ? t("tax.ccorpName")
        : t("tax.llcName");

  const quarterlyEstimate = minTax * 3;
  const opexProgress = ((simSharePct - 10) / 80) * 100;
  const salaryProgress = ((scorpSalaryPct - 25) / 45) * 100;

  const nexus = summary?.nexus_compliance;
  const utilPct = Math.min(100, Math.max(0, Number(nexus?.utilization_pct ?? 0)));

  const riskBadgeClass =
    nexus?.risk_level === "CRITICAL"
      ? "bg-rose-500/15 text-rose-500 border-rose-500/40"
      : nexus?.risk_level === "WARNING"
        ? "bg-amber-500/15 text-amber-500 border-amber-500/40"
        : "bg-emerald-500/15 text-emerald-500 border-emerald-500/40";

  const riskProgressAccent =
    nexus?.risk_level === "CRITICAL"
      ? "accent-rose-500"
      : nexus?.risk_level === "WARNING"
        ? "accent-amber-500"
        : "accent-emerald-500";

  const riskBadgeText =
    nexus?.risk_level === "CRITICAL"
      ? t("dashboard.nexus.badgeCritical")
      : nexus?.risk_level === "WARNING"
        ? t("dashboard.nexus.badgeWarning")
        : t("dashboard.nexus.badgeSafe");

  const amountColor = (mode: UsEntityMode) =>
    !hasData ? "" : optimalMode === mode ? "text-emerald-500" : "opacity-90";

  return (
    <section className="flex flex-col gap-6 mt-6">
      <div className="themed-card rounded-2xl p-5 flex flex-col gap-5">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div>
            <h2 className="text-base font-bold">{t("dashboard.simulator.title")}</h2>
            <p className="text-xs opacity-75 mt-1">{t("dashboard.simulator.subtitle")}</p>
          </div>

          <div className="flex items-center gap-2">
            <label htmlFor="simStateSelect" className="text-xs font-semibold opacity-80">
              {t("dashboard.simulator.stateLabel")}
            </label>
            <select
              id="simStateSelect"
              value={stateCode}
              onChange={(e) => onStateChange(e.target.value as UsStateCode)}
              className="themed-muted rounded-xl px-3 py-1.5 text-xs font-semibold"
            >
              {(Object.keys(STATE_TAX_CONFIG) as UsStateCode[]).map((code) => (
                <option key={code} value={code}>
                  {STATE_TAX_CONFIG[code].label}
                </option>
              ))}
            </select>
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-4">
          <article
            className={`rounded-xl p-4 flex flex-col justify-between gap-2 border transition-colors ${
              optimalMode === "llc"
                ? "border-emerald-500 bg-emerald-500/10 ring-1 ring-emerald-500/30"
                : "themed-muted"
            }`}
          >
            <div className="flex items-center justify-between gap-2">
              <span className="text-xs font-semibold opacity-85">
                {t("dashboard.simulator.llcLabel")}
              </span>
              {optimalMode === "llc" && (
                <span className="px-2 py-0.5 rounded-md bg-emerald-600 text-white text-[10px] font-bold">
                  {t("dashboard.simulator.activeBadge")}
                </span>
              )}
            </div>
            <p className={`text-2xl font-bold font-mono ${amountColor("llc")}`}>
              {formatUsd(simLlcTax)}
            </p>
            <p className="text-[11px] opacity-75">{t("dashboard.simulator.llcDesc")}</p>
          </article>

          <article
            className={`rounded-xl p-4 flex flex-col justify-between gap-2 border transition-colors ${
              optimalMode === "scorp"
                ? "border-emerald-500 bg-emerald-500/10 ring-1 ring-emerald-500/30"
                : "themed-muted"
            }`}
          >
            <div className="flex items-center justify-between gap-2">
              <span className="text-xs font-semibold opacity-85">
                {t("dashboard.simulator.scorpLabel")}
              </span>
              {optimalMode === "scorp" && (
                <span className="px-2 py-0.5 rounded-md bg-emerald-600 text-white text-[10px] font-bold">
                  {t("dashboard.simulator.activeBadge")}
                </span>
              )}
            </div>
            <p className={`text-2xl font-bold font-mono ${amountColor("scorp")}`}>
              {formatUsd(simScorpTax)}
            </p>
            <p className="text-[11px] opacity-75">{t("dashboard.simulator.scorpDesc")}</p>
          </article>

          <article
            className={`rounded-xl p-4 flex flex-col justify-between gap-2 border transition-colors ${
              optimalMode === "ccorp"
                ? "border-emerald-500 bg-emerald-500/10 ring-1 ring-emerald-500/30"
                : "themed-muted"
            }`}
          >
            <div className="flex items-center justify-between gap-2">
              <span className="text-xs font-semibold opacity-85">
                {t("dashboard.simulator.ccorpLabel")}
              </span>
              {optimalMode === "ccorp" && (
                <span className="px-2 py-0.5 rounded-md bg-emerald-600 text-white text-[10px] font-bold">
                  {t("dashboard.simulator.activeBadge")}
                </span>
              )}
            </div>
            <p className={`text-2xl font-bold font-mono ${amountColor("ccorp")}`}>
              {formatUsd(simCcorpTax)}
            </p>
            <p className="text-[11px] opacity-75">
              {t("dashboard.simulator.ccorpDesc", {
                state: stateCode,
                rate: (stateRates.corp * 100).toFixed(1)
              })}
            </p>
          </article>

          <article className="themed-muted rounded-xl p-4 flex flex-col justify-between gap-2">
            <span className="text-xs font-semibold opacity-85">
              {t("dashboard.simulator.savingsCardTitle")}
            </span>
            <p className="text-2xl font-bold font-mono text-amber-500">
              {formatUsd(savings)}
            </p>
            <div className="mt-1">
              <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg bg-emerald-500/15 text-emerald-500 border border-emerald-500/30 text-[11px] font-semibold">
                {optimalMode === "llc"
                  ? `✅ ${t("dashboard.simulator.recommendedLlc", { amount: formatUsd(savings) })}`
                  : optimalMode === "scorp"
                    ? `✅ ${t("dashboard.simulator.recommendedScorp", { amount: formatUsd(savings) })}`
                    : optimalMode === "ccorp"
                      ? `✅ ${t("dashboard.simulator.recommendedCcorp", { amount: formatUsd(savings) })}`
                      : `⚖️ ${t("dashboard.simulator.parityBadge")}`}
              </span>
            </div>
          </article>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
          <div className="themed-muted rounded-xl p-4 flex flex-col gap-3">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
              <div>
                <label htmlFor="opexShareSlider" className="text-xs font-bold block">
                  {t("dashboard.simulator.opexSliderTitle")}
                </label>
                <p className="text-[11px] opacity-75 mt-0.5">
                  {t("dashboard.simulator.opexSliderSubtitle")}
                </p>
              </div>
              <span className="px-3 py-1 rounded-lg themed-card text-xs font-semibold shrink-0">
                {t("dashboard.simulator.simulatedShareLabel")}{" "}
                <strong className="text-amber-500 font-mono">{simSharePct}%</strong>
              </span>
            </div>

            <input
              id="opexShareSlider"
              type="range"
              min={10}
              max={90}
              step={1}
              value={simSharePct}
              style={{ "--progress": `${opexProgress}%` } as React.CSSProperties}
              onChange={(e) => setSimSharePct(Number(e.target.value))}
              className="w-full accent-amber-500 cursor-pointer"
            />

            <div className="flex flex-wrap items-center justify-between gap-2 text-[11px]">
              <span className="font-medium text-emerald-500">{t("dashboard.simulator.tick10")}</span>
              <span className="px-2 py-0.5 rounded bg-amber-500/15 text-amber-500 border border-amber-500/30 font-semibold">
                {t("dashboard.simulator.tick50")}
              </span>
              <span className="font-medium text-rose-500">{t("dashboard.simulator.tick90")}</span>
            </div>
          </div>

          <div className="themed-muted rounded-xl p-4 flex flex-col gap-3">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
              <div>
                <label htmlFor="scorpSalarySlider" className="text-xs font-bold block">
                  {t("dashboard.simulator.salarySliderTitle")}
                </label>
                <p className="text-[11px] opacity-75 mt-0.5">
                  {t("dashboard.simulator.salarySliderSubtitle")}
                </p>
              </div>
              <span className="px-3 py-1 rounded-lg themed-card text-xs font-semibold shrink-0">
                {t("dashboard.simulator.simulatedSalaryLabel")}{" "}
                <strong className="text-blue-500 font-mono">{scorpSalaryPct}%</strong>
              </span>
            </div>

            <input
              id="scorpSalarySlider"
              type="range"
              min={25}
              max={70}
              step={1}
              value={scorpSalaryPct}
              style={{ "--progress": `${salaryProgress}%` } as React.CSSProperties}
              onChange={(e) => setScorpSalaryPct(Number(e.target.value))}
              className="w-full accent-blue-500 cursor-pointer"
            />

            <div className="flex flex-wrap items-center justify-between gap-2 text-[11px]">
              <span className="font-medium text-emerald-500">
                {t("dashboard.simulator.salaryTick25")}
              </span>
              <span className="px-2 py-0.5 rounded bg-blue-500/15 text-blue-500 border border-blue-500/30 font-semibold">
                {t("dashboard.simulator.salaryTick40")}
              </span>
              <span className="font-medium opacity-75">
                {t("dashboard.simulator.salaryTick70")}
              </span>
            </div>
          </div>
        </div>

        <div className="themed-muted rounded-xl p-4 flex flex-col lg:flex-row lg:items-center justify-between gap-4">
          <div className="flex items-start gap-3">
            <span
              aria-hidden="true"
              className="w-9 h-9 rounded-xl bg-emerald-500/15 text-emerald-500 border border-emerald-500/30 flex items-center justify-center shrink-0 text-base"
            >
              {isAtActual ? "✓" : "🔄"}
            </span>
            <div className="text-xs">
              <p className="font-bold">
                {isAtActual
                  ? t("dashboard.simulator.verdictActualTitle", {
                      company: companyName,
                      state: stateCode,
                      share: actualShare
                    })
                  : t("dashboard.simulator.verdictSimTitle", {
                      company: companyName,
                      state: stateCode,
                      share: simSharePct,
                      actual: actualShare
                    })}
              </p>
              <p className="opacity-80 mt-0.5">
                {!hasData
                  ? t("dashboard.kpi.awaitingData")
                  : t("dashboard.simulator.verdictSummary", {
                      regime: optimalRegimeLabel,
                      quarterly: formatUsd(quarterlyEstimate),
                      fica: formatUsd(ficaSavings)
                    })}
              </p>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-4 text-xs shrink-0">
            <div>
              <p className="opacity-70">{t("dashboard.simulator.simulatedOpex")}</p>
              <p className="font-bold font-mono mt-0.5">{formatUsd(simOpex)}</p>
            </div>
            <div>
              <p className="opacity-70">{t("dashboard.simulator.quarterlyLabel")}</p>
              <p className="font-bold font-mono mt-0.5 text-emerald-500">
                {formatUsd(quarterlyEstimate)}
              </p>
            </div>
            <button
              type="button"
              disabled={!hasData || isAtActual}
              onClick={() => {
                setSimSharePct(actualShare);
                setScorpSalaryPct(40);
              }}
              className="px-3 py-1.5 rounded-lg themed-card text-xs font-semibold cursor-pointer hover:opacity-80 disabled:opacity-45"
            >
              {t("dashboard.simulator.resetSliderBtn")}
            </button>
          </div>
        </div>

        <div className="themed-muted rounded-xl p-4 flex flex-col gap-3">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
            <div>
              <div className="flex flex-wrap items-center gap-2">
                <h3 className="text-sm font-bold">{t("dashboard.nexus.title")}</h3>
                <span className="px-2 py-0.5 rounded-md bg-indigo-500/15 text-indigo-400 border border-indigo-500/30 text-[11px] font-semibold">
                  {t("dashboard.nexus.capPill")}
                </span>
              </div>
              <p className="text-[11px] opacity-75 mt-0.5">{t("dashboard.nexus.subtitle")}</p>
            </div>
            <span
              className={`px-3 py-1 rounded-full text-xs font-bold border self-start sm:self-auto ${riskBadgeClass}`}
            >
              {riskBadgeText}
            </span>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-3 text-xs">
            <div className="themed-card rounded-xl p-3">
              <p className="opacity-75">{t("dashboard.nexus.projectedAnnual")}</p>
              <p className="text-base font-bold font-mono mt-1">
                {formatUsd(nexus?.projected_annual_usd)}
              </p>
            </div>
            <div className="themed-card rounded-xl p-3">
              <p className="opacity-75">{t("dashboard.nexus.utilization")}</p>
              <p className="text-base font-bold font-mono text-indigo-400 mt-1">
                {nexus?.utilization_pct ?? "0.0"}%
              </p>
            </div>
            <div className="themed-card rounded-xl p-3">
              <p className="opacity-75">{t("dashboard.nexus.estimatedSalesTax")}</p>
              <p className="text-base font-bold font-mono text-amber-500 mt-1">
                {formatUsd(nexus?.estimated_sales_tax_monthly_usd)}
                {t("dashboard.nexus.monthlySuffix")} (
                {formatUsd(nexus?.estimated_sales_tax_annual_usd)}
                {t("dashboard.nexus.annualSuffix")})
              </p>
            </div>
          </div>

          <div className="flex flex-col gap-2">
            <progress
              value={utilPct}
              max={100}
              aria-label={t("dashboard.nexus.utilization")}
              className={`w-full h-2.5 ${riskProgressAccent}`}
            />
            <p className="text-xs opacity-85">
              {nexus?.recommendation ?? t("dashboard.kpi.awaitingData")}
            </p>
          </div>
        </div>
      </div>
    </section>
  );
}
