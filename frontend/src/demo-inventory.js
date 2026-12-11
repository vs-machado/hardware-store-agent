export const products = [
  {
    code: "001024",
    name: "Fita veda rosca 18 mm × 10 m",
    price: 5.9,
    quantity: 42,
    unit: "un.",
    keyword: "veda rosca",
  },
  {
    code: "001058",
    name: "Trena 5 m × 19 mm",
    price: 29.9,
    quantity: 17,
    unit: "un.",
    keyword: "trena",
  },
  {
    code: "001109",
    name: "Chave Phillips PH2",
    price: 19.5,
    quantity: 8,
    unit: "un.",
    keyword: "phillips",
  },
  {
    code: "001207",
    name: "Bucha de nylon 8 mm",
    price: 0.48,
    quantity: 0,
    unit: "un.",
    keyword: "bucha",
  },
  {
    code: "001235",
    name: "Lixa para madeira grão 120",
    price: 3.25,
    quantity: 34,
    unit: "un.",
    keyword: "lixa",
  },
  {
    code: "001412",
    name: "Alicate universal 8 pol.",
    price: 57.9,
    quantity: 0,
    unit: "un.",
    keyword: "alicate",
  },
];

export const snapshotDate = new Intl.DateTimeFormat("pt-BR", {
  dateStyle: "short",
  timeZone: "UTC",
}).format(new Date("2026-12-08T00:00:00Z"));

export const formatPrice = new Intl.NumberFormat("pt-BR", {
  style: "currency",
  currency: "BRL",
}).format;

export const formatNumber = new Intl.NumberFormat("pt-BR").format;

export function searchText(value) {
  return value.normalize("NFD").replace(/\p{M}/gu, "").toLowerCase().trim();
}
