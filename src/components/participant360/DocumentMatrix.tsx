import { STATUS_STYLE, fmtDay, type DocumentRow } from "@/lib/compliance";
import { Empty, Pill } from "./ui";

const COLUMNS = ["Document", "Status", "Expiry date", "Latest review"];

function expiryText({ expiry_date, document }: DocumentRow) {
  if (expiry_date) return fmtDay(expiry_date);
  return document ? "No expiry" : "Not on file";
}

export function DocumentMatrix({ documents }: { documents: DocumentRow[] }) {
  if (!documents.length) return <Empty>No document type is required yet.</Empty>;
  return (
    <div tabIndex={0} className="overflow-x-auto">
      <table className="w-full text-xs">
        <thead className="text-[10px] uppercase tracking-wide text-[#526174] dark:text-slate-400">
          <tr>
            {COLUMNS.map((column) => (
              <th key={column} className="py-2 pr-3 text-left font-semibold">
                {column}
              </th>
            ))}
          </tr>
        </thead>
        <tbody className="divide-y divide-[#EEF2F5] dark:divide-slate-800">
          {documents.map((d) => (
            <tr key={d.doc_type_id}>
              <td className="py-2 pr-3 font-semibold text-[#172033] dark:text-slate-100">
                {d.doc_type}{" "}
                {d.is_critical && <Pill className={STATUS_STYLE["Expiring Soon"]}>Critical</Pill>}
              </td>
              <td className="py-2 pr-3">
                <Pill className={STATUS_STYLE[d.expiry_status] ?? STATUS_STYLE.Pending}>
                  {d.expiry_status}
                </Pill>
              </td>
              <td className="py-2 pr-3 whitespace-nowrap">{expiryText(d)}</td>
              <td className="py-2">{d.latest_upload?.review_status || "—"}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
