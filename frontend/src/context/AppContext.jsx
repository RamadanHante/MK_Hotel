import { createContext, useCallback, useContext, useEffect, useRef, useState } from "react";
import { api, onReachability } from "../services/api.js";
import { kv, queue } from "../services/storage.js";
import { flush, newKey } from "../services/sync.js";
import { useRealtime } from "../hooks/useRealtime.js";

const AppContext = createContext(null);
export const useApp = () => useContext(AppContext);

export function AppProvider({ children }) {
  const [user, setUser] = useState(null);
  const [booting, setBooting] = useState(true);
  const [online, setOnline] = useState(navigator.onLine);
  const [foods, setFoods] = useState([]);
  const [pending, setPending] = useState([]);
  const [ordersTick, setOrdersTick] = useState(0);
  const [toasts, setToasts] = useState([]);
  const userRef = useRef(null);
  const audioContextRef = useRef(null);
  const lastOrderSoundRef = useRef(0);
  userRef.current = user;

  const notify = useCallback((message, type = "success") => {
    const id = Math.random();
    setToasts((list) => [...list.slice(-3), { id, message, type }]);
    setTimeout(() => setToasts((list) => list.filter((t) => t.id !== id)), type === "error" ? 8000 : 4000);
  }, []);

  const signedOut = useCallback(async () => {
    await kv.del("me");
    await kv.del("active-orders");
    setUser(null);
  }, []);

  const refreshPending = useCallback(async () => {
    const all = await queue.all().catch(() => []);
    setPending(all.filter((op) => op.user === userRef.current?.username));
  }, []);

  const loadFoods = useCallback(async () => {
    try {
      const list = await api("/api/foods");
      setFoods(list);
      kv.set("foods", list);
    } catch (error) {
      if (error.status === 401) signedOut();
    }
  }, [signedOut]);

  const announce = useCallback((outcomes) => {
    for (const { op, result, error } of outcomes.values()) {
      if (result) {
        const name = result.label || op.label;
        const done = { create: "created", edit: "updated", delete: "deleted", approve: "approved" }[op.type];
        notify(`${name} ${done}.`);
      }
      if (error?.status === 401) signedOut();
    }
  }, [notify, signedOut]);

  const sync = useCallback(async () => {
    const name = userRef.current?.username;
    if (!name) return;
    const outcomes = await flush(name);
    announce(outcomes);
    for (const { error } of outcomes.values()) {
      if (error && !error.retryable && error.status !== 401) notify(error.message, "error");
    }
    await refreshPending();
    if (outcomes.size) setOrdersTick((n) => n + 1);
  }, [announce, notify, refreshPending]);

  /**
   * Save a change locally, then send it. Resolves to {status:"done"|"queued"|"rejected"}.
   * "queued" means NOT yet confirmed by the server.
   */
  const submit = useCallback(async (type, details) => {
    const op = { key: newKey(), type, user: userRef.current.username, queuedAt: Date.now(), ...details };
    try {
      await queue.put(op);
    } catch {
      notify("This browser could not save the request, so it was not sent.", "error");
      return { status: "rejected" };
    }
    await refreshPending();
    const outcomes = await flush(op.user);
    let mine = outcomes.get(op.key);
    // Another tab may have sent it first.
    const waiting = (await queue.all()).find((q) => q.key === op.key);
    if (mine?.error && !mine.error.retryable && mine.error.status !== 401) {
      // Refused while the person is still on the form: report it there instead of queueing.
      await queue.remove(op.key);
      outcomes.delete(op.key);
      announce(outcomes);
      await refreshPending();
      setOrdersTick((n) => n + 1);
      notify(mine.error.message, "error");
      return { status: "rejected", error: mine.error };
    }
    announce(outcomes);
    await refreshPending();
    setOrdersTick((n) => n + 1);
    if (waiting) {
      notify("Not confirmed yet. It is saved on this device and will be sent when the connection returns.", "warn");
      return { status: "queued" };
    }
    return { status: "done", result: mine?.result };
  }, [announce, notify, refreshPending]);

  const discard = useCallback(async (key) => {
    await queue.remove(key);
    await refreshPending();
  }, [refreshPending]);

  const login = useCallback(async (username, password) => {
    const me = await api("/api/auth/login", { method: "POST", body: { username, password } });
    await kv.del("logout-pending");
    await kv.set("me", me);
    setUser(me);
  }, []);

  const logout = useCallback(async () => {
    try {
      await api("/api/auth/logout", { method: "POST" });
    } catch {
      await kv.set("logout-pending", true); // finish it as soon as the server is reachable
    }
    await signedOut();
  }, [signedOut]);

  useEffect(() => {
    onReachability(setOnline);
    (async () => {
      if (await kv.get("logout-pending")) {
        try {
          await api("/api/auth/logout", { method: "POST" });
          await kv.del("logout-pending");
        } catch { /* still offline */ }
        setBooting(false);
        return;
      }
      try {
        const me = await api("/api/auth/me");
        await kv.set("me", me);
        setUser(me);
      } catch (error) {
        if (error.retryable) setUser((await kv.get("me")) || null);
        else await kv.del("me");
      }
      setBooting(false);
    })();
  }, []);

  useEffect(() => {
    if (!user) return;
    kv.get("foods").then((cached) => cached && setFoods((now) => (now.length ? now : cached)));
    loadFoods();
    refreshPending().then(sync);
  }, [user, loadFoods, refreshPending, sync]);

  // While offline or with work waiting, keep trying.
  useEffect(() => {
    const down = () => setOnline(false);
    const up = () => api("/api/health").then(sync).catch(() => {});
    window.addEventListener("offline", down);
    window.addEventListener("online", up);
    const timer = setInterval(() => {
      if (!userRef.current) return;
      api("/api/health").then(sync).catch(() => {});
    }, 10000);
    return () => {
      window.removeEventListener("offline", down);
      window.removeEventListener("online", up);
      clearInterval(timer);
    };
  }, [sync]);

  // Browsers require a user gesture before playing audio. Unlock once while signed in.
  useEffect(() => {
    if (!user) return undefined;
    const unlock = () => {
      const AudioContextClass = window.AudioContext || window.webkitAudioContext;
      if (!AudioContextClass) return;
      if (!audioContextRef.current) audioContextRef.current = new AudioContextClass();
      if (audioContextRef.current.state === "suspended") audioContextRef.current.resume().catch(() => {});
    };
    window.addEventListener("pointerdown", unlock, { once: true });
    window.addEventListener("keydown", unlock, { once: true });
    return () => {
      window.removeEventListener("pointerdown", unlock);
      window.removeEventListener("keydown", unlock);
    };
  }, [user]);

  const playNewOrderSound = useCallback(() => {
    const ctx = audioContextRef.current;
    if (!ctx || ctx.state !== "running") return;
    const now = ctx.currentTime;
    // Three clear, high-volume tones; no external audio asset required.
    [880, 1175, 1480].forEach((frequency, index) => {
      const oscillator = ctx.createOscillator();
      const gain = ctx.createGain();
      const start = now + index * 0.19;
      oscillator.type = "sine";
      oscillator.frequency.value = frequency;
      gain.gain.setValueAtTime(0.0001, start);
      gain.gain.exponentialRampToValueAtTime(0.32, start + 0.025);
      gain.gain.exponentialRampToValueAtTime(0.0001, start + 0.17);
      oscillator.connect(gain);
      gain.connect(ctx.destination);
      oscillator.start(start);
      oscillator.stop(start + 0.18);
    });
  }, []);

  const live = useRealtime(user, {
    onConnected: () => { setOnline(true); setOrdersTick((n) => n + 1); loadFoods(); sync(); },
    onEvent: (event) => {
      if (event.type === "menu.updated") loadFoods();
      else if (event.type.startsWith("order.")) {
        setOrdersTick((n) => n + 1);
        if (event.type === "order.created" && event.sender !== userRef.current?.username) {
          const now = Date.now();
          if (now - lastOrderSoundRef.current > 1200) {
            lastOrderSoundRef.current = now;
            playNewOrderSound();
            notify("A new order has been sent.", "success");
          }
        }
      }
    },
    onRejected: () => api("/api/auth/me").catch((e) => e.status === 401 && signedOut()),
  });

  // Coming back online: refresh even if the socket is still reconnecting.
  useEffect(() => { if (online) setOrdersTick((n) => n + 1); }, [online]);

  const refreshOrders = useCallback(() => {
    kv.del("active-orders").catch(() => {});
    setOrdersTick((n) => n + 1);
  }, []);

  const value = {
    user, booting, online, live, foods, pending, ordersTick, toasts,
    login, logout, submit, discard, notify, signedOut, loadFoods, refreshOrders,
  };
  return <AppContext.Provider value={value}>{children}</AppContext.Provider>;
}
