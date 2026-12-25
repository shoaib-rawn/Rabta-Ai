import { startTransition, useEffect, useState } from "react";
import { BusinessInfo, getBusiness } from "@/lib/api";

let cached: Promise<BusinessInfo> | null = null;

function loadBusiness() {
  if (!cached) {
    cached = getBusiness().catch((error) => {
      cached = null;
      throw error;
    });
  }
  return cached;
}

export function useBusiness() {
  const [business, setBusiness] = useState<BusinessInfo | null>(null);

  useEffect(() => {
    let ignore = false;
    loadBusiness()
      .then((data) => {
        if (!ignore) startTransition(() => setBusiness(data));
      })
      .catch(() => {});
    return () => {
      ignore = true;
    };
  }, []);

  return business;
}
