import { useState } from "react";
import type { FormEvent } from "react";

import brandLogo from "@/assets/logo-fintech-usa.png";
import { ThemePreferenceControl } from "@/components/ThemePreferenceControl";
import { useTranslation } from "@/i18n/I18nContext";

interface LoginPageProps {
  demoMode: boolean;
  onSuccess: (username: string, demoMode: boolean) => void;
}

interface AuthResponse {
  authenticated: boolean;
  username: string | null;
  demo_mode: boolean;
  detail?: string;
}

export function LoginPage({ demoMode, onSuccess }: LoginPageProps) {
  const { locale, setLocale, t } = useTranslation();
  const [username, setUsername] = useState<string>("");
  const [password, setPassword] = useState<string>("");
  const [showPassword, setShowPassword] = useState<boolean>(false);
  const [errorMessage, setErrorMessage] = useState<string>("");
  const [submitting, setSubmitting] = useState<boolean>(false);

  const handleSubmit = async (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    setErrorMessage("");
    setSubmitting(true);

    try {
      const res = await fetch(`/api/v1/auth/login?lang=${locale}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ username, password })
      });
      const data = (await res.json()) as AuthResponse;
      if (!res.ok || !data.authenticated || !data.username) {
        setErrorMessage(data.detail ?? t("errors.auth.invalidCredentials"));
        return;
      }
      onSuccess(data.username, data.demo_mode);
    } catch {
      setErrorMessage(t("errors.auth.invalidCredentials"));
    } finally {
      setSubmitting(false);
    }
  };

  const handleAutofillDemo = () => {
    setUsername("demo");
    setPassword("demo");
    setErrorMessage("");
  };

  return (
    <div className="min-h-screen p-4 md:p-8 flex flex-col justify-between">
      <header className="max-w-5xl w-full mx-auto flex flex-wrap justify-between items-center gap-3 pb-4 border-b border-[var(--border-subtle)]">
        <div className="flex items-center gap-3">
          <img
            src={brandLogo}
            alt={t("app.title")}
            width={40}
            height={40}
            className="w-10 h-10 rounded-xl object-cover shadow-md ring-1 ring-blue-500/30 shrink-0"
          />
          <div>
            <p className="text-base font-bold tracking-tight">{t("app.title")}</p>
            <p className="text-[11px] opacity-75">{t("dashboard.auth.securityBadge")}</p>
          </div>
        </div>

        <div className="flex items-center gap-2">
          <nav
            aria-label={t("common.language")}
            className="flex items-center gap-1 themed-card rounded-xl p-1"
          >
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
        </div>
      </header>

      <main className="flex-1 flex items-center justify-center py-8">
        <section
          aria-labelledby="login-heading"
          className="themed-card rounded-2xl p-6 md:p-8 w-full max-w-md shadow-xl flex flex-col gap-5"
        >
          <div className="text-center">
            <img
              src={brandLogo}
              alt={t("app.title")}
              width={64}
              height={64}
              className="w-16 h-16 rounded-2xl mx-auto mb-3 object-cover shadow-lg ring-1 ring-blue-500/30"
            />
            <h1 id="login-heading" className="text-xl font-bold tracking-tight">
              {t("dashboard.auth.title")}
            </h1>
            <p className="text-xs opacity-75 mt-1.5">{t("dashboard.auth.subtitle")}</p>
          </div>

          {demoMode && (
            <div className="rounded-xl p-3.5 bg-blue-500/10 border border-blue-500/35 flex flex-col sm:flex-row sm:items-center justify-between gap-3 text-xs">
              <div>
                <p className="font-bold text-blue-500">{t("dashboard.auth.demoCardTitle")}</p>
                <p className="mt-1 font-mono opacity-90">
                  {t("dashboard.auth.demoLoginLabel")} <strong>demo</strong>{" "}
                  &nbsp;|&nbsp;{" "}
                  {t("dashboard.auth.demoPasswordLabel")} <strong>demo</strong>
                </p>
              </div>
              <button
                type="button"
                onClick={handleAutofillDemo}
                className="px-3 py-1.5 rounded-lg bg-blue-600 hover:bg-blue-500 text-white font-semibold cursor-pointer shrink-0"
              >
                {t("dashboard.auth.fillDemoBtn")}
              </button>
            </div>
          )}

          <form onSubmit={(e) => void handleSubmit(e)} className="flex flex-col gap-4">
            <div className="flex flex-col gap-1.5">
              <label htmlFor="login-username" className="text-xs font-semibold">
                {t("dashboard.auth.usernameLabel")}
              </label>
              <input
                id="login-username"
                name="username"
                type="text"
                required
                autoComplete="username"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                placeholder={t("dashboard.auth.usernamePlaceholder")}
                className="themed-muted rounded-xl px-3.5 py-2.5 text-sm outline-none focus:border-blue-500"
              />
            </div>

            <div className="flex flex-col gap-1.5">
              <label htmlFor="login-password" className="text-xs font-semibold">
                {t("dashboard.auth.passwordLabel")}
              </label>
              <div className="relative flex items-center">
                <input
                  id="login-password"
                  name="password"
                  type={showPassword ? "text" : "password"}
                  required
                  autoComplete="current-password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder={t("dashboard.auth.passwordPlaceholder")}
                  className="themed-muted rounded-xl px-3.5 py-2.5 pr-16 text-sm w-full outline-none focus:border-blue-500"
                />
                <button
                  type="button"
                  onClick={() => setShowPassword((prev) => !prev)}
                  aria-label={
                    showPassword ? t("dashboard.auth.hidePassword") : t("dashboard.auth.showPassword")
                  }
                  className="absolute right-2 px-2 py-1 rounded-lg text-[11px] font-semibold opacity-75 hover:opacity-100 cursor-pointer"
                >
                  {showPassword ? "🙈" : "👁️"}
                </button>
              </div>
            </div>

            <div aria-live="polite" className="min-h-5 text-xs text-rose-500 font-semibold">
              {errorMessage}
            </div>

            <button
              type="submit"
              disabled={submitting}
              className="w-full py-2.5 px-4 rounded-xl bg-blue-600 hover:bg-blue-500 text-white text-sm font-bold cursor-pointer disabled:opacity-50"
            >
              {submitting ? t("dashboard.auth.submittingBtn") : t("dashboard.auth.submitBtn")}
            </button>
          </form>
        </section>
      </main>

      <footer className="max-w-5xl w-full mx-auto text-center text-[11px] opacity-65 pt-4">
        FinTech Solutions USA · US CCPA/CPRA · GLBA · IRS &amp; Wayfair Compliant
      </footer>
    </div>
  );
}
