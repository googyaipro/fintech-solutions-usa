import brandLogo from "@/assets/logo-fintech-usa.png";
import { ThemePreferenceControl } from "@/components/ThemePreferenceControl";
import { useTranslation } from "@/i18n/I18nContext";
import type { FxRatesResponse } from "@/types/fintech";

interface HeaderBarProps {
  fxRates: FxRatesResponse | null;
  fxLoading: boolean;
  onRefreshRates: () => void;
  username?: string | null;
  onLogout?: () => void;
}

export function HeaderBar({
  fxRates,
  fxLoading,
  onRefreshRates,
  username,
  onLogout
}: HeaderBarProps) {
  const { locale, setLocale, t } = useTranslation();

  const renderRatesTicker = () => {
    if (fxLoading && !fxRates) {
      return (
        <span className="text-xs opacity-75">
          {t("dashboard.header.fxLoading")}
        </span>
      );
    }

    if (!fxRates || fxRates.status === "unavailable" || !fxRates.rates) {
      return (
        <div className="flex flex-wrap items-center gap-2 text-xs text-amber-500 font-medium">
          <span>{t("dashboard.header.fxUnavailable")}</span>
          <button
            type="button"
            onClick={onRefreshRates}
            className="px-2.5 py-1 rounded-lg border border-amber-500/40 bg-amber-500/15 hover:bg-amber-500/25 cursor-pointer"
          >
            {t("common.refresh")}
          </button>
        </div>
      );
    }

    const r = fxRates.rates;
    return (
      <div className="flex flex-wrap items-center gap-2 text-xs font-mono">
        <span className="font-sans opacity-75">{t("dashboard.header.fxRatesLabel")}</span>
        <span className="px-2 py-0.5 rounded themed-muted">
          EUR ${Number(r.EUR ?? 0).toFixed(3)}
        </span>
        <span className="px-2 py-0.5 rounded themed-muted">
          GBP ${Number(r.GBP ?? 0).toFixed(3)}
        </span>
        <span className="px-2 py-0.5 rounded themed-muted">
          CAD ${Number(r.CAD ?? 0).toFixed(3)}
        </span>
        <span className="px-2 py-0.5 rounded themed-muted">
          CNY ${Number(r.CNY ?? 0).toFixed(3)}
        </span>
        <span className="px-2 py-0.5 rounded bg-indigo-500/15 text-indigo-400 border border-indigo-500/30">
          {t("dashboard.header.fedFundsLabel", { rate: String(fxRates.fed_funds_rate) })}
        </span>
        <button
          type="button"
          onClick={onRefreshRates}
          aria-label={t("common.refresh")}
          className="px-2 py-0.5 rounded themed-muted cursor-pointer hover:opacity-80"
        >
          ↻
        </button>
      </div>
    );
  };

  return (
    <header className="max-w-7xl mx-auto flex flex-col lg:flex-row justify-between items-start lg:items-center gap-4 pb-6 border-b border-[var(--border-subtle)]">
      <a href="#main-heading" className="skip-link">
        {t("app.skipToContent")}
      </a>

      <div className="flex items-center gap-3.5">
        <img
          src={brandLogo}
          alt={t("app.title")}
          width={44}
          height={44}
          className="w-11 h-11 rounded-xl object-cover shadow-md ring-1 ring-blue-500/30 shrink-0"
        />
        <div>
          <div className="flex items-center gap-2">
            <p className="text-xl font-bold tracking-tight">FinTech Solutions</p>
            <span className="px-1.5 py-0.5 rounded-md bg-blue-600/15 text-blue-500 border border-blue-500/30 text-[10px] font-bold tracking-wider uppercase">
              USA
            </span>
          </div>
          <p className="text-xs opacity-75 mt-0.5">{t("app.subtitle")}</p>
        </div>
      </div>

      <div className="flex flex-wrap items-center gap-3 w-full lg:w-auto lg:justify-end">
        <div className="themed-card rounded-xl px-3.5 py-2">{renderRatesTicker()}</div>

        <nav aria-label={t("common.language")} className="flex items-center gap-1 themed-card rounded-xl p-1">
          <button
            type="button"
            onClick={() => setLocale("en")}
            aria-pressed={locale === "en"}
            className={`px-2.5 py-1 rounded-lg text-xs font-semibold cursor-pointer ${
              locale === "en" ? "bg-blue-600 text-white" : "opacity-75 hover:opacity-100"
            }`}
          >
            {t("common.langEn")}
          </button>
          <button
            type="button"
            onClick={() => setLocale("ru")}
            aria-pressed={locale === "ru"}
            className={`px-2.5 py-1 rounded-lg text-xs font-semibold cursor-pointer ${
              locale === "ru" ? "bg-blue-600 text-white" : "opacity-75 hover:opacity-100"
            }`}
          >
            {t("common.langRu")}
          </button>
          <button
            type="button"
            onClick={() => setLocale("he")}
            aria-pressed={locale === "he"}
            className={`px-2.5 py-1 rounded-lg text-xs font-semibold cursor-pointer ${
              locale === "he" ? "bg-blue-600 text-white" : "opacity-75 hover:opacity-100"
            }`}
          >
            {t("common.langHe")}
          </button>
        </nav>

        <ThemePreferenceControl />

        {username && onLogout && (
          <div className="flex items-center gap-2 themed-card rounded-xl px-2.5 py-1">
            <span className="text-xs font-semibold">👤 {username}</span>
            <button
              type="button"
              onClick={onLogout}
              className="px-2.5 py-1 rounded-lg bg-rose-500/15 text-rose-500 border border-rose-500/30 text-xs font-semibold cursor-pointer hover:bg-rose-500/25"
            >
              {t("dashboard.auth.logoutBtn")}
            </button>
          </div>
        )}
      </div>
    </header>
  );
}
