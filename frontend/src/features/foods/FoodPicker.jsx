import { useState } from "react";
import { etb } from "../../utils/format.js";

const imageIds = {
  "pasta b ataklt": "pasta-vegetable",
  "pasta b sugo": "pasta-tomato",
  "pasta b enkulal": "pasta-egg",
  "pasta b timatim": "pasta-timatim",
  "pasta special": "pasta-special",
  "aynet": "aynet",
  "enkulal firfir": "enkulal-firfir",
  "enkulal sils": "enkulal-sils",
  "normal firfir 1/2": "firfir-small",
  "normal firfir 1": "firfir-large",
  "special firfir 1/2": "special-firfir-small",
  "special firfir 1": "special-firfir-large",
  "hawasuma": "hawasuma",
  "special ruz": "rice-special",
  "timatim b enkulal": "tomato-egg",
  "timatim lablab": "tomato-lablab",
  "avocado": "avocado",
  "gomen": "gomen",
  "fool": "fool",
  "dabo": "dabo",
  "bishaan 1/2": "water-small",
  "bishaan 1": "water-medium",
  "bishaan 2": "water-large",
  "laslasa": "soda",
  "aannan": "milk",
  "buna": "coffee",
  "shaayii": "tea",
};

const foodImage = (food) => {
  const id = imageIds[food.name.trim().toLowerCase()];
  if (id) return `/assets/images/foods/${id}.svg`;
  const category = food.category?.toLowerCase();
  return `/assets/images/foods/${category === "drinks" ? "drink" : category === "pasta" ? "pasta" : "ethiopian-food"}.svg`;
};

/** Searchable menu. With onPick it adds food; without it, it is a price list. */
export default function FoodPicker({
  foods, onPick, counts = {}, compactOrderMenu = false,
}) {
  const [search, setSearch] = useState("");
  const [category, setCategory] = useState("");
  const categories = compactOrderMenu ? ["Food", "Drinks"] :
    [...new Set(foods.map((f) => f.category).filter(Boolean))];
  const categoryOf = (food) => compactOrderMenu && food.category === "Pasta" ? "Food" : food.category;
  const shown = foods.filter((f) =>
    (!category || categoryOf(f) === category) &&
    (compactOrderMenu || f.name.toLowerCase().includes(search.trim().toLowerCase())));
  const Tile = onPick ? "button" : "div";
  return (
    <>
      {!compactOrderMenu && (
        <>
          {onPick && <p className="picker-hint">Choose a food to add it to this combination.</p>}
          <input type="search" placeholder="Search food…" aria-label="Search food" value={search}
                 onChange={(e) => setSearch(e.target.value)} />
        </>
      )}
      <div className={`chips ${compactOrderMenu ? "food-categories" : ""}`}
           aria-label={compactOrderMenu ? "Food categories" : undefined}>
        {["", ...categories].map((c) => (
          <button key={c || "all"} type="button" className={`chip ${category === c ? "on" : ""}`}
                  onClick={() => setCategory(c)}>{c || "All"}</button>
        ))}
      </div>
      <div className={`food-grid ${compactOrderMenu ? "create-food-grid" : ""}`}>
        {shown.map((f) => (
          <Tile key={f.id} className={`food-tile ${onPick ? "selectable" : ""}`}
                style={{ backgroundImage: `linear-gradient(180deg, rgba(22, 16, 11, .05) 10%, rgba(22, 16, 11, .84) 100%), url("${foodImage(f)}")` }}
                {...(onPick ? { type: "button", onClick: () => onPick(f), "aria-label": `Add ${f.name}, ${etb(f.price)}` } : {})}>
            <span className="food-tile-copy">
              <span className="food-name">{f.name}</span>
              <span className="price">{etb(f.price)}</span>
            </span>
            {counts[f.id] ? <span className="count">{counts[f.id]}</span> : null}
            {onPick && !compactOrderMenu && <span className="food-add" aria-hidden="true">＋</span>}
          </Tile>
        ))}
        {!shown.length && <p className="muted">No food found.</p>}
      </div>
    </>
  );
}
