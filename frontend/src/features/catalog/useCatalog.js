import { useState } from "react";
import { searchText } from "../../shared/format.js";

const availabilityFilters = [
  { id: "all", label: "Todos", accepts: () => true },
  {
    id: "available",
    label: "Disponíveis",
    accepts: (product) => product.quantity > 0,
  },
  {
    id: "unavailable",
    label: "Indisponíveis",
    accepts: (product) => product.quantity <= 0,
  },
];

export function useCatalog(products) {
  const [query, setQuery] = useState("");
  const [filter, setFilter] = useState(availabilityFilters[0]);
  const [sort, setSort] = useState({ key: "code", ascending: true });
  const search = searchText(query);
  const results = products.filter((product) =>
    searchText(`${product.code} ${product.name}`).includes(search),
  );
  const matches = results.filter(filter.accepts).sort((a, b) => {
    const x = a[sort.key];
    const y = b[sort.key];
    const order = typeof x === "string" ? x.localeCompare(y, "pt-BR") : x - y;
    return sort.ascending ? order : -order;
  });

  function sortBy(key) {
    setSort({ key, ascending: sort.key !== key || !sort.ascending });
  }

  function reset() {
    setQuery("");
    setFilter(availabilityFilters[0]);
  }

  const filters = availabilityFilters.map((option) => ({
    id: option.id,
    label: option.label,
    count: results.filter(option.accepts).length,
    selected: filter === option,
    select: () => setFilter(option),
  }));
  return { query, setQuery, filters, matches, sort, sortBy, reset };
}
