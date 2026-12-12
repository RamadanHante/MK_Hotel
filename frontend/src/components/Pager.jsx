export default function Pager({ page, pageSize, total, onPage }) {
  const pages = Math.max(1, Math.ceil(total / pageSize));
  if (pages === 1 && page === 1) return null;
  return (
    <div className="pager panel">
      <button className="btn ghost" disabled={page <= 1} onClick={() => onPage(page - 1)}>← Newer</button>
      <span>Page {page} of {pages}</span>
      <button className="btn ghost" disabled={page >= pages} onClick={() => onPage(page + 1)}>Older →</button>
    </div>
  );
}
