const TZ = "Africa/Addis_Ababa";

export const etb = (n) => `${Number(n).toLocaleString("en-US", { maximumFractionDigits: 2 })} ETB`;

export const dateTime = (iso) =>
  iso ? new Date(iso).toLocaleString("en-GB", {
    timeZone: TZ, day: "2-digit", month: "short", year: "numeric", hour: "2-digit", minute: "2-digit",
  }) : "";

export function elapsed(ms) {
  const s = Math.max(0, Math.floor(ms / 1000));
  const d = Math.floor(s / 86400);
  const time = [Math.floor(s / 3600) % 24, Math.floor(s / 60) % 60, s % 60]
    .map((n) => String(n).padStart(2, "0")).join(":");
  return d ? `${d}d ${time}` : time;
}
