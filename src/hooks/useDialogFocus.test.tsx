import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { useState } from "react";
import { expect, it } from "vitest";
import { useDialogFocus } from "./useDialogFocus";

function Dialog({ onClose }: { onClose: () => void }) {
  const ref = useDialogFocus<HTMLDivElement>(onClose);
  return (
    <div role="dialog" aria-label="Example" tabIndex={-1} ref={ref}>
      <button onClick={onClose}>First</button>
      <button disabled>Disabled</button>
      <button>Last</button>
    </div>
  );
}

function Page() {
  const [open, setOpen] = useState(false);
  return (
    <>
      <button onClick={() => setOpen(true)}>Open</button>
      {open && <Dialog onClose={() => setOpen(false)} />}
      <button>Behind</button>
    </>
  );
}

const button = (name: string) => screen.getByRole("button", { name });

it("moves focus into the dialog and keeps Tab inside it", async () => {
  render(<Page />);
  await userEvent.click(button("Open"));
  expect(screen.getByRole("dialog")).toHaveFocus();

  await userEvent.tab();
  expect(button("First")).toHaveFocus();
  await userEvent.tab({ shift: true });
  expect(button("Last")).toHaveFocus();
  await userEvent.tab();
  expect(button("First")).toHaveFocus();
});

it("closes on Escape and returns focus to where it was", async () => {
  render(<Page />);
  await userEvent.click(button("Open"));
  await userEvent.keyboard("{Escape}");
  expect(screen.queryByRole("dialog")).toBeNull();
  expect(button("Open")).toHaveFocus();
});
