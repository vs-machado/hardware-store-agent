export const formatPrice = new Intl.NumberFormat("pt-BR", {
  style: "currency",
  currency: "BRL",
}).format;

export const formatNumber = new Intl.NumberFormat("pt-BR").format;

const snapshotDateFormat = new Intl.DateTimeFormat("pt-BR", {
  dateStyle: "short",
  timeZone: "UTC",
});

export function formatSnapshotDate(value) {
  return snapshotDateFormat.format(new Date(value));
}

export function searchText(value) {
  return value.normalize("NFD").replace(/\p{M}/gu, "").toLowerCase().trim();
}
