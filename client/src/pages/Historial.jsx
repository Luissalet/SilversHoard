// Every battle with its result; open one to replay it.
import React, { useState } from "react";
import { api } from "../api.js";
import { useApp } from "../context.js";
import { Busy, Empty, ErrorBox, Icon, ICONS, Rel, Spinner, Tabs, useBusy, useLoad } from "../components/ui.jsx";
import { Avatar } from "../components/silver.jsx";
import { loc, winnerName } from "../loc.js";
import { thing } from "../marks.js";
import BattleSearch from "../components/BattleSearch.jsx";
import ReplayStatistics from "../components/ReplayStatistics.jsx";
import Notebook from "../components/ReplayMarks.jsx";

export function BattleRow({ b, onDelete }) {
  const { t, lang, changed, confirm } = useApp();
  const [busy, run] = useBusy();
  const cancel = async () => {
    if (!(await confirm({ title: t("cancel_battle"), message: t("cancel_battle_help"), confirmLabel: t("cancel_battle") }))) return;
    run("cancel", async () => { await api.call("battle_cancel", { id: b.id }); changed(); });
  };
  const won = (side) => b.winner_side === side;
  const winner = winnerName(b, lang);
  return (
    <div className="row-item battle-row" {...thing("battle", b.id, `${loc(b.p1, lang)} vs ${loc(b.p2, lang)}`, "game")}>
      <a href={`#/combate/${b.id}`} className="flex min-w-0 flex-1 items-center gap-3">
        <span className={`vs-side ${won("p1") ? "is-winner" : ""}`}><Avatar url={b.p1.avatar_url} name={loc(b.p1, lang)} size={34} /><span className="trunc">{loc(b.p1, lang)}</span></span>
        <span className="help">vs</span>
        <span className={`vs-side ${won("p2") ? "is-winner" : ""}`}><Avatar url={b.p2.avatar_url} name={loc(b.p2, lang)} size={34} /><span className="trunc">{loc(b.p2, lang)}</span></span>
      </a>
      <span className="hide-sm chip">{t(`kind_${b.kind}`)}</span>
      {b.mode === "realtime" && <span className="hide-sm chip chip-rt">{t("rt_chip")}</span>}
      <span className={`chip ${b.status === "live" ? "chip-accent" : b.status === "running" ? "chip-amber" : b.status === "failed" ? "chip-danger" : ""}`}>
        {b.status === "ended" ? (b.winner_name ? t("winner_short", { name: winner }) : t("tie")) : t(`status_${b.status}`)}
      </span>
      <span className="hide-sm help num w-[70px] text-right">{b.turns ? t("turns_n", { n: b.turns }) : b.mode === "realtime" && b.summary?.seconds ? t("rt_seconds_n", { n: Math.round(b.summary.seconds) }) : ""}</span>
      <span className="hide-sm help w-[90px] text-right"><Rel ts={b.updated_at} /></span>
      {["live", "running"].includes(b.status) && <Busy busy={busy.cancel} className="btn btn-sm" onClick={cancel}>{t("cancel_battle")}</Busy>}
      {onDelete && b.status !== "live" && <button type="button" className="btn btn-sm btn-icon btn-ghost" onClick={() => onDelete(b)} aria-label={t("delete")}><Icon d={ICONS.trash} size={14} /></button>}
    </div>
  );
}

const KINDS = ["", "play", "watch", "gym", "league", "series", "tournament", "cup", "friend"];
const VIEWS = ["battles", "search", "notebook", "stats"];

/** What the history shows lives in its address (#/historial?ver=search&species=...), so Back, a reload or a shared link return to it. */
export default function Historial({ query }) {
  const { t, go, confirm, notify, changed } = useApp();
  const view = VIEWS.includes(query?.get("ver")) ? query.get("ver") : "battles";
  const kind = KINDS.includes(query?.get("kind")) ? query.get("kind") : "";
  const [limit, setLimit] = useState(60);
  const open = (changes) => {
    const next = new URLSearchParams(query || "");
    for (const [key, value] of Object.entries(changes)) value ? next.set(key, value) : next.delete(key);
    next.delete("from");
    const text = next.toString();
    go(`#/historial${text ? `?${text}` : ""}`);
  };
  const { data, error, loading, reload } = useLoad(() => api.call("battles_list", { kind, limit }, { timeoutMs: 15000 }), [kind, limit]);
  const [, run] = useBusy();
  const del = async (b) => {
    if (!(await confirm({ title: t("delete_battle"), message: t("delete_battle_msg") }))) return;
    run("del", async () => { await api.call("battles_delete", { ids: [b.id] }); notify(t("deleted")); reload(); changed(); });
  };
  const list = data?.battles || [];
  return (
    <div className="space-y-4">
      <div className="page-head">
        <div className="min-w-0"><h1>{t("nav_history")}</h1><p className="help hide-sm">{t("history_help")}</p></div>
        {view !== "notebook" && <select className="field max-w-[220px]" value={kind} onChange={(e) => open({ kind: e.target.value, offset: "" })} aria-label={t("kind")}>
          {KINDS.map((k) => <option key={k} value={k}>{k ? t(`kind_${k}`) : t("all_kinds")}</option>)}
        </select>}
      </div>
      <Tabs value={view} onChange={(id) => open({ ver: id === "battles" ? "" : id })} tabs={VIEWS.map((id) => ({ id, label: t(`hv_${id}`) }))} />
      {view === "stats" && <ReplayStatistics kind={kind} />}
      {view === "search" && <BattleSearch kind={kind} query={query} onQuery={open} renderBattle={(b) => <BattleRow b={b} />} />}
      {view === "notebook" && <Notebook />}
      {view === "battles" && <>
        {error ? <ErrorBox error={{ ...error, message: t("history_load_failed") }} onRetry={reload} />
          : loading && !data ? <Spinner /> : list.length === 0 ? <Empty icon={ICONS.list} title={t("no_battles")}>{t("no_battles_help")}</Empty> : (
            <div className="panel divide-list p-0">{list.map((b) => <BattleRow key={b.id} b={b} onDelete={del} />)}</div>
          )}
        {list.length >= limit && <button type="button" className="btn" onClick={() => setLimit((l) => l + 60)}>{t("load_more")}</button>}
      </>}
    </div>
  );
}
