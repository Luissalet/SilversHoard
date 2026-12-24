// What an agent proposes on the thing this page shows, to keep or discard one by one. The list is the shared script's element,
// which takes the colours of the page; it shows nothing while nothing waits.
import React, { useEffect, useRef } from "react";
import { useApp } from "../context.js";
import { nameOf, typeName } from "../battle/dex.js";

const SCRIPT = "/api/family/proposals.js";

// A value as it reads here: a Pokémon by its name, moves, items and abilities in the language of the page.
function describe(value, change, lang, t) {
  if (value === null || value === undefined) return null;
  const head = String(change.path || "").split("/");
  if (head[0] === "ai_style") return t(`style_${value}`);
  if (head[0] === "ai_level") return t(`lvl_${value}`);
  if (head[0] === "team" && typeof value === "object") return value.name || value.species || null;
  const kind = { moves: "move", item: "item", ability: "ability" }[head[2]];
  if (kind) return nameOf(kind, String(value), lang);
  return head[2] === "teraType" ? typeName(String(value), lang) : null;
}

export default function Proposals({ uri, onApplied }) {
  const { lang, t } = useApp();
  const done = useRef(onApplied);
  done.current = onApplied;
  useEffect(() => {
    import(/* @vite-ignore */ SCRIPT).then(() => {
      if (window.hoardProposals) window.hoardProposals.describe = (value, change) => describe(value, change, lang, t);
    }).catch(() => {});
  }, [lang, t]);
  useEffect(() => {
    const applied = () => done.current?.();
    document.addEventListener("hoard-proposal-applied", applied);
    return () => document.removeEventListener("hoard-proposal-applied", applied);
  }, []);
  return <hoard-proposal key={uri} uri={uri} lang={lang} />;
}
