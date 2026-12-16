import { products } from "../src/shared/demoInventory.js";
import { searchText } from "../src/shared/format.js";

export function findDemoProducts(question) {
  const query = searchText(question).replace(/-/g, " ");
  const codes = query.match(/\b\d{6,}\b/g);
  return products.filter(
    ({ code, quantity, keyword }) =>
      quantity > 0 && (codes ? codes.includes(code) : query.includes(keyword)),
  );
}
