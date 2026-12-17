import { useEffect, useState, useSyncExternalStore } from "react";
import { SidebarProvider } from "@/components/ui/sidebar";
import { CatalogPage } from "../features/catalog/CatalogPage.jsx";
import { ChatPage } from "../features/chat/ChatPage.jsx";
import { EnrichmentPage } from "../features/enrichment/EnrichmentPage.jsx";
import { InventoryImportPage } from "../features/inventory-import/InventoryImportPage.jsx";
import { AppHeader, AppSidebar } from "./AppHeader.jsx";

const titles = {
  enrichment: "Enriquecimento de produtos",
  catalog: "Estoque",
  import: "Importar estoque",
  chat: "Chat de balcão",
};

function currentView() {
  if (window.location.hash === "#enriquecimento") return "enrichment";
  if (window.location.hash === "#estoque") return "catalog";
  if (window.location.hash === "#importar") return "import";
  return "chat";
}

function subscribe(onChange) {
  window.addEventListener("hashchange", onChange);
  return () => window.removeEventListener("hashchange", onChange);
}

export function App() {
  const [historyContainer, setHistoryContainer] = useState(null);
  const view = useSyncExternalStore(subscribe, currentView);
  useEffect(() => {
    document.title = `${titles[view]} | ÉFácil Ferragista`;
  }, [view]);

  return (
    <SidebarProvider style={{ "--sidebar-width": "14.5rem" }}>
      <AppSidebar view={view} historyRef={setHistoryContainer} />
      <div
        className={`flex min-w-0 flex-1 flex-col ${view === "chat" ? "h-dvh" : ""}`}
      >
        <AppHeader view={view} />
        {view === "catalog" && <CatalogPage />}
        {view === "enrichment" && <EnrichmentPage />}
        {view === "import" && <InventoryImportPage />}
        {/* Keep the in-memory conversations alive across page changes. */}
        <div className="min-h-0 min-w-0 flex-1" hidden={view !== "chat"}>
          <ChatPage historyContainer={historyContainer} />
        </div>
      </div>
    </SidebarProvider>
  );
}
