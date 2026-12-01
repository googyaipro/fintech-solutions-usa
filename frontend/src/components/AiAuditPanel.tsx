import { useEffect, useRef, useState } from "react";

import { useTranslation } from "@/i18n/I18nContext";
import type { AnomalyItem, FinancialSummary } from "@/types/fintech";
import { exportAnomaliesToExcel, exportAuditReportPdf } from "@/utils/exporters";
import { safeRenderMarkdown } from "@/utils/safeHtml";

interface AiAuditPanelProps {
  companyName: string;
  period: string;
  summary: FinancialSummary | null;
  anomalies: AnomalyItem[];
  appliedRates: Record<string, string | number> | null;
  onNotify: (msg: string) => void;
}

export function AiAuditPanel({
  companyName,
  period,
  summary,
  anomalies,
  appliedRates,
  onNotify
}: AiAuditPanelProps) {
  const { t, locale, formatUsd } = useTranslation();
  const [aiMarkdown, setAiMarkdown] = useState<string>("");
  const [statusLabel, setStatusLabel] = useState<string>("");
  const [isRunning, setIsRunning] = useState<boolean>(false);
  const [rawView, setRawView] = useState<boolean>(false);
  const reportContainerRef = useRef<HTMLDivElement>(null);

  const displayMarkdown = (() => {
    if (aiMarkdown) return aiMarkdown;
    if (!summary || Number(summary.gross_revenue_usd) <= 0) {
      return t("dashboard.aiAudit.noDataMarkdown");
    }
    return t("dashboard.aiAudit.readyPromptMarkdown", {
      company: companyName,
      revenue: formatUsd(summary.gross_revenue_usd),
      opex: formatUsd(summary.opex_usd),
      ebitda: formatUsd(summary.ebitda_usd),
      netProfit: formatUsd(summary.net_profit_usd),
      anomaliesCount: anomalies.length
    });
  })();

  useEffect(() => {
    setAiMarkdown("");
    setStatusLabel(
      summary && Number(summary.gross_revenue_usd) > 0
        ? t("dashboard.aiAudit.statusReady")
        : t("dashboard.aiAudit.statusWaiting")
    );
  }, [summary, companyName, t]);

  useEffect(() => {
    const el = reportContainerRef.current;
    if (!el || rawView) return;
    void safeRenderMarkdown(el, displayMarkdown);
  }, [displayMarkdown, rawView]);

  const handleRunAudit = async () => {
    if (!summary || Number(summary.gross_revenue_usd) <= 0) {
      onNotify(t("dashboard.aiAudit.requireDataToast"));
      return;
    }
    setIsRunning(true);
    setStatusLabel(t("dashboard.aiAudit.statusRunning"));
    const started = performance.now();

    try {
      const res = await fetch("/api/v1/ui/audit/ai", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          company_name: companyName,
          period,
          locale,
          financial_summary: summary,
          anomalies,
          applied_fx_rates: appliedRates
        })
      });
      const data = (await res.json()) as { status: string; ai_audit_report: string };
      setAiMarkdown(data.ai_audit_report);
      const elapsed = ((performance.now() - started) / 1000).toFixed(1);
      setStatusLabel(
        data.status === "success"
          ? t("dashboard.aiAudit.statusCompleted", { seconds: elapsed })
          : t("dashboard.aiAudit.statusUnavailable")
      );
    } catch (err) {
      setStatusLabel(t("dashboard.aiAudit.statusUnavailable"));
      onNotify(err instanceof Error ? err.message : t("errors.services.geminiFailed"));
    } finally {
      setIsRunning(false);
    }
  };

  const handleCopy = async () => {
    await navigator.clipboard.writeText(displayMarkdown);
    onNotify(t("dashboard.aiAudit.copiedToast"));
  };

  const handleDownloadMd = () => {
    const blob = new Blob([displayMarkdown], { type: "text/markdown;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = "fintech_cfo_audit.md";
    link.click();
    URL.revokeObjectURL(url);
  };

  const handleSendTelegram = async () => {
    if (!summary || Number(summary.gross_revenue_usd) <= 0) {
      onNotify(t("dashboard.aiAudit.requireDataToast"));
      return;
    }
    const res = await fetch("/api/v1/ui/reports/telegram", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        company_name: companyName,
        period,
        locale,
        financial_summary: summary,
        ai_audit_report: displayMarkdown
      })
    });
    const json = (await res.json()) as { status: string; message?: string };
    onNotify(
      json.status === "success"
        ? t("dashboard.aiAudit.telegramSentToast")
        : (json.message ?? t("errors.services.telegramMissingConfig"))
    );
  };

  return (
    <section className="themed-card rounded-2xl p-5 mt-6 flex flex-col gap-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <h2 className="text-base font-bold">{t("dashboard.aiAudit.title")}</h2>
          <span className="px-2.5 py-1 rounded-full text-xs themed-muted font-medium">
            {statusLabel}
          </span>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            disabled={isRunning}
            onClick={() => void handleRunAudit()}
            className="px-3.5 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-semibold cursor-pointer disabled:opacity-50"
          >
            {isRunning ? t("dashboard.aiAudit.statusRunning") : t("dashboard.aiAudit.runBtn")}
          </button>

          <button
            type="button"
            onClick={handleDownloadMd}
            className="px-3 py-2 rounded-xl themed-muted text-xs font-medium cursor-pointer"
          >
            {t("dashboard.aiAudit.exportMdBtn")}
          </button>

          <button
            type="button"
            onClick={() => void handleCopy()}
            className="px-3 py-2 rounded-xl themed-muted text-xs font-medium cursor-pointer"
          >
            {t("dashboard.aiAudit.copyBtn")}
          </button>

          <button
            type="button"
            onClick={() =>
              summary && void exportAuditReportPdf(companyName, period, summary, displayMarkdown, locale)
            }
            disabled={!summary}
            className="px-3 py-2 rounded-xl themed-muted text-xs font-medium cursor-pointer disabled:opacity-40"
          >
            {t("dashboard.aiAudit.exportPdfBtn")}
          </button>

          <button
            type="button"
            onClick={() =>
              summary && exportAnomaliesToExcel(companyName, period, summary, anomalies, locale)
            }
            disabled={!summary}
            className="px-3 py-2 rounded-xl themed-muted text-xs font-medium cursor-pointer disabled:opacity-40"
          >
            {t("dashboard.aiAudit.exportXlsxBtn")}
          </button>

          <button
            type="button"
            onClick={() => void handleSendTelegram()}
            className="px-3.5 py-2 rounded-xl bg-sky-600 hover:bg-sky-500 text-white text-xs font-semibold cursor-pointer"
          >
            {t("dashboard.aiAudit.sendTelegramBtn")}
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-3 text-xs">
        <div className="themed-muted rounded-xl p-3">
          <p className="font-semibold mb-1">{t("dashboard.aiAudit.anomaliesCardTitle")}</p>
          <p className="opacity-85">
            {summary ? `${anomalies.length}` : t("common.noData")}
          </p>
        </div>
        <div className="themed-muted rounded-xl p-3">
          <p className="font-semibold mb-1">{t("dashboard.aiAudit.taxCardTitle")}</p>
          <p className="opacity-85">
            {summary ? summary.recommended_regime : t("common.noData")}
          </p>
        </div>
        <div className="themed-muted rounded-xl p-3">
          <p className="font-semibold mb-1">{t("dashboard.aiAudit.runwayCardTitle")}</p>
          <p className="opacity-85">
            {summary ? `${summary.runway_months} mo` : t("common.noData")}
          </p>
        </div>
      </div>

      <div className="flex justify-end gap-2 text-xs">
        <button
          type="button"
          onClick={() => setRawView(false)}
          className={`px-2.5 py-1 rounded-lg cursor-pointer ${
            !rawView ? "bg-blue-600 text-white" : "themed-muted"
          }`}
        >
          {t("dashboard.aiAudit.viewFormatted")}
        </button>
        <button
          type="button"
          onClick={() => setRawView(true)}
          className={`px-2.5 py-1 rounded-lg cursor-pointer ${
            rawView ? "bg-blue-600 text-white" : "themed-muted"
          }`}
        >
          {t("dashboard.aiAudit.viewRaw")}
        </button>
      </div>

      {rawView ? (
        <pre className="themed-muted rounded-xl p-4 text-xs font-mono whitespace-pre-wrap overflow-x-auto">
          {displayMarkdown}
        </pre>
      ) : (
        <div ref={reportContainerRef} className="themed-muted rounded-xl p-4 markdown-body text-sm" />
      )}
    </section>
  );
}
