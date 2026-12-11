import { useState } from "react";
import {
  formatNumber,
  formatPrice,
  products,
  searchText,
  snapshotDate,
} from "./demo-inventory.js";

export function Availability({ quantity }) {
  return quantity > 0 ? (
    <span className="badge available">Disponível</span>
  ) : (
    <span className="badge unavailable">Indisponível</span>
  );
}

export function Catalog() {
  const [query, setQuery] = useState("");
  const [status, setStatus] = useState("all");
  const matches = products.filter((product) => {
    const available = product.quantity > 0;
    return (
      (status === "all" || available === (status === "available")) &&
      searchText(`${product.code} ${product.name}`).includes(searchText(query))
    );
  });

  return (
    <main className="catalog">
      <div className="page-heading">
        <div>
          <p className="eyebrow">Administração / Estoque</p>
          <h1>Catálogo de estoque</h1>
          <p>Último balanço de exemplo: {snapshotDate}</p>
        </div>
        <a className="action" href="#importar">
          Importar planilha
        </a>
      </div>
      <div className="filters">
        <label>
          Produto
          <input
            type="search"
            placeholder="Nome ou código"
            value={query}
            onChange={(event) => setQuery(event.currentTarget.value)}
          />
        </label>
        <label>
          Disponibilidade
          <select
            value={status}
            onChange={(event) => setStatus(event.currentTarget.value)}
          >
            <option value="all">Todos</option>
            <option value="available">Disponíveis</option>
            <option value="unavailable">Indisponíveis</option>
          </select>
        </label>
      </div>
      <p className="results-count" role="status">
        {formatNumber(matches.length)} de {formatNumber(products.length)}{" "}
        produtos
      </p>
      {matches.length ? (
        <div className="table-scroll">
          <table aria-label="Catálogo de estoque">
            <thead>
              <tr>
                <th scope="col">Código</th>
                <th scope="col">Produto</th>
                <th scope="col" className="numeric">
                  Preço
                </th>
                <th scope="col" className="numeric">
                  Estoque
                </th>
                <th scope="col">Status</th>
              </tr>
            </thead>
            <tbody>
              {matches.map((product) => (
                <tr key={product.code}>
                  <td>{product.code}</td>
                  <th scope="row">{product.name}</th>
                  <td className="numeric">{formatPrice(product.price)}</td>
                  <td className="numeric">
                    {formatNumber(product.quantity)} {product.unit}
                  </td>
                  <td>
                    <Availability quantity={product.quantity} />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : (
        <p>Nenhum produto corresponde aos filtros.</p>
      )}
    </main>
  );
}
