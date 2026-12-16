// The replay notebook: noted moments of a battle (on its page) and all of them (in the history).
import React, { useState } from "react";
import { api } from "../api.js";
import { useApp } from "../context.js";
import { battleTitle } from "../loc.js";
import { Busy, ErrorBox, Field, Icon, ICONS, Section, Spinner, useBusy, useLoad } from "./ui.jsx";

const TICKS = 30;
const where = (mark, t) => (mark.mode === "realtime" ? t("rm_at", { n: Math.round(mark.position / TICKS) }) : t("rm_turn", { n: mark.position }));

async function copyTurn(uri, t, notify) {
  try { await navigator.clipboard.writeText(uri); notify(t("rm_copied")); }
  catch { window.prompt(t("rm_copy"), uri); }
}

function MarkRow({ mark, onChange, withBattle }) {
  const { t, lang, notify } = useApp();
  const [busy, run] = useBusy();
  const remove = () => run("x", async () => { await api.call("replay_mark_remove", { id: mark.id }); onChange(); });
  return (
    <div className="row-item">
      <a href={mark.path} className="min-w-0 flex-1">
        <b className="trunc block">{mark.title || where(mark, t)}</b>
        <span className="help">{[mark.title && where(mark, t), withBattle && mark.battle && battleTitle(mark.battle, lang), mark.note].filter(Boolean).join(" · ")}</span>
      </a>
      <button type="button" className="btn btn-sm" onClick={() => copyTurn(`${mark.source}#${encodeURIComponent(mark.locator)}`, t, notify)}>{t("rm_copy")}</button>
      <Busy busy={busy.x} className="btn btn-sm btn-icon btn-ghost" onClick={remove} aria-label={t("rm_remove")} title={t("rm_remove")}><Icon d={ICONS.trash} size={14} /></Busy>
    </div>
  );
}

/** On a finished battle: note the turn on screen (or a second of a real-time replay) and go back to the noted ones. */
export function BattleMarks({ battle, turn = 0 }) {
  const { t, notify } = useApp();
  const realtime = battle.mode === "realtime";
  const { data, error, reload } = useLoad(() => api.call("replay_marks", { battle_id: battle.id }), [battle.id]);
  const [title, setTitle] = useState("");
  const [second, setSecond] = useState(0);
  const [busy, run] = useBusy();
  const position = realtime ? Math.max(0, Math.round(Number(second) * TICKS)) : turn;
  const uri = `hoard://silver/battle/${encodeURIComponent(battle.id)}#${encodeURIComponent(`${realtime ? "tick" : "turn"}:${position}`)}`;
  const save = () => run("save", async () => {
    await api.call("replay_mark_save", { battle_id: battle.id, position, title });
    setTitle("");
    notify(t("rm_saved"));
    reload();
  });
  return (
    <section className="panel space-y-3" aria-label={t("rm_moments")}>
      <h2 className="m-0">{t("rm_moments")}</h2>
      <form className="flex flex-wrap items-end gap-2" onSubmit={(e) => { e.preventDefault(); save(); }}>
        {realtime && <Field label={t("rm_second")} className="w-44"><input className="field" type="number" min="0" step="0.5" value={second} onChange={(e) => setSecond(e.target.value)} /></Field>}
        <Field label={t("rm_name")} className="w-full sm:w-auto sm:flex-1"><input className="field" maxLength={160} value={title} onChange={(e) => setTitle(e.target.value)} /></Field>
        <Busy busy={busy.save} type="submit" className="btn">{realtime ? t("rm_save_moment") : t("rm_save_turn", { n: turn })}</Busy>
        <button type="button" className="btn" onClick={() => copyTurn(uri, t, notify)}>{t("rm_copy")}</button>
      </form>
      <ErrorBox error={error} onRetry={reload} />
      {!!data?.marks.length && <div className="divide-list">{data.marks.map((m) => <MarkRow key={m.id} mark={m} onChange={reload} />)}</div>}
    </section>
  );
}

/** Every noted moment, in the history. */
export default function Notebook() {
  const { t, version } = useApp();
  const [query, setQuery] = useState("");
  const { data, error, reload } = useLoad(() => api.call("replay_marks", { query }), [query, version]);
  if (!data && !error) return <Spinner />;
  if (data && !data.marks.length && !query) return <p className="help">{t("rm_empty")}</p>;
  return (
    <Section title={t("rm_title")} count={data?.marks.length}>
      <input className="field max-w-sm" type="search" value={query} onChange={(e) => setQuery(e.target.value)} placeholder={t("rm_filter")} aria-label={t("rm_filter")} />
      <ErrorBox error={error} onRetry={reload} />
      {!!data?.marks.length && <div className="panel divide-list p-0">{data.marks.map((m) => <MarkRow key={m.id} mark={m} onChange={reload} withBattle />)}</div>}
    </Section>
  );
}
