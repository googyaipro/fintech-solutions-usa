import { useEffect, useRef } from "react";
import type { ReactNode } from "react";

interface NativeDialogProps {
  id: string;
  title: string;
  closeLabel: string;
  children: ReactNode;
}

/**
 * Accessible modal <dialog> following GoogleChrome/modern-web-guidance:
 * - Native closedby="any" light-dismiss with bounding-box pointer fallback.
 * - No redundant role="dialog", aria-modal, or manual focus traps.
 * - Cleans dialog.returnValue on close event.
 */
export function NativeDialog({ id, title, closeLabel, children }: NativeDialogProps) {
  const dialogRef = useRef<HTMLDialogElement>(null);
  const titleId = `${id}-title`;

  useEffect(() => {
    const dialog = dialogRef.current;
    if (!dialog) return;

    const handleClose = () => {
      dialog.returnValue = "";
    };
    dialog.addEventListener("close", handleClose);

    if ("closedBy" in HTMLDialogElement.prototype) {
      return () => dialog.removeEventListener("close", handleClose);
    }

    let pressedOutside = false;
    const isOutside = (e: PointerEvent) => {
      const rect = dialog.getBoundingClientRect();
      return (
        e.clientX < rect.left ||
        e.clientX > rect.right ||
        e.clientY < rect.top ||
        e.clientY > rect.bottom
      );
    };

    const onPointerDown = (e: PointerEvent) => {
      pressedOutside = isOutside(e);
    };
    const onPointerUp = (e: PointerEvent) => {
      if (pressedOutside && isOutside(e)) {
        dialog.close();
      }
      pressedOutside = false;
    };

    dialog.addEventListener("pointerdown", onPointerDown);
    dialog.addEventListener("pointerup", onPointerUp);

    return () => {
      dialog.removeEventListener("close", handleClose);
      dialog.removeEventListener("pointerdown", onPointerDown);
      dialog.removeEventListener("pointerup", onPointerUp);
    };
  }, []);

  return (
    <dialog
      ref={dialogRef}
      id={id}
      aria-labelledby={titleId}
      {...({ closedby: "any" } as Record<string, string>)}
    >
      <div className="flex items-start justify-between gap-4 mb-4">
        <h1 id={titleId} className="text-lg font-bold leading-snug">
          {title}
        </h1>
        <button
          type="button"
          {...({ commandfor: id, command: "close" } as Record<string, string>)}
          className="px-2.5 py-1 rounded-lg themed-muted text-xs font-semibold hover:opacity-80 cursor-pointer"
        >
          {closeLabel}
        </button>
      </div>
      {children}
    </dialog>
  );
}
