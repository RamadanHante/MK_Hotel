const DISPLAY_NAMES = {
  MKHotelA: "Maami",
  MKHotelB: "Boontuu",
  MKHotelC: "Hayaat",
  MKHotelD: "Muktar",
};

export function displayName(username) {
  return DISPLAY_NAMES[username] || username || "Unknown";
}
