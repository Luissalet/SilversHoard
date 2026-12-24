// Where a trainer came from: the character of another app, the moment of its story, why it has that team, and bringing it up to date.
import React from "react";
import { api } from "../api.js";
import { useApp } from "../context.js";
import { Busy, useBusy } from "./ui.jsx";
import { typeName } from "../battle/dex.js";

const appName = (id) => (id ? id[0].toUpperCase() + id.slice(1) : "");

export default function MadeFrom({ trainer, onDone }) {
  const { t, lang, notify } = useApp();
  const [busy, run] = useBusy();
  const from = trainer?.made_from;
  if (!from) return null;
  const why = Object.entries(from.mood?.why || {}).filter(([k]) => (from.mood?.types || []).includes(k)).flatMap(([, words]) => words.slice(0, 2));
  const at = from.at?.label ? (from.at.label[lang] || from.at.label.es || from.at.label) : "";
  const refresh = () => run("r", async () => {
    const r = await api.call("trainer_refresh_character", { id: trainer.id });
    notify(r.changed ? t("cast_proposed", { n: r.changed }) : t("cast_same"));
    onDone?.();
  });
  return (
    <div className="mt-1.5 flex flex-wrap items-center gap-2">
      <a className="btn-link" data-hoard-uri={from.uri} href={from.uri}>{t("cast_from", { app: appName(from.app) })}</a>{at && <span>{t("cast_at", { when: at })}</span>}
      {why.length > 0 && <span className="help">{t("cast_why", { types: (from.mood.types || []).map((x) => typeName(x, lang).toLowerCase()).join(", "), why: why.join(", ") })}</span>}
      {from.uri && <Busy busy={busy.r} className="btn btn-sm" onClick={refresh}>{t("cast_refresh")}</Busy>}
    </div>
  );
}
