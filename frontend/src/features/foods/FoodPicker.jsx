import { useState } from "react";
import { etb } from "../../utils/format.js";

/** Searchable menu. With onPick it adds food; without it, it is a price list. */
export default function FoodPicker({ foods, onPick, counts = {} }) {
  const [search, setSearch] = useState("");
  const [category, setCategory] = useState("");
  const categories = [...new Set(foods.map((f) => f.category).filter(Boolean))];
  const shown = foods.filter((f) =>
    (!category || f.category === category) && f.name.toLowerCase().includes(search.trim().toLowerCase()));
  const Tile = onPick ? "button" : "div";
  return (
    <>
      <input type="search" placeholder="Search food…" aria-label="Search food" value={search}
             onChange={(e) => setSearch(e.target.value)} />
      <div className="chips">
        {["", ...categories].map((c) => (
          <button key={c || "all"} type="button" className={`chip ${category === c ? "on" : ""}`}
                  onClick={() => setCategory(c)}>{c || "All"}</button>
        ))}
      </div>
      <div className="food-grid">
        {shown.map((f) => (
          <Tile key={f.id} className="food-tile" {...(onPick ? { type: "button", onClick: () => onPick(f) } : {})}>
            <span className="food-name">{f.name}</span>
            <span className="price">{etb(f.price)}</span>
            {counts[f.id] ? <span className="count">{counts[f.id]}</span> : null}
          </Tile>
        ))}
        {!shown.length && <p className="muted">No food found.</p>}
      </div>
    </>
  );
}
