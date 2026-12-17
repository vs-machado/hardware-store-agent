import {
  flexRender,
  getCoreRowModel,
  getSortedRowModel,
  useReactTable,
} from "@tanstack/react-table";
import { ArrowDown, ArrowUp, ArrowUpDown } from "lucide-react";
import { useState } from "react";
import { Button } from "@/components/ui/button";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { useIsMobile } from "@/hooks/use-mobile";
import { formatNumber, formatPrice } from "../../shared/format.js";
import { Availability, ProductIcon } from "../../shared/Product.jsx";

const columns = [
  {
    accessorKey: "name",
    header: "Produto",
    enableHiding: false,
    sortingFn: (a, b) =>
      a.original.name.localeCompare(b.original.name, "pt-BR"),
    cell: ({ row }) => (
      <div className="flex items-center gap-3">
        <ProductIcon />
        <span className="min-w-0 wrap-anywhere">
          {row.original.name}
          <small className="block text-xs font-normal text-muted-foreground md:hidden">
            {row.original.code}
          </small>
        </span>
      </div>
    ),
  },
  {
    accessorKey: "code",
    header: "Código",
    meta: { className: "hidden md:table-cell text-muted-foreground" },
  },
  {
    id: "price",
    accessorFn: (product) => Number(product.price),
    header: "Preço",
    meta: { className: "text-right font-medium" },
    cell: ({ getValue }) => formatPrice(getValue()),
  },
  {
    id: "quantity",
    accessorFn: (product) => Number(product.quantity),
    header: "Estoque",
    meta: {
      className:
        "text-right max-md:col-start-2 max-md:row-start-2 max-md:text-muted-foreground",
    },
    cell: ({ row }) => (
      <>
        {formatNumber(row.original.quantity)} {row.original.unit}
      </>
    ),
  },
  {
    id: "status",
    header: "Status",
    enableSorting: false,
    cell: ({ row }) => <Availability quantity={row.original.quantity} />,
    meta: {
      className: "max-md:col-start-1 max-md:row-start-2 max-md:pl-15",
    },
  },
];

const mobileColumns = { code: false };

export function useProductTable(data) {
  const mobile = useIsMobile();
  const [visibility, setVisibility] = useState({});
  return useReactTable({
    data,
    columns,
    getRowId: (product) => product.code,
    state: { columnVisibility: mobile ? mobileColumns : visibility },
    onColumnVisibilityChange: setVisibility,
    initialState: { sorting: [{ id: "code", desc: false }] },
    enableSortingRemoval: false,
    enableMultiSort: false,
    sortDescFirst: false,
    getCoreRowModel: getCoreRowModel(),
    getSortedRowModel: getSortedRowModel(),
  });
}

function SortHeader({ column }) {
  const order = column.getIsSorted();
  const Icon = !order ? ArrowUpDown : order === "asc" ? ArrowUp : ArrowDown;
  return (
    <TableHead
      scope="col"
      className={`text-xs text-muted-foreground ${column.columnDef.meta?.className ?? ""} ${["status", "quantity"].includes(column.id) ? "max-md:hidden" : ""}`}
      aria-sort={
        order ? (order === "asc" ? "ascending" : "descending") : undefined
      }
    >
      {column.getCanSort() ? (
        <Button
          variant="ghost"
          size="sm"
          className={`-mx-2 text-[13px] ${order ? "text-foreground" : ""}`}
          onClick={column.getToggleSortingHandler()}
        >
          {column.columnDef.header} <Icon className="size-3.5" />
        </Button>
      ) : (
        column.columnDef.header
      )}
    </TableHead>
  );
}

export function ProductTable({ table }) {
  return (
    <div className="panel overflow-hidden">
      <Table
        aria-label="Catálogo de estoque"
        className="text-left tabular-nums max-md:text-[13px] [&_th]:px-3 md:[&_td]:px-4 md:[&_th]:px-4"
      >
        <TableHeader className="bg-muted/70">
          <TableRow className="max-md:flex max-md:justify-between">
            {table.getVisibleLeafColumns().map((column) => (
              <SortHeader column={column} key={column.id} />
            ))}
          </TableRow>
        </TableHeader>
        <TableBody>
          {table.getRowModel().rows.map((row) => (
            <TableRow
              key={row.id}
              className="max-md:grid max-md:grid-cols-[1fr_auto] max-md:items-center max-md:gap-y-1 max-md:py-3"
            >
              {row.getVisibleCells().map((cell) => {
                const content = flexRender(
                  cell.column.columnDef.cell,
                  cell.getContext(),
                );
                return cell.column.id === "name" ? (
                  <TableHead
                    key={cell.id}
                    scope="row"
                    className="h-auto py-0 whitespace-normal md:py-3"
                  >
                    {content}
                  </TableHead>
                ) : (
                  <TableCell
                    key={cell.id}
                    className={`max-md:py-0 ${cell.column.columnDef.meta?.className ?? ""}`}
                  >
                    {content}
                  </TableCell>
                );
              })}
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </div>
  );
}
