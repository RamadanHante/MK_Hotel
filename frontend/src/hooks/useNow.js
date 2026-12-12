// One shared clock, corrected to SERVER time so changing the device clock has no effect on timers.
import { useSyncExternalStore } from "react";

let offset = 0;
let now = Date.now();
let timer;
const listeners = new Set();
const emit = () => { now = Date.now() + offset; listeners.forEach((l) => l()); };

export function setServerTime(iso) {
  offset = Date.parse(iso) - Date.now();
  emit();
}

function subscribe(listener) {
  listeners.add(listener);
  timer ||= setInterval(emit, 1000);
  return () => {
    listeners.delete(listener);
    if (!listeners.size) { clearInterval(timer); timer = undefined; }
  };
}

export const useNow = () => useSyncExternalStore(subscribe, () => now);
