import Chart from "chart.js/auto";
import { useEffect, useRef } from "react";

import { useTranslation } from "@/i18n/I18nContext";
import type { FinancialSummary } from "@/types/fintech";

interface ChartsSectionProps {
  summary: FinancialSummary | null;
}

export function ChartsSection({ summary }: ChartsSectionProps) {
  const { t, locale } = useTranslation();
  const pnlCanvasRef = useRef<HTMLCanvasElement>(null);
  const catCanvasRef = useRef<HTMLCanvasElement>(null);

  useEffect(() => {
    const canvas = pnlCanvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    const chart = new Chart(ctx, {
      type: "bar",
      data: {
        labels: [
          t("dashboard.charts.barRevenue"),
          t("dashboard.charts.barOpex"),
          t("dashboard.charts.barEbitda"),
          t("dashboard.charts.barNetProfit")
        ],
        datasets: [
          {
            data: [
              Number(summary?.gross_revenue_usd ?? 0),
              Number(summary?.opex_usd ?? 0),
              Number(summary?.ebitda_usd ?? 0),
              Number(summary?.net_profit_usd ?? 0)
            ],
            backgroundColor: ["#3b82f6", "#f43f5e", "#eab308", "#10b981"],
            borderRadius: 8
          }
        ]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: { legend: { display: false } }
      }
    });

    return () => chart.destroy();
  }, [summary, locale, t]);

  useEffect(() => {
    const canvas = catCanvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    const entries = Object.entries(summary?.category_breakdown ?? {});
    const labels = entries.length > 0 ? entries.map(([cat]) => cat) : [t("common.noData")];
    const data = entries.length > 0 ? entries.map(([, val]) => Number(val)) : [0];

    const chart = new Chart(ctx, {
      type: "doughnut",
      data: {
        labels,
        datasets: [
          {
            data,
            backgroundColor: [
              "#3b82f6",
              "#ec4899",
              "#8b5cf6",
              "#f97316",
              "#14b8a6",
              "#eab308",
              "#6366f1"
            ],
            borderWidth: 0
          }
        ]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: { position: "bottom" }
        }
      }
    });

    return () => chart.destroy();
  }, [summary, locale, t]);

  return (
    <section className="grid grid-cols-1 lg:grid-cols-2 gap-6 mt-6">
      <figure className="themed-card rounded-2xl p-5">
        <figcaption className="text-sm font-bold mb-3">
          {t("dashboard.charts.pnlTitle")}
        </figcaption>
        <div className="h-64">
          <canvas ref={pnlCanvasRef} />
        </div>
      </figure>

      <figure className="themed-card rounded-2xl p-5">
        <figcaption className="text-sm font-bold mb-3">
          {t("dashboard.charts.categoriesTitle")}
        </figcaption>
        <div className="h-64">
          <canvas ref={catCanvasRef} />
        </div>
      </figure>
    </section>
  );
}
