import { useCallback, useEffect, useState } from "react";
import { api } from "../services/api.js";
import { useApp } from "../context/AppContext.jsx";

/** GET a resource and refresh it when orders or the menu change. */
export function useApi(url) {
  const { ordersTick, foods, signedOut } = useApp();
  const [state, setState] = useState({ data: null, error: null });
  const [local, setLocal] = useState(0);
  useEffect(() => {
    let current = true;
    api(url)
      .then((data) => current && setState({ data, error: null }))
      .catch((e) => {
        if (e.status === 401) signedOut();
        else if (current) setState((s) => ({ ...s, error: e.message }));
      });
    return () => { current = false; };
  }, [url, ordersTick, foods, local, signedOut]);
  return { ...state, reload: useCallback(() => setLocal((n) => n + 1), []) };
}
