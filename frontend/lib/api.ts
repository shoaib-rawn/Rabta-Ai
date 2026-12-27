const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export class ApiError extends Error {
  status: number;

  constructor(status: number, detail: string) {
    super(`Request failed (${status}): ${detail}`);
    this.status = status;
  }
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const response = await fetch(`${API_URL}${path}`, {
    ...options,
    headers: options.body
      ? { "Content-Type": "application/json", ...options.headers }
      : options.headers,
  });

  if (!response.ok) {
    const detail = await response.text();
    throw new ApiError(response.status, detail);
  }

  return response.json() as Promise<T>;
}

export type HealthResponse = { status: string };

export function getHealth() {
  return request<HealthResponse>("/health");
}

export type ChatResponse = {
  session_id: string;
  answer: string;
  conversation_id: number;
};

export function sendChatMessage(sessionId: string, message: string) {
  return request<ChatResponse>("/chat", {
    method: "POST",
    body: JSON.stringify({ session_id: sessionId, message }),
  });
}

export type HistoryItem = {
  id: number;
  session_id: string;
  message: string;
  response: string;
  created_at: string;
  rating: number | null;
};

export function getHistory(sessionId: string) {
  return request<HistoryItem[]>(`/history/${encodeURIComponent(sessionId)}`);
}

export type RatingResponse = { conversation_id: number; rating: number };

export function rateConversation(conversationId: number, rating: number) {
  return request<RatingResponse>(`/conversations/${conversationId}/rating`, {
    method: "PATCH",
    body: JSON.stringify({ rating }),
  });
}

export type DeleteResponse = { message: string; deleted_records: number };

export function deleteHistory(sessionId: string) {
  return request<DeleteResponse>(`/history/${encodeURIComponent(sessionId)}`, {
    method: "DELETE",
  });
}
export type Product = {
  product_id: string;
  name: string;
  category: string;
  size: string | null;
  price: number | null;
  in_stock: boolean;
};

export type ProductsResponse = { products: Product[]; categories: string[] };

export function getProducts(query = "", category: string | null = null) {
  const params = new URLSearchParams();
  if (query.trim()) params.set("q", query.trim());
  if (category) params.set("category", category);
  const suffix = params.toString() ? `?${params}` : "";
  return request<ProductsResponse>(`/products${suffix}`);
}
export type BusinessInfo = {
  id: string;
  display_name: string;
  tagline: string | null;
  city: string | null;
  address: string | null;
  whatsapp: string | null;
  website: string | null;
  currency: string;
  price_note: string | null;
  is_demo: boolean;
};

export function getBusiness() {
  return request<BusinessInfo>("/business");
}
export type ReceiptItem = {
  name: string;
  size: string | null;
  unit_price: number;
  quantity: number;
  line_total: number;
};

export type Receipt = {
  order_id: string;
  status: string;
  items: ReceiptItem[];
  items_total: number;
  delivery_fee: number | null;
  total: number;
  customer_name: string;
  phone: string;
  address: string | null;
  created_at: string | null;
  delivery_note: string | null;
  note: string;
  store: { name: string; address: string | null; website: string | null };
};

export function getReceipt(orderId: string, sessionId: string) {
  return request<Receipt>(
    `/orders/${encodeURIComponent(orderId)}/receipt?session_id=${encodeURIComponent(sessionId)}`,
  );
}
