import type { ReactNode } from "react";
import * as D from "@radix-ui/react-dialog";
import { useTranslation } from "react-i18next";
import { AlertTriangle } from "lucide-react";
import { Button } from "./button";

/** Big, clear yes/no dialog (replaces window.confirm). */
export function ConfirmDialog({ open, onOpenChange, title, body, confirmLabel, onConfirm, danger = true }: {
  open: boolean; onOpenChange: (o: boolean) => void; title: string; body?: ReactNode;
  confirmLabel: string; onConfirm: () => void; danger?: boolean;
}) {
  const { t } = useTranslation();
  return (
    <D.Root open={open} onOpenChange={onOpenChange}>
      <D.Portal>
        <D.Overlay className="fixed inset-0 z-50 bg-stone-950/50 backdrop-blur-sm data-[state=open]:animate-in data-[state=open]:fade-in-0" />
        <D.Content className="fixed left-1/2 top-1/2 z-50 w-[calc(100%-2rem)] max-w-md -translate-x-1/2 -translate-y-1/2 rounded-2xl bg-white p-6 shadow-lift data-[state=open]:animate-in data-[state=open]:zoom-in-95 data-[state=open]:fade-in-0">
          <div className="mb-4 flex items-start gap-3">
            <span className={`flex h-12 w-12 shrink-0 items-center justify-center rounded-full ${danger ? "bg-red-50 text-red-600" : "bg-brand-50 text-brand-700"}`}>
              <AlertTriangle className="h-6 w-6" aria-hidden />
            </span>
            <div>
              <D.Title className="font-display text-lg font-bold">{title}</D.Title>
              {body && <D.Description className="mt-1 text-stone-600">{body}</D.Description>}
            </div>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <D.Close asChild><Button variant="outline">{t("common.cancel")}</Button></D.Close>
            <Button variant={danger ? "danger" : "primary"} onClick={() => { onConfirm(); onOpenChange(false); }}>
              {confirmLabel}
            </Button>
          </div>
        </D.Content>
      </D.Portal>
    </D.Root>
  );
}
