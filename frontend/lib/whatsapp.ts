export function whatsappLink(number: string, message?: string) {
  const digits = number.replace(/\D/g, "").replace(/^0/, "92");
  const base = `https://wa.me/${digits}`;
  return message ? `${base}?text=${encodeURIComponent(message)}` : base;
}
