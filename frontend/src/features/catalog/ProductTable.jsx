import { ArrowDown, ArrowUp, ArrowUpDown } from "lucide-react";
import { formatNumber, formatPrice } from "../../shared/format.js";
import { Availability, ProductIcon } from "../../shared/Product.jsx";

const columns = [
  { key: "name", label: "Produto", style: "text-left" },
  { key: "code", label: "Código", style: "hidden text-left md:table-cell" },
  { key: "price", label: "Preço", style: "text-right" },
  {
    key: "quantity",
    label: "Estoque",
    style: "hidden text-right md:table-cell",
  },
];

function SortHeader({ column, sort, onSort }) {
  const active = sort.key === column.key;
  const direction = sort.ascending ? "ascending" : "descending";
  const Icon = !active ? ArrowUpDown : sort.ascending ? ArrowUp : ArrowDown;
  return (
    <th
      className={column.style}
      scope="col"
      aria-sort={active ? direction : undefined}
    >
      <button
        className={`inline-flex items-center gap-1.5 text-[13px] hover:text-accent focus-visible:-outline-offset-2 ${active ? "text-accent" : ""}`}
        type="button"
        onClick={() => onSort(column.key)}
      >
        {column.label} <Icon size={14} />
      </button>
    </th>
  );
}

function ProductRow({ product }) {
  return (
    <tr className="grid grid-cols-[1fr_auto] items-center gap-x-2 gap-y-1 border-t border-rule py-3 hover:bg-tint/50 md:table-row">
      <th scope="row" className="font-medium md:w-2/5">
        <div className="flex items-center gap-2.5 md:gap-3.5">
          <ProductIcon code={product.code} />
          <span>
            {product.name}
            <small className="block text-xs font-normal text-muted md:hidden">
              {product.code}
            </small>
          </span>
        </div>
      </th>
      <td className="hidden text-muted md:table-cell">{product.code}</td>
      <td className="font-semibold text-right whitespace-nowrap">
        {formatPrice(product.price)}
      </td>
      <td className="col-start-2 row-start-2 font-semibold text-right whitespace-nowrap max-md:text-muted">
        {formatNumber(product.quantity)} {product.unit}
      </td>
      <td className="col-start-1 row-start-2 max-md:pl-13">
        <Availability quantity={product.quantity} />
      </td>
    </tr>
  );
}

export function ProductTable({ products, sort, onSort }) {
  return (
    <div className="panel overflow-x-auto max-md:px-2">
      <table
        className="w-full text-left text-[13px] tabular-nums md:min-w-[650px] md:text-sm"
        aria-label="Catálogo de estoque"
      >
        <thead className="bg-soft text-[13px] text-muted [&_th]:font-medium md:[&_th]:px-4 lg:[&_th]:px-6">
          <tr className="max-md:flex max-md:justify-between max-md:px-1">
            {columns.map((column) => (
              <SortHeader
                key={column.key}
                column={column}
                sort={sort}
                onSort={onSort}
              />
            ))}
            <th scope="col" className="hidden md:table-cell">
              Status
            </th>
          </tr>
        </thead>
        <tbody className="md:[&_:is(td,th)]:px-4 md:[&_:is(td,th)]:py-3 lg:[&_:is(td,th)]:px-6">
          {products.map((product) => (
            <ProductRow product={product} key={product.code} />
          ))}
        </tbody>
      </table>
    </div>
  );
}
