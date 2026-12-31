import { useMutation, useQueryClient } from "@tanstack/react-query";
import { FileDown } from "lucide-react";
import { PrimaryButton } from "@/components/AppShell";
import { api, errorMessage } from "@/lib/api";
import { downloadRun, useReportCatalog, waitForRun, type ReportRun } from "@/lib/reports";

const AUDIT_PACK = "participant_audit_pack";

async function exportAuditPack(participantId: number) {
  const queued = await api.post<ReportRun>("/reports/generate", {
    report: AUDIT_PACK,
    format: "pdf",
    filters: { participant_id: participantId },
  });
  const run = await waitForRun(queued.id);
  if (run.status === "Failed") throw new Error(run.error || "The audit pack could not be created.");
  if (run.status !== "Completed")
    throw new Error("The audit pack is still being prepared. Find it in Reports shortly.");
  await downloadRun(run);
}

export function ExportAuditPackButton({ participantId }: { participantId: number }) {
  const catalog = useReportCatalog();
  const queryClient = useQueryClient();
  const exporting = useMutation({
    mutationFn: () => exportAuditPack(participantId),
    onSettled: () => queryClient.invalidateQueries({ queryKey: ["reports", "history"] }),
  });
  const allowed = catalog.data?.types.some((t) => t.key === AUDIT_PACK && t.can_generate);
  if (!allowed) return null;

  return (
    <div className="flex flex-col items-end gap-1">
      <PrimaryButton
        icon={<FileDown className="h-4 w-4" />}
        onClick={() => exporting.mutate()}
        disabled={exporting.isPending}
      >
        {exporting.isPending ? "Preparing…" : "Export audit pack"}
      </PrimaryButton>
      {exporting.error && (
        <p
          role="alert"
          className="max-w-56 text-[11px] font-medium text-[#991B1B] dark:text-rose-300"
        >
          {errorMessage(exporting.error)}
        </p>
      )}
    </div>
  );
}
