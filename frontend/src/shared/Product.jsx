import { Package } from "lucide-react";

import { Badge } from "./ui/Badge.jsx";

// Illustrations are specific to the synthetic catalog.
const illustrations = {
  "001024": (
    <g transform="rotate(-15 24 24)">
      <path d="M7 21v10a16 8 0 0 0 32 0V21" fill="#c9e7f6" />
      <path d="M8 27c0 10 30 11 30 0" fill="none" stroke="#78b4ca" />
      <ellipse cx="23" cy="20" rx="16" ry="9" fill="#53a4d5" />
      <ellipse cx="23" cy="20" rx="9" ry="5" fill="#fff" />
      <path d="M15 22q7-6 16 0" stroke="#377caa" fill="none" />
    </g>
  ),
  "001058": (
    <>
      <path d="M18 31H4v5h22M4 30v8" fill="#ffda6d" />
      <path d="M8 31v3m4-3v2" />
      <path
        d="M14 32V20C14 5 40 3 41 20v12q0 5-5 5H19q-5 0-5-5Z"
        fill="#fabc41"
      />
      <path
        d="M14 29v5q0 3 5 3h17q5 0 5-5v-3h-4l-4 4H21l-3-4Z"
        fill="#344550"
      />
      <circle cx="28" cy="21" r="8" fill="#354650" />
      <circle cx="28" cy="21" r="4" fill="#fbd77b" />
    </>
  ),
  "001109": (
    <g transform="rotate(44 24 24)">
      <path d="M22 21v17l-1 4 3 4 3-4-1-4V21" fill="#c9dade" />
      <rect x="18" y="2" width="12" height="23" rx="5" fill="#f37852" />
      <path d="M18 20h12v4H18z" fill="#31434c" />
      <path d="M22 7v9m4-9v9" stroke="#9d422b" />
    </g>
  ),
  "001207": (
    <g transform="rotate(42 24 24)">
      <path d="M19 7h10v16l3-5-3 13-3 12h-4l-3-12-3-13 3 5Z" fill="#bbc9d1" />
      <path d="M24 22v21m-5-30h10m-10 4h10m-10 12h10m-9 5h8" />
      <rect x="16" y="5" width="16" height="5" rx="2" fill="#edf4f5" />
    </g>
  ),
  "001235": (
    <g transform="rotate(16 24 24)">
      <rect x="13" y="10" width="24" height="31" rx="1" fill="#f2cf97" />
      <rect x="10" y="6" width="24" height="31" rx="1" fill="#c67c51" />
      <path
        d="M15 12h14m-14 5h14m-14 5h14m-14 5h14m-14 5h14"
        stroke="#f9ca9d"
        strokeDasharray="1 4"
      />
    </g>
  ),
  "001412": (
    <g transform="rotate(30 24 24)">
      <path
        d="M14 42q10-15 8-22h4q-1 8 8 22m-20 0q-3-6 4-20l-2-9 6-9 2 8 2-8 6 9-2 9q7 14 4 20"
        fill="#b8ccd0"
      />
      <circle cx="24" cy="17" r="2.5" fill="#fff" />
      <path
        d="M17 25q-6 7-5 16l5 1q0-10 6-15Zm14 0q6 7 5 16l-5 1q0-10-6-15Z"
        fill="#3aafa3"
      />
    </g>
  ),
};

export function ProductIcon({ code }) {
  return (
    <span
      className="grid size-10.5 shrink-0 place-items-center rounded-[10px] bg-soft"
      aria-hidden="true"
    >
      {illustrations[code] ? (
        <svg
          className="size-8.5"
          viewBox="0 0 48 48"
          stroke="#2c3e46"
          strokeWidth="1.6"
          strokeLinejoin="round"
          strokeLinecap="round"
          fill="none"
        >
          <title>Produto</title>
          {illustrations[code]}
        </svg>
      ) : (
        <Package />
      )}
    </span>
  );
}

export function Availability({ quantity }) {
  const available = quantity > 0;
  return (
    <Badge
      className={
        available
          ? "bg-emerald-100 text-emerald-800"
          : "bg-rose-100 text-rose-800"
      }
    >
      <span className="size-1.5 rounded-full bg-current opacity-80" />
      {available ? "Disponível" : "Indisponível"}
    </Badge>
  );
}
