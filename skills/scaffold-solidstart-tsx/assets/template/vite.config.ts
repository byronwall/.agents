import { solidStart } from "@solidjs/start/config";
import { nitro } from "nitro/vite";
import { defineConfig } from "vite";

export default defineConfig({
  server: {
    port: Number(process.env.PORT) || 3000,
    // The data folder changes while the app runs. That must not reload the page.
    watch: { ignored: ["**/data/**"] },
  },
  plugins: [solidStart({ ssr: false }), nitro({ preset: "node-server" })],
});
