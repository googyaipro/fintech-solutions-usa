import { useEffect, useState } from "react";

import { useTranslation } from "@/i18n/I18nContext";

interface NavigatorWithGpc extends Navigator {
  globalPrivacyControl?: boolean;
}

export function PrivacyBanner({ onNotify }: { onNotify: (msg: string) => void }) {
  const { t } = useTranslation();
  const [visible, setVisible] = useState<boolean>(() => {
    try {
      return localStorage.getItem("fintech-consent-choice") === null;
    } catch {
      return true;
    }
  });
  const gpcDetected = Boolean((navigator as NavigatorWithGpc).globalPrivacyControl);

  useEffect(() => {
    if (gpcDetected && visible) {
      void fetch("/api/v1/privacy/consent", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ subject_id: "browser-session", analytics_opt_in: false })
      });
    }
  }, [gpcDetected, visible]);

  const submitConsent = async (optIn: boolean) => {
    const effective = gpcDetected ? false : optIn;
    await fetch("/api/v1/privacy/consent", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ subject_id: "browser-session", analytics_opt_in: effective })
    });
    try {
      localStorage.setItem("fintech-consent-choice", effective ? "accepted" : "rejected");
    } catch {
      // Ignore blocked storage.
    }
    setVisible(false);
  };

  const handleDsarExport = async () => {
    const res = await fetch("/api/v1/privacy/export");
    if (!res.ok) return;
    const data = await res.json();
    const blob = new Blob([JSON.stringify(data, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = "fintech_dsar_export.json";
    link.click();
    URL.revokeObjectURL(url);
  };

  const handleDsarErase = async () => {
    const res = await fetch("/api/v1/privacy/me?subject_id=browser-session", {
      method: "DELETE"
    });
    if (!res.ok) return;
    onNotify(t("dashboard.privacy.dsarForgetBtn"));
  };

  return (
    <footer className="max-w-7xl mx-auto mt-10 pt-6 border-t border-[var(--border-subtle)] flex flex-col gap-4 text-xs">
      {visible && (
        <aside className="themed-card rounded-xl p-4 flex flex-col md:flex-row justify-between items-start md:items-center gap-4">
          <div>
            <p className="font-bold">{t("dashboard.privacy.bannerTitle")}</p>
            <p className="opacity-80 mt-0.5">{t("dashboard.privacy.bannerBody")}</p>
            {gpcDetected && (
              <p className="text-emerald-500 font-semibold mt-1">
                {t("dashboard.privacy.gpcDetected")}
              </p>
            )}
          </div>
          <div className="flex flex-wrap gap-2 shrink-0">
            <button
              type="button"
              onClick={() => void submitConsent(false)}
              className="px-3 py-1.5 rounded-lg themed-muted font-semibold cursor-pointer"
            >
              {t("dashboard.privacy.rejectOptional")}
            </button>
            <button
              type="button"
              onClick={() => void submitConsent(true)}
              className="px-3 py-1.5 rounded-lg bg-blue-600 text-white font-semibold cursor-pointer"
            >
              {t("dashboard.privacy.acceptOptional")}
            </button>
          </div>
        </aside>
      )}

      <div className="flex flex-wrap items-center justify-between gap-3 opacity-80">
        <span>
          {t("app.title")} · {t("app.versionLabel")} 0.1.0
        </span>
        <div className="flex items-center gap-3">
          <button
            type="button"
            onClick={() => void handleDsarExport()}
            className="underline cursor-pointer"
          >
            {t("dashboard.privacy.dsarExportBtn")}
          </button>
          <button
            type="button"
            onClick={() => void handleDsarErase()}
            className="underline text-rose-500 cursor-pointer"
          >
            {t("dashboard.privacy.dsarForgetBtn")}
          </button>
        </div>
      </div>
    </footer>
  );
}
