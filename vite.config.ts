import { defineConfig, loadEnv, type Plugin } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";
import { TanStackRouterVite } from "@tanstack/router-plugin/vite";
import tsconfigPaths from "vite-tsconfig-paths";

const DEFAULT_API_URL = "http://localhost:8000";

/** Build only: the dev server needs inline scripts for hot reload. */
function contentSecurityPolicy(apiUrl: string): Plugin {
  const api = /^https?:/.test(apiUrl) ? new URL(apiUrl).origin : "";
  const policy = [
    "default-src 'self'",
    "script-src 'self'",
    "style-src 'self' 'unsafe-inline'",
    `img-src 'self' data: blob: ${api}`,
    "font-src 'self' data:",
    `connect-src 'self' ${api}`,
    "object-src 'none'",
    "base-uri 'self'",
    "form-action 'self'",
  ]
    .map((directive) => directive.trim())
    .join("; ");
  return {
    name: "rdip-content-security-policy",
    apply: "build",
    transformIndexHtml: () => [
      {
        tag: "meta",
        attrs: { "http-equiv": "Content-Security-Policy", content: policy },
        injectTo: "head-prepend",
      },
    ],
  };
}

export default defineConfig(({ command, mode }) => ({
  // A build-time constant, so that builds without the flag do not contain the accounts.
  define: {
    __SHOW_DEMO_ACCOUNTS__:
      command === "serve" ||
      loadEnv(mode, process.cwd(), "VITE_").VITE_SHOW_DEMO_ACCOUNTS === "true",
  },
  plugins: [
    TanStackRouterVite({ target: "react", autoCodeSplitting: true }),
    react(),
    tailwindcss(),
    tsconfigPaths(),
    contentSecurityPolicy(loadEnv(mode, process.cwd(), "VITE_").VITE_API_URL ?? DEFAULT_API_URL),
  ],
}));
