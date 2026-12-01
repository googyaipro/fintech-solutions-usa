import { useEffect, useState } from "react";

import { useTranslation } from "@/i18n/I18nContext";
import type { ColorSchemePreference } from "@/types/fintech";

function readStoredScheme(): ColorSchemePreference {
  try {
    const val = localStorage.getItem("color-scheme");
    if (val === "light" || val === "dark") return val;
  } catch {
    // Ignore storage block.
  }
  return "system";
}

function applySchemeToDocument(pref: ColorSchemePreference): void {
  const meta = document.querySelector('meta[name="color-scheme"]');
  const content = pref === "system" ? "light dark" : pref;
  if (meta) {
    meta.setAttribute("content", content);
  }
  try {
    if (pref === "system") {
      localStorage.removeItem("color-scheme");
    } else {
      localStorage.setItem("color-scheme", pref);
    }
  } catch {
    // Ignore storage block.
  }
}

/**
 * Color-scheme settings popover synced with <meta name="color-scheme">,
 * preserving OS preference ("system") by default and syncing across tabs.
 */
export function ThemePreferenceControl() {
  const { t } = useTranslation();
  const [scheme, setScheme] = useState<ColorSchemePreference>(readStoredScheme);

  useEffect(() => {
    const onStorage = (event: StorageEvent) => {
      if (event.key === "color-scheme") {
        const next = readStoredScheme();
        setScheme(next);
        applySchemeToDocument(next);
      }
    };
    window.addEventListener("storage", onStorage);
    return () => window.removeEventListener("storage", onStorage);
  }, []);

  const handleSelect = (next: ColorSchemePreference) => {
    setScheme(next);
    applySchemeToDocument(next);
  };

  return (
    <div className="relative">
      <button
        type="button"
        {...({
          commandfor: "theme-settings-popover",
          command: "toggle-popover"
        } as Record<string, string>)}
        className="px-3 py-1.5 rounded-lg themed-muted text-xs font-medium cursor-pointer"
      >
        {t("common.settings")}
      </button>

      <div
        id="theme-settings-popover"
        {...({ popover: "auto" } as Record<string, string>)}
        className="themed-card rounded-xl p-3 shadow-xl min-w-44 m-auto mt-2"
      >
        <fieldset className="flex flex-col gap-2 text-xs">
          <legend className="font-semibold mb-1">{t("common.theme")}</legend>
          {(["system", "light", "dark"] as const).map((option) => (
            <label key={option} className="flex items-center gap-2 cursor-pointer">
              <input
                type="radio"
                name="color-scheme-pref"
                value={option}
                checked={scheme === option}
                onChange={() => handleSelect(option)}
              />
              <span>
                {option === "system"
                  ? t("common.themeSystem")
                  : option === "light"
                    ? t("common.themeLight")
                    : t("common.themeDark")}
              </span>
            </label>
          ))}
        </fieldset>
      </div>
    </div>
  );
}
