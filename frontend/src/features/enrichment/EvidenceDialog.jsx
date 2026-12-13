import { FileSearch } from "lucide-react";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog";

export function EvidenceDialog({ row }) {
  return (
    <Dialog>
      <DialogTrigger asChild>
        <Button
          type="button"
          size="sm"
          variant="ghost"
          className="-ml-2 text-primary"
        >
          <FileSearch />
          Ver evidências
        </Button>
      </DialogTrigger>
      <DialogContent className="max-h-[85dvh] overflow-y-auto wrap-anywhere">
        <DialogHeader className="text-left">
          <DialogTitle>Evidências do produto</DialogTitle>
          <DialogDescription>
            {row.name} · Cód. {row.code}
          </DialogDescription>
        </DialogHeader>
        {row.status === "candidate" && (
          <p className="rounded-md bg-amber-50 px-3 py-2 text-sm text-amber-900">
            Correspondência não confirmada.
          </p>
        )}
        <figure className="space-y-2 text-sm">
          {row.source && (
            <figcaption className="font-medium">{row.source}</figcaption>
          )}
          {row.excerpt && (
            <blockquote className="border-l-2 border-primary/40 pl-3 leading-6">
              {row.excerpt}
            </blockquote>
          )}
        </figure>
      </DialogContent>
    </Dialog>
  );
}
