import { screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { expect, it } from "vitest";
import { renderWithQuery, stubApi } from "@/test/support";
import { ComplianceControlsSection, type ComplianceControls } from "./ComplianceControlsSection";

const initial: ComplianceControls = {
  compliance: { expiring_soon_days: 60, maker_checker: true, escalate_after_days: 1 },
  email_policy: { internal_only: false },
  upload_guard: { national_id: "block", payment_card: "block", phone: "flag" },
};

const saves = (calls: ReturnType<typeof stubApi>) =>
  calls.filter((c) => c.method === "PUT").map((c) => [c.path, c.body]);

function open(canEdit = true) {
  const echo = (call: { body: unknown }) => call.body;
  const calls = stubApi({
    "PUT /settings/compliance": echo,
    "PUT /settings/email_policy": echo,
    "PUT /settings/upload_guard": echo,
  });
  renderWithQuery(<ComplianceControlsSection initial={initial} canEdit={canEdit} />);
  return calls;
}

const save = () => userEvent.click(screen.getByRole("button", { name: "Save changes" }));

it("saves only the groups that changed", async () => {
  const calls = open();
  await userEvent.click(screen.getByRole("switch", { name: "Keep all email inside RSwitch" }));
  await userEvent.clear(screen.getByLabelText(/Expiring soon/));
  await userEvent.type(screen.getByLabelText(/Expiring soon/), "45");
  await save();

  expect(await screen.findByText("Saved.")).toBeInTheDocument();
  expect(saves(calls)).toEqual([
    ["/settings/compliance", { ...initial.compliance, expiring_soon_days: 45 }],
    ["/settings/email_policy", { internal_only: true }],
  ]);
});

it("refuses an escalation delay outside 1 to 90 days without calling the API", async () => {
  const calls = open();
  await userEvent.clear(screen.getByLabelText(/Escalate overdue items/));
  await userEvent.type(screen.getByLabelText(/Escalate overdue items/), "120");
  await save();

  expect(screen.getByText("Enter a whole number from 1 to 90.")).toBeInTheDocument();
  expect(saves(calls)).toEqual([]);
});

it("warns before maker-checker is switched off", async () => {
  open();
  await userEvent.click(screen.getByRole("switch", { name: "Maker-checker review" }));
  expect(screen.getByRole("alert")).toHaveTextContent(/review their own uploads/);
});

it("changes how personal data in uploads is handled", async () => {
  const calls = open();
  await userEvent.selectOptions(screen.getByLabelText("Phone numbers"), "block");
  await save();
  await screen.findByText("Saved.");
  expect(saves(calls)).toEqual([
    ["/settings/upload_guard", { ...initial.upload_guard, phone: "block" }],
  ]);
});

it("is read-only for management", () => {
  open(false);
  expect(screen.getByRole("switch", { name: "Maker-checker review" })).toBeDisabled();
  expect(screen.queryByRole("button", { name: "Save changes" })).toBeNull();
});
