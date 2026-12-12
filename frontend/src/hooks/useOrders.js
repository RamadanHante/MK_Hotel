import { useCallback, useEffect, useRef, useState } from "react";
import { api, query } from "../services/api.js";
import { kv } from "../services/storage.js";
import { setServerTime } from "./useNow.js";
import { useApp } from "../context/AppContext.jsx";

/** Orders from the server, refreshed on real-time events. `cacheKey` keeps a copy for offline use. */
export function useOrders(params, cacheKey) {
  const { ordersTick, signedOut } = useApp();
  const [state, setState] = useState({ items: [], total: 0, loading: true, error: null, stale: false });
  const url = `/api/orders${query(params)}`;
  const latest = useRef(0);

  const load = useCallback(async () => {
    const ticket = ++latest.current;
    try {
      const data = await api(url);
      if (ticket !== latest.current) return; // an older, slower response must not overwrite a newer one
      setServerTime(data.server_time);
      setState({ items: data.items, total: data.total, loading: false, error: null, stale: false });
      if (cacheKey) kv.set(cacheKey, { items: data.items, total: data.total });
    } catch (error) {
      if (ticket !== latest.current) return;
      if (error.status === 401) return signedOut();
      const cached = cacheKey && error.retryable ? await kv.get(cacheKey) : null;
      setState((s) => ({ ...s, ...(cached || {}), loading: false, stale: true, error: error.message }));
    }
  }, [url, cacheKey, signedOut]);

  useEffect(() => { load(); }, [load, ordersTick]);
  return state;
}
