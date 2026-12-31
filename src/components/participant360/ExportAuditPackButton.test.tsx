import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, expect, it, vi } from "vitest";
import { renderWithQuery, stubApi } from "@/test/support";
import { ExportAuditPackButton } from "./ExportAuditPackButton";

const catalog = (can_generate: boolean) => ({
  types: [{ key: "participant_audit_pack", can_generate, extended: false, featured: true }],
});
const run = { id: 9, filename: "pack.pdf", format: "pdf" };
const downloaded: string[] = [];

beforeEach(() => {
  downloaded.length = 0;
  URL.createObjectURL = () => "blob:pack";
  URL.revokeObjectURL = () => undefined;
  vi.spyOn(HTMLAnchorElement.prototype, "click").mockImplementation(function (
    this: HTMLAnchorElement,
  ) {
    downloaded.push(this.download);
  });
});

it("generates and downloads the institution's audit pack in one click", async () => {
  const calls = stubApi({
    "GET /reports/types": catalog(true),
    "POST /reports/generate": { ...run, status: "Queued" },
    "GET /reports/9": { ...run, status: "Completed" },
    "GET /reports/9/download": () => new Response("%PDF-"),
  });
  renderWithQuery(<ExportAuditPackButton participantId={4} />);

  await userEvent.click(await screen.findByRole("button", { name: "Export audit pack" }));

  await waitFor(() => expect(downloaded).toEqual(["pack.pdf"]));
  expect(calls.find((c) => c.method === "POST")?.body).toEqual({
    report: "participant_audit_pack",
    format: "pdf",
    filters: { participant_id: 4 },
  });
});

it("explains why an export failed", async () => {
  stubApi({
    "GET /reports/types": catalog(true),
    "POST /reports/generate": { ...run, status: "Queued" },
    "GET /reports/9": { ...run, status: "Failed", error: "Storage is full" },
  });
  renderWithQuery(<ExportAuditPackButton participantId={4} />);

  await userEvent.click(await screen.findByRole("button", { name: "Export audit pack" }));

  expect(await screen.findByRole("alert")).toHaveTextContent("Storage is full");
  expect(downloaded).toEqual([]);
});

it("is not offered to a role that cannot generate the report", async () => {
  const calls = stubApi({ "GET /reports/types": catalog(false) });
  renderWithQuery(<ExportAuditPackButton participantId={4} />);

  await waitFor(() => expect(calls).toHaveLength(1));
  expect(screen.queryByRole("button")).toBeNull();
});
