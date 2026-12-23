// What the family gestures (Space, Ctrl K, drag, long press) see in a row or a card.
export const thing = (kind, id, title, type) => (id ? { "data-hoard-thing": `hoard://silver/${kind}/${encodeURIComponent(id)}`, "data-hoard-type": type, "data-hoard-title": title || undefined } : {});
