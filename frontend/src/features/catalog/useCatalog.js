import { useMemo, useState } from "react";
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
  const search = searchText(query);
  const results = useMemo(
    () =>
      products.filter((product) =>
        searchText(
          `${product.code} ${product.name} ${product.gtin ?? ""}`,
        ).includes(search),
      ),
    [products, search],
  );
  const matches = useMemo(
    () => results.filter(filter.accepts),
    [results, filter],
  );

  function reset() {
    setQuery("");
    setFilter(availabilityFilters[0]);
  }

  const filters = availabilityFilters.map((option) => ({
    id: option.id,
    label: option.label,
    count: results.filter(option.accepts).length,
  }));
  function selectFilter(id) {
    setFilter(availabilityFilters.find((option) => option.id === id));
  }
  return {
    query,
    setQuery,
    filters,
    matches,
    selected: filter.id,
    selectFilter,
    reset,
  };
}
