import type { CSSProperties } from "react";

import { useTranslation } from "@/i18n/I18nContext";
import type { AnomalyItem, DlqRecord } from "@/types/fintech";

interface AnomaliesTableProps {
  anomalies: AnomalyItem[];
  quarantined: DlqRecord[];
}

export function AnomaliesTable({ anomalies, quarantined }: AnomaliesTableProps) {
  const { t, formatUsd, formatDate } = useTranslation();

  const tableLabels = {
    "--label-2": `"${t("dashboard.table.colDate")}"`,
    "--label-3": `"${t("dashboard.table.colCategory")}"`,
    "--label-4": `"${t("dashboard.table.colAmount")}"`,
    "--label-5": `"${t("dashboard.table.colReason")}"`
  } as CSSProperties;

  const combinedRows = [
    ...anomalies.map((item) => ({
      key: `anom-${item.tx_id}`,
      id: item.tx_id,
      date: formatDate(item.date),
      category: item.category,
      amount: formatUsd(item.amount_usd),
      reason: item.reason
    })),
    ...quarantined.map((q) => ({
      key: `dlq-${q.tx_id}`,
      id: `DLQ: ${q.tx_id}`,
      date: formatDate(q.date),
      category: q.category,
      amount: String(q.amount ?? 0),
      reason: q.quarantine_reason
    }))
  ];

  return (
    <section className="mt-6">
      <div
        tabIndex={0}
        role="region"
        aria-labelledby="anomaly-table-caption"
        className="table-wrapper themed-card"
      >
        <table className="responsive-table" style={tableLabels}>
          <caption id="anomaly-table-caption">{t("dashboard.table.caption")}</caption>
          <thead>
            <tr>
              <th scope="col">{t("dashboard.table.colId")}</th>
              <th scope="col">{t("dashboard.table.colDate")}</th>
              <th scope="col">{t("dashboard.table.colCategory")}</th>
              <th scope="col">{t("dashboard.table.colAmount")}</th>
              <th scope="col">{t("dashboard.table.colReason")}</th>
            </tr>
          </thead>
          <tbody>
            {combinedRows.length === 0 ? (
              <tr>
                <td colSpan={5} className="text-center opacity-75">
                  {t("dashboard.table.emptyState")}
                </td>
              </tr>
            ) : (
              combinedRows.map((row) => (
                <tr key={row.key}>
                  <th scope="row" className="font-mono text-xs">
                    {row.id}
                  </th>
                  <td>{row.date}</td>
                  <td>{row.category}</td>
                  <td className="font-mono">{row.amount}</td>
                  <td className="text-rose-500 font-medium">{row.reason}</td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </section>
  );
}
