import { useState } from "react";
import { SectionCard } from "@/components/AppShell";
import type { SystemSettings } from "@/lib/types";
import { Banner, FieldError, SaveBar, Toggle, inputClass, useSaveGroups } from "./form";

export type ComplianceControls = Pick<
  SystemSettings,
  "compliance" | "email_policy" | "upload_guard"
>;

const DAY_FIELDS = [
  {
    key: "expiring_soon_days",
    label: "Expiring soon",
    hint: "Days before expiry when a document is shown as Expiring Soon.",
    max: 365,
  },
  {
    key: "escalate_after_days",
    label: "Escalate overdue items",
    hint: "Days overdue before senior Compliance users are told.",
    max: 90,
  },
] as const;

const GUARD_FIELDS = [
  { key: "national_id", label: "National ID numbers" },
  { key: "payment_card", label: "Payment card numbers" },
  { key: "phone", label: "Phone numbers" },
] as const;

type DayKey = (typeof DAY_FIELDS)[number]["key"];

function SwitchRow({
  label,
  hint,
  checked,
  disabled,
  onChange,
}: {
  label: string;
  hint: string;
  checked: boolean;
  disabled: boolean;
  onChange: (value: boolean) => void;
}) {
  return (
    <div className="flex items-center justify-between gap-4 p-3 rounded-xl bg-slate-50 dark:bg-slate-900/50 border border-slate-200 dark:border-slate-800">
      <div>
        <span className="font-bold text-slate-900 dark:text-white block">{label}</span>
        <span className="text-[11px] text-slate-600 dark:text-slate-300">{hint}</span>
      </div>
      <Toggle label={label} checked={checked} disabled={disabled} onChange={onChange} />
    </div>
  );
}

export function ComplianceControlsSection({
  initial,
  canEdit,
}: {
  initial: ComplianceControls;
  canEdit: boolean;
}) {
  const [days, setDays] = useState<Record<DayKey, string>>({
    expiring_soon_days: String(initial.compliance.expiring_soon_days),
    escalate_after_days: String(initial.compliance.escalate_after_days),
  });
  const [makerChecker, setMakerChecker] = useState(initial.compliance.maker_checker);
  const [internalOnly, setInternalOnly] = useState(initial.email_policy.internal_only);
  const [guard, setGuard] = useState(initial.upload_guard);
  const [invalid, setInvalid] = useState<Partial<Record<DayKey, string>>>({});
  const { errors, message, busy, save } = useSaveGroups();

  function submit() {
    const problems: typeof invalid = {};
    for (const { key, max } of DAY_FIELDS) {
      const value = Number(days[key]);
      if (!Number.isInteger(value) || value < 1 || value > max)
        problems[key] = `Enter a whole number from 1 to ${max}.`;
    }
    setInvalid(problems);
    if (Object.keys(problems).length) return;

    const next: ComplianceControls = {
      compliance: {
        expiring_soon_days: Number(days.expiring_soon_days),
        maker_checker: makerChecker,
        escalate_after_days: Number(days.escalate_after_days),
      },
      email_policy: { internal_only: internalOnly },
      upload_guard: guard,
    };
    const groups = Object.keys(next) as (keyof ComplianceControls)[];
    const changed = groups.filter((g) => JSON.stringify(next[g]) !== JSON.stringify(initial[g]));
    save(Object.fromEntries(changed.map((g) => [g, next[g]])));
  }

  return (
    <SectionCard title="Compliance controls">
      <div className="space-y-5 text-xs">
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          {DAY_FIELDS.map(({ key, label, hint, max }) => {
            const error = invalid[key] ?? errors[key];
            return (
              <div key={key}>
                <label
                  htmlFor={`cc-${key}`}
                  className="block font-semibold text-slate-700 dark:text-slate-300 mb-1"
                >
                  {label} (days)
                </label>
                <input
                  id={`cc-${key}`}
                  type="number"
                  min={1}
                  max={max}
                  value={days[key]}
                  disabled={!canEdit}
                  aria-invalid={!!error}
                  onChange={(e) => setDays((d) => ({ ...d, [key]: e.target.value }))}
                  className={inputClass(error)}
                />
                <FieldError message={error} />
                <p className="mt-1 text-[11px] text-slate-600 dark:text-slate-300">{hint}</p>
              </div>
            );
          })}
        </div>
        <SwitchRow
          label="Maker-checker review"
          hint="Whoever uploads a file cannot approve or reject it."
          checked={makerChecker}
          disabled={!canEdit}
          onChange={setMakerChecker}
        />
        {!makerChecker && initial.compliance.maker_checker && (
          <Banner tone="error">
            Without maker-checker, users can review their own uploads. This weakens the audit trail.
          </Banner>
        )}
        <SwitchRow
          label="Keep all email inside RSwitch"
          hint="Institutions receive no reminder; only people with an RDIP account do."
          checked={internalOnly}
          disabled={!canEdit}
          onChange={setInternalOnly}
        />
        <fieldset>
          <legend className="font-semibold text-slate-700 dark:text-slate-300 mb-2">
            Personal data found in an upload (Law 058/2021)
          </legend>
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            {GUARD_FIELDS.map(({ key, label }) => (
              <div key={key}>
                <label
                  htmlFor={`cc-${key}`}
                  className="block font-medium text-slate-700 dark:text-slate-300 mb-1"
                >
                  {label}
                </label>
                <select
                  id={`cc-${key}`}
                  value={guard[key]}
                  disabled={!canEdit}
                  onChange={(e) =>
                    setGuard((g) => ({ ...g, [key]: e.target.value as "block" | "flag" }))
                  }
                  className={inputClass()}
                >
                  <option value="block">Refuse the file</option>
                  <option value="flag">Accept and warn the reviewer</option>
                </select>
              </div>
            ))}
          </div>
        </fieldset>
        <SaveBar canEdit={canEdit} busy={busy} message={message} onSave={submit} />
      </div>
    </SectionCard>
  );
}
