import { useRef, useState } from "react";
import Modal from "../../components/Modal.jsx";
import FoodPicker from "../foods/FoodPicker.jsx";
import {
  comboTotal, combinationsToSubmit, finishCombination, lineTotal, orderTotal, problems, validQuantity, MAX_QUANTITY,
} from "../../utils/calc.js";
import { etb } from "../../utils/format.js";

export const emptyCombos = () => [{ lines: [] }];

/**
 * foods: menu; kept: {food_id: {name, price}} snapshots when editing an existing order.
 */
export default function CombinationBuilder({
  mode = "edit", foods, combos, onChange, onSubmit, onCancel, submitLabel, kept = {},
}) {
  const [picking, setPicking] = useState(null);
  const [review, setReview] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);
  const submitting = useRef(false);

  const byId = Object.fromEntries(foods.map((f) => [f.id, f]));
  const priceOf = (id) => kept[id]?.price ?? byId[id]?.price ?? 0;
  const nameOf = (id) => kept[id]?.name ?? byId[id]?.name ?? "Unavailable food";
  const total = orderTotal(combos, priceOf);
  const unavailable = combos.some((c) => c.lines.some((l) => !kept[l.food_id] && !byId[l.food_id]?.is_active));
  const activeIndex = Math.max(0, combos.length - 1);
  const current = combos[activeIndex] || { lines: [] };

  const update = (index, lines) => {
    setError(null);
    onChange(combos.map((c, i) => (i === index ? { lines } : c)));
  };

  const addFood = (index, food) => {
    const lines = combos[index].lines;
    const found = lines.find((l) => l.food_id === food.id);
    update(index, found
      ? lines.map((l) => (l === found ? { ...l, quantity: Math.min(MAX_QUANTITY, (+l.quantity || 0) + 1) } : l))
      : [...lines, { food_id: food.id, quantity: 1 }]);
  };

  const send = async (orderCombos) => {
    if (submitting.current) return;
    submitting.current = true;
    setBusy(true);
    try {
      await onSubmit(orderCombos);
    } finally {
      submitting.current = false;
      setBusy(false);
      setReview(false);
    }
  };

  const saveCombination = () => {
    const result = finishCombination(combos);
    setError(result.error);
    if (!result.error) onChange(result.combos);
  };

  const finalizeOrder = async () => {
    if (submitting.current) return;
    const result = combinationsToSubmit(combos);
    const problem = result.error || (unavailable ? "Remove the food that is no longer available." : null);
    setError(problem);
    if (!problem) await send(result.combos);
  };

  const openReview = () => {
    const problem = problems(combos) ||
      (unavailable ? "Remove the food that is no longer available." : null);
    setError(problem);
    if (!problem) setReview(true);
  };

  const confirm = async () => {
    if (submitting.current) return;
    await send(combos);
  };

  const picked = picking === null ? {} :
    Object.fromEntries(combos[picking].lines.map((l) => [l.food_id, l.quantity]));

  if (mode === "create") {
    return (
      <div className="builder create-builder">
        <div className="workflow-actions" aria-label="Combination controls">
          <button type="button" className="btn primary" disabled={busy} onClick={saveCombination}>
            Wolittii
          </button>
          <button type="button" className="btn gold" disabled={busy} onClick={finalizeOrder}>
            {busy ? "Sending…" : "Ergi"}
          </button>
          {error && <p className="error workflow-error" role="alert">{error}</p>}
        </div>
        <div className="total-bar">
          <span>Order total</span>
          <strong data-testid="draft-total">{etb(total)}</strong>
        </div>
        <FoodPicker foods={foods.filter((f) => f.is_active)}
                    counts={Object.fromEntries(current.lines.map((line) => [line.food_id, line.quantity]))}
                    onPick={(food) => addFood(activeIndex, food)}
                    compactOrderMenu />
      </div>
    );
  }

  return (
    <div className="builder">
      {combos.map((combo, index) => (
        <section className="combo" key={index} aria-label={`Combination ${index + 1}`}>
          <header className="combo-head">
            <h3><span aria-hidden="true">•</span> Combination {index + 1}</h3>
            <strong>{etb(comboTotal(combo.lines, priceOf))}</strong>
          </header>
          {!combo.lines.length && <p className="muted">No food yet.</p>}
          {combo.lines.map((line) => {
            const set = (quantity) => update(index,
              combo.lines.map((l) => (l.food_id === line.food_id ? { ...l, quantity } : l)));
            const ok = validQuantity(line.quantity);
            return (
              <div className="line" key={line.food_id}>
                <div className="line-main">
                  <div className="line-name">
                    <strong>{nameOf(line.food_id)}</strong>
                    <span className="muted">{etb(priceOf(line.food_id))} each</span>
                  </div>
                  <strong className="line-total">{etb(lineTotal(priceOf(line.food_id), line.quantity))}</strong>
                </div>
                <div className="line-controls">
                  <div className="stepper">
                    <button type="button" aria-label={`Decrease ${nameOf(line.food_id)}`}
                            disabled={!ok || +line.quantity <= 1} onClick={() => set(+line.quantity - 1)}>−</button>
                    <input inputMode="numeric" aria-label={`Quantity of ${nameOf(line.food_id)}`}
                           className={ok ? "" : "invalid"} value={line.quantity}
                           onFocus={(e) => e.target.select()} onChange={(e) => set(e.target.value)} />
                    <button type="button" aria-label={`Increase ${nameOf(line.food_id)}`}
                            disabled={+line.quantity >= MAX_QUANTITY}
                            onClick={() => set((+line.quantity || 0) + 1)}>+</button>
                  </div>
                  <button type="button" className="btn ghost small danger-text remove-food"
                          aria-label={`Remove ${nameOf(line.food_id)}`}
                          onClick={() => update(index, combo.lines.filter((l) => l !== line))}>Remove</button>
                </div>
              </div>
            );
          })}
          <div className="row">
            <button type="button" className="btn primary" onClick={() => setPicking(index)}>＋ Add Food</button>
            <button type="button" className="btn ghost" disabled={!combo.lines.length}
                    onClick={() => update(index, [])}>Clear Combination</button>
            <button type="button" className="btn ghost danger-text" disabled={combos.length === 1}
                    onClick={() => onChange(combos.filter((_, i) => i !== index))}>Remove Combination</button>
          </div>
        </section>
      ))}

      <button type="button" className="btn dashed" disabled={combos.length >= 50}
              onClick={() => onChange([...combos, { lines: [] }])}>＋ Add Another Combination</button>

      <div className="total-bar">
        <span>Order total</span>
        <strong data-testid="draft-total">{etb(total)}</strong>
      </div>
      {error && <p className="error" role="alert">{error}</p>}
      <div className="row">
        <button type="button" className="btn gold grow" onClick={openReview}>Review Order</button>
        <button type="button" className="btn ghost" onClick={onCancel}>Cancel</button>
      </div>

      {picking !== null && (
        <Modal title={`Add food to Combination ${picking + 1}`} onClose={() => setPicking(null)}
               footer={<button className="btn gold grow" onClick={() => setPicking(null)}>Done</button>}>
          <FoodPicker foods={foods.filter((f) => f.is_active)} counts={picked}
                      onPick={(food) => addFood(picking, food)} />
        </Modal>
      )}

      {review && (
        <Modal title="Review order" onClose={() => !busy && setReview(false)}
               footer={<>
                 <button className="btn ghost" disabled={busy} onClick={() => setReview(false)}>Back</button>
                 <button className="btn gold grow" disabled={busy} onClick={confirm}>
                   {busy ? "Sending…" : submitLabel}
                 </button>
               </>}>
          {combos.map((c, i) => (
            <div className="review-combo" key={i}>
              <p className="combo-text">● {c.lines.map((l) => `${l.quantity} ${nameOf(l.food_id)}`).join(" + ")}</p>
              {c.lines.map((l) => (
                <div className="split muted" key={l.food_id}>
                  <span>{l.quantity} × {nameOf(l.food_id)} @ {etb(priceOf(l.food_id))}</span>
                  <span>{etb(lineTotal(priceOf(l.food_id), l.quantity))}</span>
                </div>
              ))}
              <div className="split"><span>Subtotal</span><strong>{etb(comboTotal(c.lines, priceOf))}</strong></div>
            </div>
          ))}
          <div className="total-bar"><span>Total</span><strong>{etb(total)}</strong></div>
        </Modal>
      )}
    </div>
  );
}
