// Submission review (§6.1 steps 6-7, §6.4, §8.4): valid files waiting for a
// decision, with their validation report and correction history; cycles whose
// latest file failed or was rejected (Compliance follows up with the
// institution offline, then records it); and cycles waiting for the corrected
// file. Start review → Approve / Reject (reason of at least 20 characters).

import { useState, type ReactNode } from "react";
import { useMutation } from "@tanstack/react-query";
import { CheckCircle2, Clock, History, Inbox, Play, Send, Upload, XCircle } from "lucide-react";
import { PrimaryButton, SecondaryButton, SectionCard } from "@/components/AppShell";
import { useAuth } from "@/context/AuthContext";
import { api } from "@/lib/api";
import {
  dueText,
  fmtDay,
  fmtDateTime,
  formErrors,
  useComplianceMeta,
  useRefreshCompliance,
  useReviewQueue,
  type QueueEntry,
  type UploadTarget,
} from "@/lib/compliance";
import { textareaCls } from "@/components/governance/ui";
import {
  DangerButton,
  EmptyState,
  Field,
  FormError,
  ItemSummary,
  VersionTimeline,
  LoadState,
  Modal,
  SmallButton,
  StatusPill,
} from "./ui";

const reviewPath = (entry: QueueEntry) =>
  `/compliance/${entry.item?.kind === "document" ? "documents" : "submissions"}/${entry.item?.id}/review`;

function targetFor(entry: QueueEntry): UploadTarget | null {
  if (!entry.requirement || !entry.item) return null;
  return {
    participantId: entry.participant_id,
    requirementId: entry.requirement.id,
    kind: entry.requirement.kind,
    docTypeId: entry.item.doc_type_id ?? null,
    replacesId: entry.item.id,
  };
}

export function ReviewQueuePanel({
  makerCheckerEnabled,
  canManage,
  canUpload,
  onOpen,
  onUpload,
}: {
  // E2 has not exposed the policy yet. Missing is distinct from disabled.
  makerCheckerEnabled?: boolean;
  canManage: boolean;
  canUpload: boolean;
  onOpen: (requirementId: number) => void;
  onUpload: (target: UploadTarget) => void;
}) {
  const queue = useReviewQueue();
  const { user } = useAuth();
  const [success, setSuccess] = useState("");
  const refresh = useRefreshCompliance();
  const [deciding, setDeciding] = useState<{
    entry: QueueEntry;
    decision: "Approved" | "Rejected";
  } | null>(null);
  const [asking, setAsking] = useState<QueueEntry | null>(null);
  const [error, setError] = useState<string | null>(null);
  function completed(message: string) {
    setError(null);
    setSuccess(message);
    refresh();
  }

  function matchesUploader(entry: QueueEntry) {
    const uploader = entry.item?.uploaded_by?.trim().toLowerCase();
    return (
      !!uploader &&
      [user?.fullName, user?.email].some((value) => value?.trim().toLowerCase() === uploader)
    );
  }

  const start = useMutation({
    mutationFn: (entry: QueueEntry) => api.put(reviewPath(entry), { decision: "Under Review" }),
    onMutate: () => {
      setError(null);
      setSuccess("");
    },
    onSuccess: (_, entry) => completed(`Review started for ${entry.item?.ref}.`),
    onError: (e) => setError(formErrors(e, []).message),
  });

  if (!queue.data) return <LoadState loading={queue.isLoading} error={queue.error} />;
  const { awaiting_review, needs_follow_up, awaiting_correction } = queue.data;

  return (
    <div className="space-y-5">
      <aside
        aria-label="Maker-Checker policy"
        className="rounded-xl border border-[#B7DCE2] bg-[#E7F5F8] p-4 text-sm text-[#084E5E] dark:border-cyan-800 dark:bg-cyan-950/40 dark:text-cyan-100"
      >
        <strong>
          Maker-Checker{" "}
          {makerCheckerEnabled === undefined
            ? "policy unavailable"
            : makerCheckerEnabled
              ? "enabled"
              : "disabled"}
        </strong>
        <p>
          {makerCheckerEnabled === undefined
            ? "The current setting could not be verified. When enabled, a different reviewer must approve the upload."
            : makerCheckerEnabled
              ? "A different reviewer must approve each upload."
              : "Reviewers may approve their own uploads if their permissions allow it."}
        </p>
      </aside>
      <div role="alert">
        <FormError message={error} />
        <LoadState loading={false} error={queue.error} />
      </div>
      {success && (
        <p role="status" className="text-sm text-emerald-800 dark:text-emerald-300">
          {success}
        </p>
      )}
      <SectionCard
        title={
          <span className="flex items-center gap-2">
            <Inbox className="h-4 w-4 text-[#0F6F83] dark:text-cyan-300" /> Awaiting review (
            {awaiting_review.length})
          </span>
        }
        action={
          !canManage ? (
            <span className="text-[11px] text-[#5B6878] dark:text-slate-400">
              View only · Compliance reviews submissions
            </span>
          ) : undefined
        }
        noPad
      >
        {awaiting_review.length === 0 ? (
          <EmptyState icon={<CheckCircle2 className="h-8 w-8" />} title="Nothing to review">
            Valid files appear here as soon as they are uploaded or pulled.
          </EmptyState>
        ) : (
          <ul className="divide-y divide-[#EEF2F5] dark:divide-slate-800">
            {awaiting_review.map((entry) => (
              <EntryRow key={entry.item?.ref} entry={entry} onOpen={onOpen}>
                {canManage && entry.item?.status === "Submitted" && (
                  <SmallButton
                    tone="primary"
                    icon={<Play className="h-3.5 w-3.5" />}
                    disabled={start.isPending}
                    onClick={() => start.mutate(entry)}
                  >
                    Start review
                  </SmallButton>
                )}
                {canManage && entry.item?.status === "Under Review" && (
                  <>
                    {makerCheckerEnabled !== false && matchesUploader(entry) && (
                      <p className="w-full text-xs font-medium text-amber-900 dark:text-amber-200">
                        The uploader matches your name or email. Ask another reviewer to approve
                        this file.
                      </p>
                    )}
                    <SmallButton
                      tone="success"
                      disabled={makerCheckerEnabled === true && matchesUploader(entry)}
                      icon={<CheckCircle2 className="h-3.5 w-3.5" />}
                      onClick={() => {
                        setSuccess("");
                        setDeciding({ entry, decision: "Approved" });
                      }}
                    >
                      Approve
                    </SmallButton>
                    <SmallButton
                      tone="danger"
                      icon={<XCircle className="h-3.5 w-3.5" />}
                      onClick={() => {
                        setSuccess("");
                        setDeciding({ entry, decision: "Rejected" });
                      }}
                    >
                      Reject
                    </SmallButton>
                  </>
                )}
              </EntryRow>
            ))}
          </ul>
        )}
      </SectionCard>

      <SectionCard
        title={
          <span className="flex items-center gap-2">
            <Send className="h-4 w-4 text-[#C2410C] dark:text-orange-300" /> Needs follow-up with
            the institution ({needs_follow_up.length})
          </span>
        }
        noPad
      >
        {needs_follow_up.length === 0 ? (
          <EmptyState title="No failed or rejected cycle waiting for follow-up" />
        ) : (
          <ul className="divide-y divide-[#EEF2F5] dark:divide-slate-800">
            {needs_follow_up.map((entry) => (
              <EntryRow key={entry.cycle?.id} entry={entry} onOpen={onOpen}>
                {canManage && entry.cycle && (
                  <SmallButton
                    icon={<Send className="h-3.5 w-3.5" />}
                    onClick={() => {
                      setSuccess("");
                      setAsking(entry);
                    }}
                  >
                    Record correction request
                  </SmallButton>
                )}
                {canUpload && targetFor(entry) && (
                  <SmallButton
                    tone="primary"
                    icon={<Upload className="h-3.5 w-3.5" />}
                    onClick={() => onUpload(targetFor(entry)!)}
                  >
                    Upload corrected file
                  </SmallButton>
                )}
              </EntryRow>
            ))}
          </ul>
        )}
      </SectionCard>

      <SectionCard
        title={
          <span className="flex items-center gap-2">
            <Clock className="h-4 w-4 text-[#B45309] dark:text-amber-300" /> Waiting for a corrected
            file ({awaiting_correction.length})
          </span>
        }
        noPad
      >
        {awaiting_correction.length === 0 ? (
          <EmptyState title="No correction outstanding" />
        ) : (
          <ul className="divide-y divide-[#EEF2F5] dark:divide-slate-800">
            {awaiting_correction.map((entry) => (
              <EntryRow key={entry.cycle?.id} entry={entry} onOpen={onOpen}>
                {canUpload && targetFor(entry) && (
                  <SmallButton
                    tone="primary"
                    icon={<Upload className="h-3.5 w-3.5" />}
                    onClick={() => onUpload(targetFor(entry)!)}
                  >
                    Upload corrected file
                  </SmallButton>
                )}
              </EntryRow>
            ))}
          </ul>
        )}
      </SectionCard>

      {canManage && deciding && (
        <DecisionDialog
          {...deciding}
          approvalBlocked={makerCheckerEnabled === true && matchesUploader(deciding.entry)}
          onSaved={() =>
            completed(`${deciding.entry.item?.ref} ${deciding.decision.toLowerCase()}.`)
          }
          onClose={() => setDeciding(null)}
        />
      )}
      {asking && (
        <CorrectionDialog
          entry={asking}
          onSaved={() => completed("Correction request recorded.")}
          onClose={() => setAsking(null)}
        />
      )}
    </div>
  );
}

function EntryRow({
  entry,
  onOpen,
  children,
}: {
  entry: QueueEntry;
  onOpen: (requirementId: number) => void;
  children?: ReactNode;
}) {
  const [showChain, setShowChain] = useState(false);
  const cycle = entry.cycle;
  const overdue = cycle?.status === "Overdue";
  return (
    <li
      className={`px-6 py-4 space-y-2 ${overdue ? "bg-[#FDECEF]/50 dark:bg-red-950/20 shadow-[inset_3px_0_0_#DC3154]" : ""}`}
    >
      <div className="flex flex-wrap items-start gap-3">
        <div className="min-w-0 flex-1">
          <div className="text-sm font-semibold text-[#172033] dark:text-white">
            {entry.participant_name}
          </div>
          {entry.requirement ? (
            <button
              onClick={() => onOpen(entry.requirement!.id)}
              className="text-xs text-[#0F6F83] dark:text-cyan-300 hover:underline cursor-pointer text-left"
            >
              {entry.requirement.requirement_name}
              {cycle ? ` · ${cycle.period} cycle, due ${fmtDay(cycle.due_date)}` : ""}
            </button>
          ) : (
            <div className="text-xs text-[#5B6878] dark:text-slate-400">
              Not linked to a register requirement
            </div>
          )}
        </div>
        <div className="flex flex-wrap items-center gap-2">
          {cycle && <StatusPill status={cycle.status} />}
          {cycle && cycle.status !== "Approved" && (
            <span
              className={`text-[11px] ${overdue ? "text-[#B4233F] dark:text-rose-300 font-semibold" : "text-[#5B6878] dark:text-slate-400"}`}
            >
              {dueText(cycle.days_until_due, overdue)}
            </span>
          )}
          {entry.received_in_time === false && (
            <span className="text-[11px] font-semibold text-[#C2410C] dark:text-orange-300">
              Received after the due date
            </span>
          )}
          {entry.cycle_closed && (
            <span className="text-[11px] text-[#5B6878] dark:text-slate-400">
              Cycle already approved — this decides the file only
            </span>
          )}
        </div>
      </div>
      {showChain && entry.item ? (
        <VersionTimeline items={[...entry.chain].reverse().concat(entry.item)} />
      ) : entry.item ? (
        <ItemSummary item={entry.item} />
      ) : (
        <div className="text-xs text-[#5B6878] dark:text-slate-400">No file in this cycle.</div>
      )}
      {cycle?.correction_requested_at && (
        <div className="text-[11px] text-[#B45309] dark:text-amber-300">
          Corrected file requested {fmtDateTime(cycle.correction_requested_at)} by{" "}
          {cycle.correction_requested_by}
          {cycle.correction_note ? ` — “${cycle.correction_note}”` : ""}
        </div>
      )}
      {entry.chain.length > 0 && (
        <div>
          <button
            aria-expanded={showChain}
            onClick={() => setShowChain(!showChain)}
            className="inline-flex items-center gap-1 text-[11px] font-semibold text-[#0F6F83] dark:text-cyan-300 cursor-pointer"
          >
            <History className="h-3 w-3" /> Correction history ({entry.chain.length} earlier attempt
            {entry.chain.length === 1 ? "" : "s"})
          </button>
        </div>
      )}
      {children && <div className="flex flex-wrap gap-2 pt-1">{children}</div>}
    </li>
  );
}

function DecisionDialog({
  approvalBlocked,
  entry,
  decision,
  onSaved,
  onClose,
}: {
  entry: QueueEntry;
  decision: "Approved" | "Rejected";
  approvalBlocked: boolean;
  onSaved: () => void;
  onClose: () => void;
}) {
  const meta = useComplianceMeta();
  const min = Math.max(20, meta.data?.min_rejection_reason ?? 20);
  const [notes, setNotes] = useState("");
  const [reason, setReason] = useState("");
  const reasonLength = Array.from(reason.trim()).length;
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [formError, setFormError] = useState<string | null>(null);
  const save = useMutation({
    mutationFn: () =>
      api.put(reviewPath(entry), { decision, notes, rejection_reason: reason.trim() }),
    onSuccess: () => {
      onSaved();
      onClose();
    },
    onError: (e) => {
      const { fields, message } = formErrors(e, ["rejection_reason", "notes"]);
      setErrors(fields);
      setFormError(message);
    },
  });
  const rejecting = decision === "Rejected";

  function submit() {
    if (!rejecting && approvalBlocked) return;
    const local: Record<string, string> = {};
    if (rejecting && reasonLength < min)
      local.rejection_reason = `Give a rejection reason of at least ${min} characters.`;
    setErrors(local);
    setFormError(null);
    if (Object.keys(local).length === 0) save.mutate();
  }

  return (
    <Modal
      title={`${rejecting ? "Reject" : "Approve"} ${entry.item?.ref}`}
      subtitle={`${entry.participant_name}${entry.requirement ? ` · ${entry.requirement.requirement_name}` : ""}${
        entry.cycle ? ` (${entry.cycle.period})` : ""
      }`}
      onClose={onClose}
      footer={
        <>
          <SecondaryButton onClick={onClose}>Cancel</SecondaryButton>
          {rejecting ? (
            <DangerButton
              onClick={submit}
              disabled={save.isPending}
              icon={<XCircle className="h-4 w-4" />}
            >
              {save.isPending ? "Saving…" : "Reject submission"}
            </DangerButton>
          ) : (
            <PrimaryButton
              onClick={submit}
              disabled={save.isPending || approvalBlocked}
              icon={<CheckCircle2 className="h-4 w-4" />}
            >
              {save.isPending ? "Saving…" : "Approve submission"}
            </PrimaryButton>
          )}
        </>
      }
    >
      <div role="alert">
        <FormError
          message={
            !rejecting && approvalBlocked ? "Another reviewer must approve this upload." : formError
          }
        />
      </div>
      {rejecting ? (
        <>
          <Field
            label="Rejection reason (required)"
            hint={
              <span
                id="reason-feedback"
                aria-live="polite"
                className={
                  errors.rejection_reason
                    ? "text-red-800 dark:text-red-300"
                    : "text-[#526174] dark:text-slate-300"
                }
              >
                {errors.rejection_reason ||
                  `${reasonLength}/${min} characters minimum, excluding surrounding spaces.`}
              </span>
            }
          >
            <textarea
              required
              aria-label="Rejection reason (required)"
              aria-describedby="reason-feedback"
              aria-invalid={!!errors.rejection_reason}
              rows={4}
              className={textareaCls}
              value={reason}
              onChange={(e) => {
                setReason(e.target.value);
                setErrors({ ...errors, rejection_reason: "" });
              }}
              placeholder="e.g. Totals do not reconcile with the settlement report for 3–4 October"
            />
          </Field>
          <Field label="Reviewer notes (optional)" error={errors.notes}>
            <textarea
              rows={2}
              className={textareaCls}
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
            />
          </Field>
        </>
      ) : (
        <>
          <Field label="Reviewer notes (optional)" error={errors.notes}>
            <textarea
              rows={3}
              className={textareaCls}
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
            />
          </Field>
          <p className="text-[11px] text-[#5B6878] dark:text-slate-400">
            Approving closes the {entry.cycle?.period ?? "current"} cycle
            {entry.requirement && entry.requirement.frequency !== "Ad hoc"
              ? ` and opens the next ${entry.requirement.frequency.toLowerCase()} cycle with its due date calculated from the frequency.`
              : "."}
          </p>
        </>
      )}
    </Modal>
  );
}

function CorrectionDialog({
  entry,
  onSaved,
  onClose,
}: {
  entry: QueueEntry;
  onSaved: () => void;
  onClose: () => void;
}) {
  const [note, setNote] = useState("");
  const [error, setError] = useState<string | null>(null);
  const save = useMutation({
    mutationFn: () =>
      api.post(`/compliance/cycles/${entry.cycle?.id}/request-correction`, { note }),
    onSuccess: () => {
      onSaved();
      onClose();
    },
    onError: (e) => setError(formErrors(e, []).message),
  });
  return (
    <Modal
      title="Record correction request"
      subtitle={`${entry.participant_name} · ${entry.requirement?.requirement_name ?? ""} (${entry.cycle?.period ?? ""})`}
      onClose={onClose}
      footer={
        <>
          <SecondaryButton onClick={onClose}>Cancel</SecondaryButton>
          <PrimaryButton
            onClick={() => save.mutate()}
            disabled={save.isPending}
            icon={<Send className="h-4 w-4" />}
          >
            {save.isPending ? "Saving…" : "Mark Pending Correction"}
          </PrimaryButton>
        </>
      }
    >
      <div role="alert">
        <FormError message={error} />
      </div>
      <p className="text-xs text-[#526174] dark:text-slate-300">
        Record that you have asked the institution — offline, by phone or email — for a corrected
        file (§6.4 step 3). The cycle moves to Pending Correction until the corrected file is
        uploaded.
      </p>
      <Field label="How was the institution contacted? (optional)">
        <textarea
          rows={3}
          className={textareaCls}
          value={note}
          onChange={(e) => setNote(e.target.value)}
          placeholder="e.g. Emailed the error report to the operations contact"
        />
      </Field>
    </Modal>
  );
}
