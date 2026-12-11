import { StrictMode, useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import { Catalog } from "./catalog.jsx";
import { Chat } from "./chat.jsx";
import { InventoryImport } from "./inventory-import.jsx";
import "./styles.css";

function currentView() {
  if (window.location.hash === "#chat") return "chat";
  if (window.location.hash === "#importar") return "import";
  return "catalog";
}

function App() {
  const [view, setView] = useState(currentView);

  useEffect(() => {
    function onHashChange() {
      setView(currentView());
    }
    window.addEventListener("hashchange", onHashChange);
    return () => window.removeEventListener("hashchange", onHashChange);
  }, []);

  return (
    <>
      <header className="site-header">
        <div className="header-content">
          <span className="brand">ÉFácil Ferragista</span>
          <nav className="main-nav" aria-label="Navegação principal">
            <a
              href="#estoque"
              aria-current={view !== "chat" ? "true" : undefined}
            >
              Estoque
            </a>
            <a href="#chat" aria-current={view === "chat" ? "page" : undefined}>
              Chat
            </a>
          </nav>
          <span className="badge">Demonstração</span>
        </div>
      </header>
      {view === "catalog" && <Catalog />}
      {view === "import" && <InventoryImport />}
      <div hidden={view !== "chat"}>
        <Chat />
      </div>
    </>
  );
}

createRoot(document.getElementById("root")).render(
  <StrictMode>
    <App />
  </StrictMode>,
);
