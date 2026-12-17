import { Search, SlidersHorizontal } from "lucide-react";
import { Button } from "@/components/ui/button";
import {
  DropdownMenu,
  DropdownMenuCheckboxItem,
  DropdownMenuContent,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { Input } from "@/components/ui/input";
import { TabsList, TabsTrigger } from "@/components/ui/tabs";
import { formatNumber } from "../../shared/format.js";

export function CatalogFilters({ filters, query, onQueryChange, table }) {
  return (
    <div className="flex flex-wrap items-center justify-between gap-3">
      <TabsList
        aria-label="Disponibilidade"
        className="max-sm:w-full max-sm:h-11"
      >
        {filters.map(({ id, label, count }) => (
          <TabsTrigger
            value={id}
            key={id}
            className="gap-2 px-3 text-[13px] data-[state=active]:bg-card data-[state=active]:text-primary max-sm:px-1 max-sm:text-xs"
          >
            {label}
            <span className="text-xs tabular-nums text-muted-foreground max-[380px]:hidden">
              {formatNumber(count)}
            </span>
          </TabsTrigger>
        ))}
      </TabsList>
      <div className="flex grow items-center justify-end gap-2 sm:grow-0">
        <div className="relative w-full sm:w-64">
          <Search className="pointer-events-none absolute top-1/2 left-3 size-4 -translate-y-1/2 text-muted-foreground" />
          <Input
            aria-label="Buscar produto"
            className="bg-card pl-9"
            type="search"
            placeholder="Buscar por nome, código ou GTIN"
            value={query}
            onChange={(event) => onQueryChange(event.currentTarget.value)}
          />
        </div>
        <DropdownMenu>
          <DropdownMenuTrigger asChild>
            <Button variant="outline" className="max-md:hidden">
              <SlidersHorizontal />
              Colunas
            </Button>
          </DropdownMenuTrigger>
          <DropdownMenuContent align="end">
            <DropdownMenuLabel>Colunas visíveis</DropdownMenuLabel>
            <DropdownMenuSeparator />
            {table
              .getAllLeafColumns()
              .filter((column) => column.getCanHide())
              .map((column) => (
                <DropdownMenuCheckboxItem
                  key={column.id}
                  checked={column.getIsVisible()}
                  onCheckedChange={(value) => column.toggleVisibility(value)}
                  onSelect={(event) => event.preventDefault()}
                >
                  {column.columnDef.header}
                </DropdownMenuCheckboxItem>
              ))}
          </DropdownMenuContent>
        </DropdownMenu>
      </div>
    </div>
  );
}
