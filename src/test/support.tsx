import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render } from "@testing-library/react";
import type { ReactElement } from "react";
import { vi } from "vitest";
import { API_URL } from "@/lib/api";

export interface ApiCall {
  method: string;
  path: string;
  body: unknown;
}

type Reply = unknown | ((call: ApiCall) => unknown);

export function stubApi(routes: Record<string, Reply>): ApiCall[] {
  const calls: ApiCall[] = [];
  vi.stubGlobal("fetch", async (url: string, init: RequestInit = {}) => {
    const call: ApiCall = {
      method: init.method ?? "GET",
      path: url.replace(API_URL, ""),
      body: typeof init.body === "string" ? JSON.parse(init.body) : init.body,
    };
    calls.push(call);
    const reply = routes[`${call.method} ${call.path}`];
    if (reply === undefined) return Response.json({ detail: "Not stubbed" }, { status: 404 });
    const value = typeof reply === "function" ? reply(call) : reply;
    return value instanceof Response ? value : Response.json(value);
  });
  return calls;
}

export function renderWithQuery(ui: ReactElement) {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(<QueryClientProvider client={client}>{ui}</QueryClientProvider>);
}
