// Every change to an order goes through here. It is saved to IndexedDB BEFORE it is sent, so a
// dropped connection or closed tab cannot lose it, and its key stops retries creating duplicates.
import { api } from "./api.js";
import { queue } from "./storage.js";

export const newKey = () =>
  globalThis.crypto?.randomUUID?.() ??
  `${Date.now().toString(36)}-${Array.from(crypto.getRandomValues(new Uint32Array(3)), (n) => n.toString(36)).join("")}`;

function send(op) {
  switch (op.type) {
    case "create":
      return api("/api/orders", { method: "POST", body: op.payload, headers: { "Idempotency-Key": op.key } });
    case "edit":
      return api(`/api/orders/${op.orderId}`, { method: "PUT", body: op.payload });
    case "delete":
      return api(`/api/orders/${op.orderId}`, { method: "DELETE", body: op.payload });
    case "approve":
      return api(`/api/orders/${op.orderId}/approve?version=${op.version}`, { method: "POST" });
    default:
      throw new Error("Unknown operation");
  }
}

let chain = Promise.resolve();
/** One sender at a time, across tabs where the browser supports it. */
function exclusive(task) {
  const locked = () => (navigator.locks ? navigator.locks.request("mk-sync", task) : task());
  const result = chain.then(locked, locked);
  chain = result.catch(() => {});
  return result;
}

/** Sends waiting operations in order. Returns a map of key -> {result} or {error}. */
export function flush(username) {
  return exclusive(async () => {
    const outcomes = new Map();
    for (const op of await queue.all()) {
      if (op.user !== username || op.status === "failed") continue;
      try {
        const result = await send(op);
        await queue.remove(op.key);
        outcomes.set(op.key, { op, result });
      } catch (error) {
        outcomes.set(op.key, { op, error });
        if (error.retryable || error.status === 401) {
          // With no network at all it certainly never left the device; otherwise it may have arrived.
          await queue.put({ ...op, attempted: op.attempted || navigator.onLine });
          break;
        }
        // Refused by the server (permission, conflict, validation): keep it visible, never retry blindly.
        await queue.put({ ...op, status: "failed", error: error.message });
      }
    }
    return outcomes;
  });
}
