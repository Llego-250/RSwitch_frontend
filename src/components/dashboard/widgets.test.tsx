import { render, screen } from "@testing-library/react";
import { expect, it } from "vitest";
import { DocumentHealth, PendingReviews } from "./complianceKpis";
import { WIDGET_VIEWS } from "./views";

it("shows expired, missing and soon-to-expire documents", () => {
  render(<DocumentHealth data={{ expired: 3, missing: 7, expiring_30: 2, expiring_60: 5 }} />);
  for (const [label, value] of [
    ["Expired", "3"],
    ["Missing", "7"],
    ["Expiring in 30 days", "2"],
    ["Expiring in 60 days", "5"],
  ])
    expect(screen.getByText(label).parentElement).toHaveTextContent(value);
});

it("tells a reviewer which files a colleague must decide on", () => {
  render(<PendingReviews data={{ count: 4, own_uploads: 1, oldest_days: 6 }} />);
  expect(screen.getByText("4")).toBeInTheDocument();
  expect(screen.getByText(/1 uploaded by you needs another reviewer/)).toBeInTheDocument();
  expect(screen.getByText(/oldest has waited 6 days/i)).toBeInTheDocument();
});

it("says when nothing is waiting", () => {
  render(<PendingReviews data={{ count: 0, own_uploads: 0, oldest_days: null }} />);
  expect(screen.getByText("No file is waiting for a decision.")).toBeInTheDocument();
});

it("registers both widgets with the dashboard", () => {
  expect(WIDGET_VIEWS.document_health).toBe(DocumentHealth);
  expect(WIDGET_VIEWS.pending_reviews).toBe(PendingReviews);
});
