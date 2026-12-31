import { Loader2, RefreshCw, ShieldAlert, ShieldCheck, ShieldQuestion } from "lucide-react";
import { useAuditChain } from "@/lib/queries";
import type { AuditChainStatus } from "@/lib/types";

const REASONS: Record<AuditChainStatus["reason"], string> = {
  "": "",
  unsealed_event: "was added outside the audit service",
  broken_link: "does not follow the event before it",
  altered_event: "was changed after it was recorded",
  anchor_missing: "is missing from the chain",
};

const TONES = {
  verified: "border-emerald-200 bg-emerald-50 text-emerald-700",
  broken: "border-red-300 bg-red-50 text-red-700",
  neutral: "border-neutral-200 bg-neutral-50 text-neutral-600",
};

function describe(chain: AuditChainStatus | undefined, checking: boolean) {
  if (checking)
    return { tone: TONES.neutral, Icon: Loader2, label: "Checking chain…", detail: "", spin: true };
  if (!chain)
    return {
      tone: TONES.neutral,
      Icon: ShieldQuestion,
      label: "Chain not checked",
      detail: "The integrity check could not be completed. Try again.",
    };
  if (chain.valid)
    return {
      tone: TONES.verified,
      Icon: ShieldCheck,
      label: "Chain Verified",
      detail: `${chain.events_checked.toLocaleString()} events checked. Last hash ${chain.head_hash.slice(0, 12)}…`,
    };
  return {
    tone: TONES.broken,
    Icon: ShieldAlert,
    label: `Chain broken at event ${chain.broken_event_id}`,
    detail: `Event ${chain.broken_event_id} ${REASONS[chain.reason]}.`,
  };
}

/** Result of recomputing the audit log's SHA-256 hash chain. */
export function ChainBadge() {
  const { data, isError, isFetching, refetch } = useAuditChain();
  const { tone, Icon, label, detail, spin } = describe(isError ? undefined : data, isFetching);

  return (
    <button
      type="button"
      onClick={() => refetch()}
      disabled={isFetching}
      title={detail ? `${detail} Click to check again.` : undefined}
      aria-live="polite"
      className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-[11px] font-semibold ${tone}`}
    >
      <Icon className={`h-3.5 w-3.5 ${spin ? "animate-spin" : ""}`} />
      {label}
      {!spin && <RefreshCw className="h-3 w-3 opacity-60" />}
    </button>
  );
}
