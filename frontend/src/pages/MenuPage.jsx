import { useApp } from "../context/AppContext.jsx";
import FoodPicker from "../features/foods/FoodPicker.jsx";

export default function MenuPage() {
  const { foods } = useApp();
  return (
    <section className="panel">
      <h1>Food menu</h1>
      <FoodPicker foods={foods.filter((f) => f.is_active)} />
    </section>
  );
}
