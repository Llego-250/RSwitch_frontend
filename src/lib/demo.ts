export interface DemoEnv {
  DEV: boolean;
  VITE_SHOW_DEMO_ACCOUNTS?: string;
}

export const demoAccountsEnabled = (env: DemoEnv) =>
  env.DEV || env.VITE_SHOW_DEMO_ACCOUNTS === "true";
