"use client";

import { startTransition, useEffect, useState } from "react";
import { getProducts, Product } from "@/lib/api";

const DEBOUNCE_MS = 300;

function formatPrice(price: number | null) {
  return price === null ? "" : `Rs ${price.toLocaleString("en-PK")}`;
}

function toCsv(products: Product[]) {
  const escape = (value: string) => `"${value.replace(/"/g, '""')}"`;
  const header = ["product_id", "name", "category", "size", "price", "in_stock"];
  const lines = products.map((p) =>
    [
      p.product_id,
      p.name,
      p.category,
      p.size ?? "",
      p.price === null ? "" : String(p.price),
      p.in_stock ? "yes" : "no",
    ]
      .map(escape)
      .join(",")
  );
  // Shuru ka \ufeff (BOM) taa ke Excel Urdu aur khaas harf sahi dikhaye
  return "\ufeff" + [header.join(","), ...lines].join("\r\n");
}

function downloadCsv(products: Product[]) {
  const blob = new Blob([toCsv(products)], { type: "text/csv;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = "natures-fresh-rate-list.csv";
  link.click();
  URL.revokeObjectURL(url);
}

export default function RateList() {
  const [query, setQuery] = useState("");
  const [category, setCategory] = useState<string | null>(null);
  const [view, setView] = useState<"table" | "list">("table");
  const [products, setProducts] = useState<Product[]>([]);
  const [categories, setCategories] = useState<string[]>([]);
  const [status, setStatus] = useState<"loading" | "ready" | "error">("loading");

  useEffect(() => {
    let ignore = false;
    const timer = setTimeout(() => {
      getProducts(query, category)
        .then((data) => {
          if (ignore) return;
          startTransition(() => {
            setProducts(data.products);
            setCategories(data.categories);
            setStatus("ready");
          });
        })
        .catch(() => {
          if (!ignore) startTransition(() => setStatus("error"));
        });
    }, DEBOUNCE_MS);

    return () => {
      ignore = true;
      clearTimeout(timer);
    };
  }, [query, category]);

  return (
    <details className="mx-3 mb-3 rounded-lg border border-jade-100 bg-white" open>
      <summary className="cursor-pointer px-3 py-2 text-sm font-medium text-ink">
        Browse the rate list
      </summary>

      <div className="px-3 pb-3">
        <label htmlFor="rate-filter" className="text-xs text-slate-soft">
          Filter
        </label>
        <input
          id="rate-filter"
          value={query}
          onChange={(event) => setQuery(event.target.value)}
          placeholder="e.g. oil, badam, shehad"
          maxLength={100}
          className="mt-1 w-full rounded-lg border border-jade-100 px-3 py-1.5 text-sm text-ink focus:border-jade-700 focus:outline-none"
        />

        <div className="mt-2 flex flex-wrap gap-1" role="group" aria-label="Categories">
          {[null, ...categories].map((item) => (
            <button
              key={item ?? "all"}
              type="button"
              onClick={() => setCategory(item)}
              aria-pressed={category === item}
              className={`rounded-full border px-2 py-0.5 text-xs ${
                category === item
                  ? "border-jade-700 bg-jade-700 text-white"
                  : "border-jade-100 text-slate-soft hover:border-jade-700"
              }`}
            >
              {item ?? "All"}
            </button>
          ))}
        </div>

        <div className="mt-2 flex items-center gap-1">
          <div className="flex gap-1" role="group" aria-label="View">
            {(["table", "list"] as const).map((option) => (
              <button
                key={option}
                type="button"
                onClick={() => setView(option)}
                aria-pressed={view === option}
                className={`rounded border px-2 py-0.5 text-xs ${
                  view === option
                    ? "border-jade-700 text-jade-700"
                    : "border-jade-100 text-slate-soft"
                }`}
              >
                {option === "table" ? "Table" : "List"}
              </button>
            ))}
          </div>
          <span className="flex-1" />
          <button
            type="button"
            onClick={() => downloadCsv(products)}
            disabled={products.length === 0}
            className="rounded border border-jade-100 px-2 py-0.5 text-xs text-jade-700 hover:border-jade-700 disabled:opacity-50"
          >
            ⬇ Download (CSV)
          </button>
        </div>

        {status === "loading" && <p className="mt-2 text-xs text-slate-soft">Loading rate list...</p>}
        {status === "error" && (
          <p className="mt-2 text-xs text-red-700">Couldn&apos;t load the rate list. Try again later.</p>
        )}
        {status === "ready" && products.length === 0 && (
          <p className="mt-2 text-xs text-slate-soft">No products match this filter.</p>
        )}

        {status === "ready" && products.length > 0 && view === "table" && (
          <div className="mt-2 max-h-80 overflow-auto rounded-lg border border-jade-100">
            <table className="min-w-[30rem] text-left text-xs">
              <thead className="sticky top-0 bg-white text-slate-soft">
                <tr className="border-b border-jade-100">
                  <th className="px-2 py-1.5 font-medium">Product</th>
                  <th className="px-2 py-1.5 font-medium">Size</th>
                  <th className="px-2 py-1.5 font-medium">Price</th>
                  <th className="px-2 py-1.5 font-medium">Stock</th>
                  <th className="px-2 py-1.5 font-medium">Product ID</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-jade-100">
                {products.map((product) => (
                  <tr key={product.product_id} className="text-ink">
                    <td className="whitespace-nowrap px-2 py-1.5">{product.name}</td>
                    <td className="whitespace-nowrap px-2 py-1.5">{product.size ?? "-"}</td>
                    <td className="whitespace-nowrap px-2 py-1.5 font-medium text-jade-700">
                      {formatPrice(product.price)}
                    </td>
                    <td className="whitespace-nowrap px-2 py-1.5">
                      {product.in_stock ? "In stock" : <span className="text-red-700">Out of stock</span>}
                    </td>
                    <td className="whitespace-nowrap px-2 py-1.5 text-slate-soft">{product.product_id}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {status === "ready" && products.length > 0 && view === "list" && (
          <ul className="mt-2 max-h-80 divide-y divide-jade-100 overflow-y-auto">
            {products.map((product) => (
              <li key={product.product_id} className="flex items-baseline gap-2 py-1.5 text-sm">
                <span className="min-w-0 flex-1 text-ink">
                  {product.name}
                  {product.size && (
                    <span className="whitespace-nowrap text-slate-soft"> · {product.size}</span>
                  )}
                </span>
                {product.in_stock ? (
                  <span className="shrink-0 font-medium text-jade-700">{formatPrice(product.price)}</span>
                ) : (
                  <span className="shrink-0 text-xs text-red-700">Out of stock</span>
                )}
              </li>
            ))}
          </ul>
        )}
      </div>
    </details>
  );
}
