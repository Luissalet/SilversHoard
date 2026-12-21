// What an agent proposes on the thing this page shows: each change marked where it goes (data-proposal-path) and, above, those with
// no place of their own on the screen.
import React, { useEffect, useRef } from "react";
import { useApp } from "../context.js";
import { typeName, nameOf } from "../battle/dex.js";

export default function Proposals({ uri, onApplied, onSelect }) {
  const { lang } = useApp();
  const calls = useRef({});
  calls.current = { onApplied, onSelect };
  useEffect(() => {
    let watch = null;
    let off = false;
    const mount = () => {
      const lib = window.hoardProposals;
      if (off || watch || !lib) return;
      lib.describe = (value, change) => {
        if (value === null || value === undefined) return null;
        const head = String(change.path || "").split("/");
        if (head[0] === "team" && value && typeof value === "object") return value.name || value.species || null;
        if (head[2] === "moves") return nameOf("move", String(value), lang);
        if (head[2] === "item") return nameOf("item", String(value), lang);
        if (head[2] === "ability") return nameOf("ability", String(value), lang);
        if (head[2] === "teraType") return typeName(String(value), lang);
        return null;
      };
      watch = lib.watch(document.getElementById("main"), { uri });
    };
    mount();
    const timer = setInterval(() => { mount(); if (watch) clearInterval(timer); }, 250);
    const applied = () => calls.current.onApplied?.();
    const select = (e) => { const path = e.detail?.change?.path || e.detail?.path; if (path) calls.current.onSelect?.(path); };
    document.addEventListener("hoard-proposal-applied", applied);
    document.addEventListener("hoard-proposal-select", select);
    return () => {
      off = true;
      clearInterval(timer);
      watch?.disconnect?.();
      document.removeEventListener("hoard-proposal-applied", applied);
      document.removeEventListener("hoard-proposal-select", select);
    };
  }, [uri, lang]);
  return <hoard-proposal key={uri} uri={uri} lang={lang} brief="" />;
}
