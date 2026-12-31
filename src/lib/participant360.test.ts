import { describe, expect, it } from "vitest";
import { complianceStanding, type StandingInput } from "./participant360";

const input = (
  summary: Partial<StandingInput["summary"]> = {},
  documents: StandingInput["documents"] = [],
): StandingInput => ({
  summary: { requirements: 2, overdue: 0, needs_correction: 0, ...summary },
  documents,
});

describe("complianceStanding", () => {
  it("is not assessed when nothing is required", () => {
    expect(complianceStanding(input({ requirements: 0 }))).toBe("Not assessed");
  });

  it("is compliant when every obligation is met", () => {
    expect(complianceStanding(input({}, [{ expiry_status: "On File" }]))).toBe("Compliant");
  });

  it.each(["Expiring Soon", "Missing"] as const)("needs attention for a %s document", (status) => {
    expect(complianceStanding(input({}, [{ expiry_status: status }]))).toBe("Attention needed");
  });

  it("needs attention while a correction is awaited", () => {
    expect(complianceStanding(input({ needs_correction: 1 }))).toBe("Attention needed");
  });

  it("is non-compliant with an overdue obligation", () => {
    expect(complianceStanding(input({ overdue: 1, needs_correction: 1 }))).toBe("Non-compliant");
  });

  it("is non-compliant with an expired document", () => {
    expect(complianceStanding(input({}, [{ expiry_status: "Expired" }]))).toBe("Non-compliant");
  });
});
