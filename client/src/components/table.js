// Rows that behave as in any list: click or arrows to choose, Enter or double click to open.
export function rowProps(id, { selected, onSelect, onOpen, narrow }) {
  return {
    tabIndex: 0,
    "aria-selected": selected === id,
    onClick: (e) => { if (e.target.closest("a, button, input")) return; if (narrow) onOpen(id); else onSelect(id); },
    onDoubleClick: (e) => { if (!e.target.closest("a, button, input")) onOpen(id); },
    onFocus: (e) => { if (e.target === e.currentTarget && !narrow) onSelect(id); },
    onKeyDown: (e) => {
      if (e.target !== e.currentTarget) return;
      const next = e.key === "ArrowDown" ? e.currentTarget.nextElementSibling : e.key === "ArrowUp" ? e.currentTarget.previousElementSibling : null;
      if (next) { e.preventDefault(); next.focus(); }
      if (e.key === "Enter") { e.preventDefault(); onOpen(id); }
    },
  };
}
