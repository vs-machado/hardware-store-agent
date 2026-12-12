import { Slot } from "@radix-ui/react-slot";
import { cva } from "class-variance-authority";
import { twMerge } from "tailwind-merge";

// Adapted from shadcn/ui's New York Button.
const buttonVariants = cva(
  "inline-flex min-h-11 items-center justify-center gap-2 rounded-xl px-4 py-2.5 text-sm font-semibold transition-colors disabled:cursor-not-allowed disabled:bg-rule disabled:text-muted",
  {
    variants: {
      variant: {
        default: "bg-accent text-white shadow-sm hover:bg-blue-800",
        outline: "border border-line bg-white text-ink hover:bg-tint",
      },
    },
    defaultVariants: { variant: "default" },
  },
);

export function Button({ asChild = false, variant, className, ...props }) {
  const Component = asChild ? Slot : "button";
  return (
    <Component
      data-slot="button"
      className={twMerge(buttonVariants({ variant }), className)}
      {...props}
    />
  );
}
