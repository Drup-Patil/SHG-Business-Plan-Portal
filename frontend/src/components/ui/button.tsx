import { forwardRef, type ButtonHTMLAttributes } from "react";
import { Slot } from "@radix-ui/react-slot";
import { cva, type VariantProps } from "class-variance-authority";
import { cn } from "@/lib/utils";

export const buttonVariants = cva(
  "relative inline-flex select-none items-center justify-center gap-2 rounded-xl font-semibold transition duration-200 active:scale-[.97] disabled:pointer-events-none disabled:opacity-55 focus-visible:outline-none focus-visible:ring-4 focus-visible:ring-marigold-300/70",
  {
    variants: {
      variant: {
        primary: "bg-brand-grad text-white shadow-glow-brand shadow-inset hover:brightness-110 hover:-translate-y-px",
        accent: "bg-saffron-grad text-white shadow-glow shadow-inset hover:brightness-105 hover:-translate-y-px",
        outline: "border border-stone-200 bg-white text-ink shadow-sm hover:border-brand-300 hover:bg-brand-50/60",
        ghost: "text-ink-soft hover:bg-stone-900/5",
        danger: "border border-red-200 bg-white text-red-700 hover:bg-red-50",
        light: "glass text-white hover:bg-white/20",
        white: "bg-white text-brand-900 shadow-lg hover:-translate-y-px hover:shadow-xl",
      },
      size: {
        md: "min-h-touch px-5 text-base",
        lg: "min-h-[52px] px-6 text-base",
        icon: "h-12 w-12",
      },
    },
    defaultVariants: { variant: "primary", size: "md" },
  },
);

type Props = ButtonHTMLAttributes<HTMLButtonElement> & VariantProps<typeof buttonVariants> & { asChild?: boolean };

export const Button = forwardRef<HTMLButtonElement, Props>(({ className, variant, size, asChild, ...props }, ref) => {
  const Comp = asChild ? Slot : "button";
  return <Comp ref={ref} className={cn(buttonVariants({ variant, size }), className)} {...props} />;
});
Button.displayName = "Button";
