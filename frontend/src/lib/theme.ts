import { useEffect, useState } from "react";

export type Theme = "light" | "dark" | "system";
const KEY = "awb.theme";

function read(): Theme {
  try {
    const v = localStorage.getItem(KEY);
    return v === "light" || v === "dark" ? v : "system";
  } catch {
    return "system";
  }
}

export function applyTheme(theme: Theme) {
  const root = document.documentElement;
  if (theme === "system") delete root.dataset.theme;
  else root.dataset.theme = theme;
}

/** Motyw interfejsu: jasny / ciemny / zgodnie z systemem (zapamiętany w przeglądarce). */
export function useTheme() {
  const [theme, setTheme] = useState<Theme>(read);
  useEffect(() => {
    applyTheme(theme);
    try {
      if (theme === "system") localStorage.removeItem(KEY);
      else localStorage.setItem(KEY, theme);
    } catch {
      /* brak localStorage — motyw tylko na tę sesję */
    }
  }, [theme]);
  return [theme, setTheme] as const;
}
