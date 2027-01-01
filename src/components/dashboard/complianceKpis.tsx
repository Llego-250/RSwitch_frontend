import type { DocumentHealthData, PendingReviewsData } from "@/lib/dashboard";
import { Caption, Empty, Stat } from "./WidgetCard";

const plural = (n: number, word: string) => `${n} ${word}${n === 1 ? "" : "s"}`;

export function DocumentHealth({ data }: { data: DocumentHealthData }) {
  return (
    <div className="grid grid-cols-2 gap-4">
      <Stat value={data.expired} label="Expired" tone={data.expired ? "bad" : "good"} />
      <Stat value={data.missing} label="Missing" tone={data.missing ? "bad" : "good"} />
      <Stat
        value={data.expiring_30}
        label="Expiring in 30 days"
        tone={data.expiring_30 ? "warn" : "default"}
      />
      <Stat value={data.expiring_60} label="Expiring in 60 days" />
    </div>
  );
}

export function PendingReviews({ data }: { data: PendingReviewsData }) {
  if (!data.count) return <Empty>No file is waiting for a decision.</Empty>;
  return (
    <div>
      <Stat value={data.count} label="files waiting for a decision" tone="warn" />
      {data.oldest_days !== null && (
        <Caption>The oldest has waited {plural(data.oldest_days, "day")}.</Caption>
      )}
      {data.own_uploads > 0 && (
        <Caption>
          {data.own_uploads} uploaded by you {data.own_uploads === 1 ? "needs" : "need"} another
          reviewer.
        </Caption>
      )}
    </div>
  );
}
