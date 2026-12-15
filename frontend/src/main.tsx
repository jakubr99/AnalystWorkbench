import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter } from "react-router-dom";
import { ApiError } from "./api/client";
import App from "./App";
import { ConfirmHost } from "./components/ConfirmDialog";
import { applyTheme } from "./lib/theme";
import "./styles.css";

// Motyw ustawiony przed pierwszym renderem — bez mignięcia jasnego/ciemnego.
try {
  const saved = localStorage.getItem("awb.theme");
  applyTheme(saved === "light" || saved === "dark" ? saved : "system");
} catch {
  /* brak localStorage */
}

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 15_000,
      // Nie ponawiamy błędów „nie znaleziono / brak uprawnień” — to nie są awarie sieci.
      retry: (count, error) => !(error instanceof ApiError && error.status < 500) && count < 2,
    },
  },
});

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <App />
        <ConfirmHost />
      </BrowserRouter>
    </QueryClientProvider>
  </StrictMode>,
);
