// Totals shown while building an order. The server recalculates everything from database prices.
export const MAX_QUANTITY = 999;

export const validQuantity = (q) => /^\d+$/.test(String(q)) && +q >= 1 && +q <= MAX_QUANTITY;

export const lineTotal = (price, q) => (validQuantity(q) ? Math.round(price * 100) * +q / 100 : 0);

export const comboTotal = (lines, priceOf) =>
  lines.reduce((sum, l) => sum + Math.round(lineTotal(priceOf(l.food_id), l.quantity) * 100), 0) / 100;

export const orderTotal = (combos, priceOf) =>
  combos.reduce((sum, c) => sum + Math.round(comboTotal(c.lines, priceOf) * 100), 0) / 100;

export const combinationQuantity = (items) =>
  items.reduce((sum, item) => sum + item.quantity, 0);

export function finishCombination(combos) {
  const current = combos[combos.length - 1];
  if (!current?.lines.length) {
    return { combos, error: "Add at least one food before finishing this combination." };
  }
  if (current.lines.some((line) => !validQuantity(line.quantity))) {
    return { combos, error: `Every quantity must be a whole number from 1 to ${MAX_QUANTITY}.` };
  }
  if (combos.length >= 50) {
    return { combos, error: "An order can contain up to 50 combinations." };
  }
  return { combos: [...combos, { lines: [] }], error: null };
}

export function combinationsToSubmit(combos) {
  const ready = combos.filter((combo) => combo.lines.length);
  if (!ready.length) {
    return { combos: [], error: "Add at least one food to the order." };
  }
  if (ready.some((combo) => combo.lines.some((line) => !validQuantity(line.quantity)))) {
    return { combos: [], error: `Every quantity must be a whole number from 1 to ${MAX_QUANTITY}.` };
  }
  if (ready.length > 50) {
    return { combos: [], error: "An order can contain up to 50 combinations." };
  }
  return { combos: ready, error: null };
}

export function problems(combos) {
  if (!combos.some((c) => c.lines.length)) return "Add at least one food to the order.";
  if (combos.some((c) => !c.lines.length)) return "A combination is empty. Add food to it or remove it.";
  if (combos.some((c) => c.lines.some((l) => !validQuantity(l.quantity))))
    return `Every quantity must be a whole number from 1 to ${MAX_QUANTITY}.`;
  return null;
}

export const toPayload = (combos) => ({
  combinations: combos.map((c) => ({
    items: c.lines.map((l) => ({ food_id: l.food_id, quantity: +l.quantity })),
  })),
});
