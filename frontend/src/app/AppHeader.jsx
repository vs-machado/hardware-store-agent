import {
  Bolt,
  ChevronRight,
  FileUp,
  FlaskConical,
  MessageSquareText,
  Package,
  ScanSearch,
} from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Separator } from "@/components/ui/separator";
import {
  Sidebar,
  SidebarContent,
  SidebarGroup,
  SidebarGroupLabel,
  SidebarHeader,
  SidebarMenu,
  SidebarMenuButton,
  SidebarMenuItem,
  SidebarTrigger,
  useSidebar,
} from "@/components/ui/sidebar";

const sections = [
  {
    label: "Administração",
    items: [
      { id: "catalog", href: "#estoque", label: "Estoque", icon: Package },
      {
        id: "enrichment",
        href: "#enriquecimento",
        label: "Enriquecimento",
        icon: ScanSearch,
      },
      { id: "import", href: "#importar", label: "Importar", icon: FileUp },
    ],
  },
  {
    label: "Atendimento",
    items: [
      { id: "chat", href: "#chat", label: "Chat", icon: MessageSquareText },
    ],
  },
];

export function AppSidebar({ view, historyRef }) {
  const { setOpenMobile, isMobile, open } = useSidebar();
  return (
    <Sidebar collapsible="icon">
      <SidebarHeader className="h-14 justify-center">
        <div className="flex items-center gap-2.5 px-1.5 group-data-[collapsible=icon]:px-0">
          <span className="grid size-8 shrink-0 place-items-center rounded-lg bg-primary text-primary-foreground">
            <Bolt size={21} />
          </span>
          <span className="text-base font-semibold tracking-tight whitespace-nowrap group-data-[collapsible=icon]:hidden">
            ÉFácil{" "}
            <span className="font-normal text-muted-foreground">
              Ferragista
            </span>
          </span>
        </div>
      </SidebarHeader>
      <SidebarContent>
        <nav aria-label="Navegação principal">
          {sections.map((section) => (
            <SidebarGroup key={section.label}>
              <SidebarGroupLabel>{section.label}</SidebarGroupLabel>
              <SidebarMenu>
                {section.items.map(({ id, href, label, icon: Icon }) => (
                  <SidebarMenuItem key={id}>
                    <SidebarMenuButton
                      asChild
                      isActive={view === id}
                      tooltip={label}
                      className="h-9 gap-3 text-muted-foreground data-[active=true]:[&_svg]:text-primary"
                    >
                      <a
                        href={href}
                        aria-current={view === id ? "page" : undefined}
                        onClick={() => setOpenMobile(false)}
                      >
                        <Icon />
                        <span>{label}</span>
                      </a>
                    </SidebarMenuButton>
                  </SidebarMenuItem>
                ))}
              </SidebarMenu>
            </SidebarGroup>
          ))}
        </nav>
        {view === "chat" && open && !isMobile && (
          <div ref={historyRef} className="min-h-0 flex-1" />
        )}
      </SidebarContent>
    </Sidebar>
  );
}

export function AppHeader({ view }) {
  const section = sections.find((group) =>
    group.items.some((item) => item.id === view),
  );
  const current = section.items.find((item) => item.id === view);
  return (
    <header className="flex h-14 shrink-0 items-center gap-1 border-b bg-card px-2 text-sm min-[360px]:gap-3 min-[360px]:px-3 sm:px-6">
      <SidebarTrigger className="size-8 max-md:size-11" />
      <Separator
        orientation="vertical"
        className="mr-1 max-[360px]:hidden data-[orientation=vertical]:h-4"
      />
      <span className="hidden items-center gap-3 text-muted-foreground sm:flex">
        {section.label}
        <ChevronRight size={14} />
      </span>
      <span className="truncate font-medium">{current.label}</span>
      <Badge
        variant="outline"
        className="ml-auto gap-1.5 text-muted-foreground"
      >
        <FlaskConical />
        Demonstração
      </Badge>
    </header>
  );
}
