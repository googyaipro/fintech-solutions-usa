import enCommon from "@locales/en/common.json";
import enDashboard from "@locales/en/dashboard.json";
import enErrors from "@locales/en/errors.json";
import enTax from "@locales/en/tax.json";
import heCommon from "@locales/he/common.json";
import heDashboard from "@locales/he/dashboard.json";
import heErrors from "@locales/he/errors.json";
import heTax from "@locales/he/tax.json";
import ruCommon from "@locales/ru/common.json";
import ruDashboard from "@locales/ru/dashboard.json";
import ruErrors from "@locales/ru/errors.json";
import ruTax from "@locales/ru/tax.json";
import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import type { ReactNode } from "react";

import type { SupportedLocale } from "@/types/fintech";

type DictionaryTree = Record<string, unknown>;

const BUNDLES: Record<SupportedLocale, DictionaryTree> = {
  en: {
    common: enCommon.common,
    app: enCommon.app,
    navErrors: enCommon.errors,
    dashboard: enDashboard,
    tax: enTax,
    errors: enErrors
  },
  ru: {
    common: ruCommon.common,
    app: ruCommon.app,
    navErrors: ruCommon.errors,
    dashboard: ruDashboard,
    tax: ruTax,
    errors: ruErrors
  },
  he: {
    common: heCommon.common,
    app: heCommon.app,
    navErrors: heCommon.errors,
    dashboard: heDashboard,
    tax: heTax,
    errors: heErrors
  }
};

interface I18nContextValue {
  locale: SupportedLocale;
  setLocale: (next: SupportedLocale) => void;
  t: (key: string, params?: Record<string, string | number>) => string;
  formatUsd: (value: string | number | undefined) => string;
  formatDate: (isoDate: string) => string;
}

const I18nContext = createContext<I18nContextValue | null>(null);

function resolveDottedKey(tree: DictionaryTree, dottedKey: string): string | null {
  let cursor: unknown = tree;
  for (const segment of dottedKey.split(".")) {
    if (cursor !== null && typeof cursor === "object" && segment in cursor) {
      cursor = (cursor as Record<string, unknown>)[segment];
    } else {
      return null;
    }
  }
  return typeof cursor === "string" || typeof cursor === "number" ? String(cursor) : null;
}

export function I18nProvider({ children }: { children: ReactNode }) {
  const [locale, setLocaleState] = useState<SupportedLocale>(() => {
    try {
      const saved = localStorage.getItem("fintech-locale");
      if (saved === "ru" || saved === "he") return saved;
      return "en";
    } catch {
      return "en";
    }
  });

  useEffect(() => {
    document.documentElement.lang = locale;
    document.documentElement.dir = locale === "he" ? "rtl" : "ltr";
    try {
      localStorage.setItem("fintech-locale", locale);
    } catch {
      // Ignore storage write errors in restricted browsing contexts.
    }
  }, [locale]);

  const setLocale = useCallback((next: SupportedLocale) => {
    setLocaleState(next);
  }, []);

  const t = useCallback(
    (key: string, params?: Record<string, string | number>): string => {
      const raw =
        resolveDottedKey(BUNDLES[locale], key) ??
        resolveDottedKey(BUNDLES.en, key) ??
        key;
      if (!params) return raw;
      return raw.replace(/\{\{(\w+)\}\}/g, (_, paramName: string) =>
        paramName in params ? String(params[paramName]) : `{{${paramName}}}`
      );
    },
    [locale]
  );

  const formatUsd = useCallback((value: string | number | undefined): string => {
    const numeric = Number(value ?? 0);
    const safe = Number.isFinite(numeric) ? numeric : 0;
    return new Intl.NumberFormat("en-US", {
      style: "currency",
      currency: "USD",
      maximumFractionDigits: 0
    }).format(Math.round(safe));
  }, []);

  const formatDate = useCallback(
    (isoDate: string): string => {
      const parsed = Date.parse(isoDate);
      if (Number.isNaN(parsed)) return isoDate;
      const intlLocale = locale === "he" ? "he-IL" : locale === "ru" ? "ru-RU" : "en-US";
      return new Intl.DateTimeFormat(intlLocale, {
        year: "numeric",
        month: "short",
        day: "numeric"
      }).format(new Date(parsed));
    },
    [locale]
  );

  const contextValue = useMemo(
    () => ({ locale, setLocale, t, formatUsd, formatDate }),
    [locale, setLocale, t, formatUsd, formatDate]
  );

  return <I18nContext.Provider value={contextValue}>{children}</I18nContext.Provider>;
}

export function useTranslation(): I18nContextValue {
  const ctx = useContext(I18nContext);
  if (!ctx) {
    throw new Error("useTranslation must be used inside I18nProvider");
  }
  return ctx;
}
