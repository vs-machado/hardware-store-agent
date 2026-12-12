import { clsx } from "clsx";
import { twMerge } from "tailwind-merge";

// Adapted from shadcn/ui's New York Badge.
export function Badge({ className, ...props }) {
  return (
    <span
      data-slot="badge"
      className={twMerge(
        clsx(
          "inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-xs font-medium whitespace-nowrap",
          className,
        ),
      )}
      {...props}
    />
  );
}
