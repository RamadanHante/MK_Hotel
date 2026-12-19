import { dateTime } from "../../utils/format.js";
import { displayName } from "../../utils/displayName.js";

export const actionText = (action) => action.replace(/[._]/g, " ");

export default function ActivityList({ items, details }) {
  if (!items.length) return <p className="muted">Nothing yet.</p>;
  return (
    <ul className="activity">
      {items.map((a) => (
        <li key={a.id}>
          <div className="split">
            <span><strong>{displayName(a.username)}</strong> · {actionText(a.action)}{a.target ? ` · ${a.target}` : ""}</span>
            <span className="muted">{dateTime(a.created_at)}</span>
          </div>
          {details && (a.previous_data || a.new_data || a.meta) && (
            <details>
              <summary>Details</summary>
              {a.previous_data && <><small>Before</small><pre>{JSON.stringify(a.previous_data, null, 2)}</pre></>}
              {a.new_data && <><small>After</small><pre>{JSON.stringify(a.new_data, null, 2)}</pre></>}
              {a.meta && <><small>Extra</small><pre>{JSON.stringify(a.meta, null, 2)}</pre></>}
            </details>
          )}
        </li>
      ))}
    </ul>
  );
}
