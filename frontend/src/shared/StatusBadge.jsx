import { Badge } from "@/components/ui/badge";

const tones = {
  neutral: "bg-muted text-muted-foreground",
  positive: "bg-emerald-50 text-emerald-800",
  negative: "bg-red-50 text-red-800",
  uncertain: "bg-amber-50 text-amber-900",
};

export function StatusBadge({ tone, children }) {
  return (
    <Badge
      variant="secondary"
      className={`h-6 w-34 gap-1.5 px-1 ${tones[tone]}`}
    >
      <span className="size-1.5 shrink-0 rounded-full bg-current opacity-80" />
      {children}
    </Badge>
  );
}
