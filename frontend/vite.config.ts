import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// W trybie deweloperskim (npm run dev) zapytania do API idą do backendu na porcie 8000.
// W produkcji backend serwuje zbudowany interfejs, więc front i API mają ten sam adres.
export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      "/api": "http://localhost:8000",
      "/health": "http://localhost:8000",
    },
  },
});
