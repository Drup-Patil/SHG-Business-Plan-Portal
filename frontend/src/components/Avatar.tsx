import { avatarGradient, initials } from "@/lib/avatar";
import { cn } from "@/lib/utils";

export function Avatar({ name, className }: { name: string; className?: string }) {
  return (
    <span aria-hidden className={cn("flex h-12 w-12 shrink-0 items-center justify-center rounded-full bg-gradient-to-br font-display text-lg font-bold text-white shadow-sm", avatarGradient(name), className)}>
      {initials(name)}
    </span>
  );
}
