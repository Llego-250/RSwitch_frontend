import { useState, type ReactNode } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { Save } from "lucide-react";
import { PrimaryButton } from "@/components/AppShell";
import { api, errorMessage, fieldErrors } from "@/lib/api";

export const inputClass = (bad?: string) =>
  `w-full h-9 px-3 rounded-xl bg-slate-100 dark:bg-slate-800 border ${
    bad ? "border-rose-400" : "border-slate-200 dark:border-slate-700"
  } text-slate-900 dark:text-white font-medium focus:outline-none disabled:opacity-70`;

export function FieldError({ message }: { message?: string }) {
  return message ? <p className="mt-1 text-[11px] font-medium text-rose-600">{message}</p> : null;
}

export function Banner({
  tone,
  children,
}: {
  tone: "error" | "success" | "info";
  children: ReactNode;
}) {
  const style = {
    error: "border-red-200 bg-red-50 text-red-700",
    success: "border-emerald-200 bg-emerald-50 text-emerald-800",
    info: "border-slate-200 bg-slate-50 text-slate-600 dark:bg-slate-900/50 dark:border-slate-800 dark:text-slate-300",
  }[tone];
  return (
    <div
      role={tone === "error" ? "alert" : "status"}
      className={`rounded-xl border px-3 py-2 text-xs font-medium ${style}`}
    >
      {children}
    </div>
  );
}

export function Toggle({
  checked,
  onChange,
  disabled,
  label,
}: {
  checked: boolean;
  onChange: (v: boolean) => void;
  disabled?: boolean;
  label: string;
}) {
  return (
    <button
      type="button"
      role="switch"
      aria-checked={checked}
      aria-label={label}
      disabled={disabled}
      onClick={() => onChange(!checked)}
      className={`relative h-6 w-11 shrink-0 rounded-full transition-colors disabled:cursor-not-allowed disabled:opacity-60 ${checked ? "bg-[#168FA8]" : "bg-slate-300 dark:bg-slate-700"}`}
    >
      <span
        className={`absolute top-0.5 h-5 w-5 rounded-full bg-white shadow transition-all ${checked ? "left-[22px]" : "left-0.5"}`}
      />
    </button>
  );
}

export function useSave(key: string) {
  const saving = useSaveGroups();
  return { ...saving, save: (value: unknown) => saving.save({ [key]: value }) };
}

export function useSaveGroups() {
  const queryClient = useQueryClient();
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [message, setMessage] = useState<{ tone: "error" | "success"; text: string } | null>(null);
  const [busy, setBusy] = useState(false);
  const save = async (groups: Record<string, unknown>) => {
    setBusy(true);
    setMessage(null);
    setErrors({});
    try {
      for (const [key, value] of Object.entries(groups)) await api.put(`/settings/${key}`, value);
      await queryClient.invalidateQueries({ queryKey: ["settings"] });
      setMessage({ tone: "success", text: "Saved." });
    } catch (e) {
      setErrors(fieldErrors(e));
      setMessage({ tone: "error", text: errorMessage(e) });
    } finally {
      setBusy(false);
    }
  };
  return { errors, message, busy, save };
}

export function SaveBar({
  canEdit,
  busy,
  onSave,
  message,
}: {
  canEdit: boolean;
  busy: boolean;
  onSave: () => void;
  message: ReturnType<typeof useSave>["message"];
}) {
  if (!canEdit)
    return (
      <Banner tone="info">
        Read-only: only Technical / Admin users can change these settings.
      </Banner>
    );
  return (
    <div className="flex items-center justify-end gap-3 pt-2">
      {message && <Banner tone={message.tone}>{message.text}</Banner>}
      <PrimaryButton icon={<Save className="h-4 w-4" />} onClick={onSave} disabled={busy}>
        {busy ? "Saving…" : "Save changes"}
      </PrimaryButton>
    </div>
  );
}
