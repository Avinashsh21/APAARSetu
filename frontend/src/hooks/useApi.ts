import { useCallback, useEffect, useState } from "react";
import api, { errMsg } from "../services/api";

export function useApi<T = any>(url: string, params?: any) {
  const [data, setData] = useState<T | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const key = JSON.stringify(params || {});
  const load = useCallback(async () => {
    setLoading(true); setError("");
    try { setData((await api.get(url, { params: JSON.parse(key) })).data); }
    catch (e) { setError(errMsg(e)); }
    finally { setLoading(false); }
  }, [url, key]);
  useEffect(() => { load(); }, [load]);
  return { data, loading, error, reload: load };
}
