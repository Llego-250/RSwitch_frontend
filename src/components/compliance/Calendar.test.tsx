import { screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, expect, it } from "vitest";
import { renderWithQuery, stubApi } from "@/test/support";
import { CalendarPanel } from "./Calendar";

const deadline = (id: number, name: string, type: string, status = "Pending") => ({
  key: `${id}`,
  requirement_id: id,
  participant_id: id,
  participant_name: name,
  participant_code: `C${id}`,
  institution_type: type,
  requirement_name: "Licence",
  period: "2026",
  due_date: status === "Overdue" ? "2026-01-01" : "2026-02-10",
  days_until_due: status === "Overdue" ? -4 : 36,
  status,
  stage: "Pending",
  projected: false,
});

beforeEach(() => {
  stubApi({
    "GET /compliance/calendar?days=90": {
      start: "2026-01-05",
      end: "2026-04-05",
      deadlines: [deadline(1, "Bank One", "Commercial Bank"), deadline(2, "Sacco Two", "SACCO")],
      overdue: [
        deadline(3, "Bank Three", "Commercial Bank", "Overdue"),
        deadline(4, "Sacco Four", "SACCO", "Overdue"),
      ],
    },
  });
});

const names = () =>
  ["Bank One", "Sacco Two", "Bank Three", "Sacco Four"].filter(
    (name) => screen.queryAllByRole("button", { name: new RegExp(name) }).length,
  );

it("filters deadlines and overdue items by institution type", async () => {
  renderWithQuery(<CalendarPanel userKey="a@example.org" onOpen={() => undefined} />);
  await screen.findByText("Overdue (2)");

  await userEvent.selectOptions(screen.getByLabelText("Institution type"), "SACCO");

  expect(names()).toEqual(["Sacco Two", "Sacco Four"]);
  expect(screen.getByText("Overdue (1)")).toBeInTheDocument();
});

it("keeps each user's filters for the browser session", async () => {
  const first = renderWithQuery(<CalendarPanel userKey="a@example.org" onOpen={() => undefined} />);
  await userEvent.selectOptions(await screen.findByLabelText("Institution"), "Bank One");
  first.unmount();

  const again = renderWithQuery(<CalendarPanel userKey="a@example.org" onOpen={() => undefined} />);
  await screen.findByText("Overdue (0)");
  expect(screen.getByLabelText("Institution")).toHaveValue("1");
  again.unmount();

  renderWithQuery(<CalendarPanel userKey="b@example.org" onOpen={() => undefined} />);
  expect(await screen.findByText("Overdue (2)")).toBeInTheDocument();
});
