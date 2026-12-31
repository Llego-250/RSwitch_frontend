import type { ReactNode } from "react";
import { useDialogFocus } from "@/hooks/useDialogFocus";

/** Render it only while it is open. */
export function Dialog({
  labelledBy,
  onClose,
  role = "dialog",
  className,
  children,
}: {
  labelledBy: string;
  onClose: () => void;
  role?: "dialog" | "alertdialog";
  className: string;
  children: ReactNode;
}) {
  const ref = useDialogFocus<HTMLDivElement>(onClose);
  return (
    <div
      ref={ref}
      role={role}
      aria-modal="true"
      aria-labelledby={labelledBy}
      tabIndex={-1}
      className={`${className} focus:outline-none`}
    >
      {children}
    </div>
  );
}
