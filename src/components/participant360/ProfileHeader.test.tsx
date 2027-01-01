import { screen } from "@testing-library/react";
import { expect, it } from "vitest";
import type { ParticipantProfile } from "@/lib/participant360";
import { renderWithQuery, stubApi } from "@/test/support";
import { ProfileHeader } from "./ProfileHeader";

const profile = {
  id: 4,
  code: "BK01",
  name: "Commercial Bank 01",
  short_name: "CB01",
  type: "Commercial Bank",
  region: "Kigali City",
  registration_date: null,
  expected_frequency_days: 30,
  assigned_contact: { name: "", email: "" },
  overall: {
    status: "Active",
    is_active: true,
    health: "Attention needed",
    attention: ["1 overdue"],
  },
  risk: null,
  compliance: { summary: { requirements: 1, overdue: 1, needs_correction: 0 }, documents: [] },
} as unknown as ParticipantProfile;

it("shows the FSP code and keeps activity apart from compliance", () => {
  stubApi({ "GET /reports/types": { types: [] } });
  renderWithQuery(<ProfileHeader profile={profile} />);

  expect(screen.getByLabelText("FSP code")).toHaveTextContent("BK01");
  expect(screen.getByLabelText("Participation")).toHaveTextContent("Active");
  expect(screen.getByLabelText("Compliance standing")).toHaveTextContent("Non-compliant");
});
