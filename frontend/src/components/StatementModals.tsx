import { useState } from "react";
import type { ChangeEvent } from "react";

import { NativeDialog } from "@/components/NativeDialog";
import { useTranslation } from "@/i18n/I18nContext";
import type { IngestResponse, UsStateCode } from "@/types/fintech";

interface StatementModalsProps {
  stateCode: UsStateCode;
  onIngestComplete: (companyLabel: string, resp: IngestResponse) => void;
  onNotify: (msg: string) => void;
}

export function StatementModals({
  stateCode,
  onIngestComplete,
  onNotify
}: StatementModalsProps) {
  const { t, locale } = useTranslation();
  const [apiKeyInput, setApiKeyInput] = useState<string>("");
  const [apiResponseText, setApiResponseText] = useState<string>("");
  const [uploading, setUploading] = useState<boolean>(false);

  const origin = typeof window !== "undefined" ? window.location.origin : "http://localhost:8000";
  const curlSnippet = [
    `curl -X POST "${origin}/api/v1/transactions/ingest?state=${stateCode}" \\`,
    `  -H "Content-Type: application/json" \\`,
    `  -H "X-FinTech-API-Key: <YOUR_FINTECH_API_KEY>" \\`,
    `  -d '[{"tx_id":"TX-USA-001","date":"2026-12-01","type":"INCOME","amount":85000,"currency":"USD","category":"B2B Revenue"}]'`
  ].join("\n");

  const MAX_UPLOAD_BYTES = 5 * 1024 * 1024;

  const handleFileChange = async (e: ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;

    const lower = file.name.toLowerCase();
    const isAllowed =
      lower.endsWith(".ofx") ||
      lower.endsWith(".qfx") ||
      lower.endsWith(".qbo") ||
      lower.endsWith(".csv") ||
      lower.endsWith(".json");
    if (!isAllowed) {
      onNotify(t("errors.batch.invalidFileType"));
      e.target.value = "";
      return;
    }
    if (file.size > MAX_UPLOAD_BYTES) {
      onNotify(t("errors.batch.fileTooLarge", { maxMb: 5 }));
      e.target.value = "";
      return;
    }

    setUploading(true);
    try {
      const formData = new FormData();
      formData.append("file", file);
      const res = await fetch(`/api/v1/ui/upload?state=${stateCode}&lang=${locale}`, {
        method: "POST",
        body: formData
      });
      const json = (await res.json()) as IngestResponse & { detail?: string };
      if (!res.ok) {
        onNotify(json.detail ?? t("errors.batch.malformedFile"));
        return;
      }
      onIngestComplete(file.name, json);
      (document.getElementById("manualModal") as HTMLDialogElement | null)?.close();
    } catch (err) {
      onNotify(err instanceof Error ? err.message : t("errors.batch.empty"));
    } finally {
      setUploading(false);
      e.target.value = "";
    }
  };

  const handleLiveApiTest = async () => {
    try {
      const payload = [
        {
          tx_id: `TX-USA-LIVE-${Date.now()}`,
          date: "2026-12-01",
          type: "INCOME",
          amount: 85000,
          currency: "USD",
          category: "B2B Revenue",
          counterparty: "US API Partner Inc",
          description: "Live USD API test transaction"
        }
      ];
      const res = await fetch(`/api/v1/transactions/ingest?state=${stateCode}&lang=${locale}`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "X-FinTech-API-Key": apiKeyInput
        },
        body: JSON.stringify(payload)
      });
      const json = (await res.json()) as IngestResponse & { detail?: string };
      setApiResponseText(JSON.stringify(json, null, 2));
      if (res.ok) {
        onIngestComplete("API Live Client", json);
      } else {
        onNotify(json.detail ?? t("navErrors.unauthorized"));
      }
    } catch (err) {
      onNotify(err instanceof Error ? err.message : t("errors.batch.empty"));
    }
  };

  return (
    <>
      <NativeDialog
        id="manualModal"
        title={t("dashboard.modals.manualTitle")}
        closeLabel={t("common.close")}
      >
        <p className="text-xs opacity-75 mb-4">{t("dashboard.modals.manualSubtitle")}</p>
        <div className="themed-muted rounded-xl p-6 text-center border-dashed">
          <label htmlFor="statementFileInput" className="block text-sm font-semibold mb-1">
            {t("dashboard.modals.dropzoneTitle")}
          </label>
          <p className="text-xs opacity-75 mb-4">{t("dashboard.modals.dropzoneFormats")}</p>
          <input
            id="statementFileInput"
            type="file"
            accept=".ofx,.qfx,.qbo,.csv,.json"
            disabled={uploading}
            onChange={(e) => void handleFileChange(e)}
            className="text-xs file:mr-3 file:py-2 file:px-4 file:rounded-lg file:border-0 file:bg-emerald-600 file:text-white file:font-semibold file:cursor-pointer"
          />
        </div>
      </NativeDialog>

      <NativeDialog
        id="apiModal"
        title={t("dashboard.modals.apiTitle")}
        closeLabel={t("common.close")}
      >
        <p className="text-xs opacity-75 mb-3">{t("dashboard.modals.apiSubtitle")}</p>
        <div className="flex justify-between items-center text-xs mb-1">
          <span>{t("dashboard.modals.curlHint")}</span>
          <button
            type="button"
            onClick={() => {
              void navigator.clipboard.writeText(curlSnippet);
              onNotify(t("dashboard.modals.curlCopiedToast"));
            }}
            className="text-blue-500 font-semibold cursor-pointer"
          >
            {t("dashboard.modals.copyCurlBtn")}
          </button>
        </div>
        <pre className="themed-muted rounded-xl p-3 text-xs font-mono overflow-x-auto mb-4">
          {curlSnippet}
        </pre>

        <div className="flex flex-col gap-2 mb-3">
          <label htmlFor="apiKeyInput" className="text-xs font-semibold">
            X-FinTech-API-Key
          </label>
          <input
            id="apiKeyInput"
            type="password"
            value={apiKeyInput}
            onChange={(e) => setApiKeyInput(e.target.value)}
            placeholder="Enter X-FinTech-API-Key"
            autoComplete="off"
            className="px-3 py-2 rounded-lg themed-muted text-xs"
          />
          <button
            type="button"
            onClick={() => void handleLiveApiTest()}
            className="px-4 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-semibold cursor-pointer"
          >
            {t("dashboard.modals.runLiveTestBtn")}
          </button>
        </div>

        {apiResponseText && (
          <div>
            <p className="text-xs font-semibold mb-1">{t("dashboard.modals.apiResponseLabel")}</p>
            <pre className="themed-muted rounded-xl p-3 text-xs font-mono max-h-48 overflow-auto">
              {apiResponseText}
            </pre>
          </div>
        )}
      </NativeDialog>
    </>
  );
}
