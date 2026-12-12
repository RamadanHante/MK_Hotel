// Small IndexedDB wrapper: cached data, order drafts and the pending-operation queue.
const NAME = "mkhotel";
let opening;

function open() {
  opening ||= new Promise((resolve, reject) => {
    const request = indexedDB.open(NAME, 1);
    request.onupgradeneeded = () => {
      request.result.createObjectStore("kv");
      request.result.createObjectStore("queue", { keyPath: "key" });
    };
    request.onsuccess = () => resolve(request.result);
    request.onerror = () => { opening = undefined; reject(request.error); };
  });
  return opening;
}

async function run(store, mode, action) {
  const db = await open();
  return new Promise((resolve, reject) => {
    const tx = db.transaction(store, mode);
    const request = action(tx.objectStore(store));
    tx.oncomplete = () => resolve(request.result);
    tx.onerror = tx.onabort = () => reject(tx.error);
  });
}

export const kv = {
  get: (key) => run("kv", "readonly", (s) => s.get(key)).catch(() => undefined),
  set: (key, value) => run("kv", "readwrite", (s) => s.put(value, key)).catch(() => {}),
  del: (key) => run("kv", "readwrite", (s) => s.delete(key)).catch(() => {}),
};

export const queue = {
  all: () => run("queue", "readonly", (s) => s.getAll())
    .then((ops) => ops.sort((a, b) => a.queuedAt - b.queuedAt)),
  put: (op) => run("queue", "readwrite", (s) => s.put(op)),
  remove: (key) => run("queue", "readwrite", (s) => s.delete(key)),
};
