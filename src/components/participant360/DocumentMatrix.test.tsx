import { render, screen, within } from "@testing-library/react";
import { expect, it } from "vitest";
import type { DocumentRow } from "@/lib/compliance";
import { DocumentMatrix } from "./DocumentMatrix";

const row = (over: Partial<DocumentRow>) =>
  ({
    doc_type_id: 1,
    doc_type: "Operating licence",
    is_critical: true,
    expiry_status: "Expired",
    expiry_date: "2026-01-31",
    document: null,
    latest_upload: null,
    ...over,
  }) as DocumentRow;

it("lists each required document with its criticality, expiry and latest review", () => {
  render(
    <DocumentMatrix
      documents={[
        row({}),
        row({
          doc_type_id: 2,
          doc_type: "Tax clearance",
          is_critical: false,
          expiry_status: "Missing",
          expiry_date: null,
          latest_upload: { review_status: "Rejected" } as DocumentRow["latest_upload"],
        }),
      ]}
    />,
  );

  const licence = within(screen.getByRole("row", { name: /Operating licence/ }));
  expect(licence.getByText("Critical")).toBeInTheDocument();
  expect(licence.getByText("Expired")).toBeInTheDocument();
  const tax = within(screen.getByRole("row", { name: /Tax clearance/ }));
  expect(tax.queryByText("Critical")).toBeNull();
  expect(tax.getByText("Missing")).toBeInTheDocument();
  expect(tax.getByText("Rejected")).toBeInTheDocument();
});

it("says so when no document is required", () => {
  render(<DocumentMatrix documents={[]} />);
  expect(screen.getByText("No document type is required yet.")).toBeInTheDocument();
});
