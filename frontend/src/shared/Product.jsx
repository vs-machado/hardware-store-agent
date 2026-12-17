import { Package } from "lucide-react";

import { StatusBadge } from "./StatusBadge.jsx";

export function ProductIcon() {
  return (
    <span
      className="grid size-9 shrink-0 place-items-center rounded-[10px] bg-muted/50 saturate-75"
      aria-hidden="true"
    >
      <Package />
    </span>
  );
}

export function Availability({ quantity }) {
  const available = quantity > 0;
  return (
    <StatusBadge tone={available ? "positive" : "negative"}>
      {available ? "Disponível" : "Indisponível"}
    </StatusBadge>
  );
}
