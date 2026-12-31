export type Role = "compliance" | "management" | "technical";

export type Capability = "M" | "V" | "Vm" | "X"; // manage, view, view-masked, hidden

export const ROLES: { id: Role; label: string; scope: string; description: string }[] = [
  {
    id: "compliance",
    label: "Compliance User",
    scope: "Compliance & Incidents",
    description: "Monitors participant compliance, deadlines, incidents, and remediation actions",
  },
  {
    id: "management",
    label: "Management (read-only)",
    scope: "Oversight",
    description: "Views dashboards, compliance status and reports; cannot change anything",
  },
  {
    id: "technical",
    label: "Technical / Admin User",
    scope: "Integrations & Admin",
    description:
      "Manages integrations, pipelines, data mappings, system settings, and user accounts",
  },
];

export type ModuleKey =
  | "dashboard"
  | "integrations"
  | "mapping"
  | "pipelines"
  | "customer360"
  | "participant360"
  | "governance"
  | "compliance"
  | "ai"
  | "inclusion"
  | "reports"
  | "users"
  | "settings";

// SRS §12.1 for Option 1: two active roles, Management read-only
export const CAPS: Record<ModuleKey, Record<Role, Capability>> = {
  dashboard: { compliance: "V", management: "V", technical: "V" },
  integrations: { compliance: "V", management: "V", technical: "M" },
  // REQ-MAP-009: Standards & Mapping is accessible only to Technical/Admin.
  mapping: { compliance: "X", management: "X", technical: "M" },
  pipelines: { compliance: "V", management: "V", technical: "M" },
  customer360: { compliance: "V", management: "V", technical: "V" },
  participant360: { compliance: "V", management: "V", technical: "V" },
  governance: { compliance: "M", management: "V", technical: "V" },
  compliance: { compliance: "M", management: "V", technical: "V" },
  ai: { compliance: "M", management: "V", technical: "V" },
  inclusion: { compliance: "M", management: "V", technical: "V" },
  reports: { compliance: "M", management: "V", technical: "V" },
  users: { compliance: "X", management: "X", technical: "M" },
  settings: { compliance: "X", management: "V", technical: "M" },
};

export const can = (role: Role, mod: ModuleKey): Capability => CAPS[mod]?.[role] ?? "X";
export const visible = (role: Role, mod: ModuleKey) => can(role, mod) !== "X";
export const canManage = (role: Role, mod: ModuleKey) => can(role, mod) === "M";

// Fine-grained actions (SRS §12.1) — mirror of backend/app/core/permissions.py
// CAPS. The backend enforces these; the UI only uses them to hide controls.
export type Action =
  | "dashboard.view"
  | "integrations.view"
  | "integrations.manage"
  | "integrations.upload"
  | "pipelines.view"
  | "pipelines.manage"
  | "mapping.view"
  | "mapping.manage"
  | "participant360.view"
  | "participant360.notes"
  | "participant360.risk_methodology"
  | "governance.view"
  | "governance.manage"
  | "compliance.view"
  | "compliance.manage"
  | "compliance.upload"
  | "ai.view"
  | "ai.manage"
  | "ai.alerts.transition"
  | "inclusion.view"
  | "inclusion.manage"
  | "reports.view"
  | "reports.generate"
  | "reports.schedule"
  | "notifications.view"
  | "notifications.manage"
  | "users.manage"
  | "settings.view"
  | "settings.manage"
  | "audit.view";

const C: Role = "compliance";
const M: Role = "management";
const T: Role = "technical";

export const ACTIONS: Record<Action, Role[]> = {
  "dashboard.view": [C, M, T],
  "integrations.view": [C, M, T],
  "integrations.manage": [T],
  "integrations.upload": [C, T],
  "pipelines.view": [C, M, T],
  "pipelines.manage": [T],
  "mapping.view": [T],
  "mapping.manage": [T],
  "participant360.view": [C, M, T],
  "participant360.notes": [C],
  "participant360.risk_methodology": [C, M, T],
  "governance.view": [C, M, T],
  "governance.manage": [C],
  "compliance.view": [C, M, T],
  "compliance.manage": [C],
  "compliance.upload": [C, T],
  "ai.view": [C, M, T],
  "ai.manage": [C],
  "ai.alerts.transition": [C],
  "inclusion.view": [C, M, T],
  "inclusion.manage": [C],
  "reports.view": [C, M, T],
  "reports.generate": [C, T],
  "reports.schedule": [C],
  "notifications.view": [C, M, T],
  "notifications.manage": [T],
  "users.manage": [T],
  "settings.view": [M, T],
  "settings.manage": [T],
  "audit.view": [C, T],
};

export const hasCap = (role: Role | undefined, action: Action) =>
  !!role && ACTIONS[action].includes(role);

// Participants never log in: they send files to RSwitch offline and
// Compliance or Technical/Admin staff upload them on their behalf (REQ-INTG-007).
export const canUploadOnBehalf = (role: Role | undefined) => hasCap(role, "integrations.upload");
