"use client";

import { useEffect } from "react";

export function RecoveryHashRedirect() {
  useEffect(() => {
    const hash = window.location.hash.startsWith("#") ? window.location.hash.slice(1) : "";
    const params = new URLSearchParams(hash);
    if (params.get("type") === "recovery" && params.get("access_token") && params.get("refresh_token")) {
      window.location.replace(`/reset-password#${hash}`);
    }
  }, []);
  return null;
}
