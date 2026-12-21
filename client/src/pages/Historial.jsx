// Every battle with its result; open one to replay it.
import React, { useState } from "react";
import { api } from "../api.js";
import { useApp } from "../context.js";
import { Busy, Empty, ErrorBox, Icon, ICONS, Rel, Spinner, Tabs, useBusy, useLoad, useNarrow } from "../components/ui.jsx";
import { Avatar, MonIcon } from "../components/silver.jsx";
import { rowProps } from "../components/table.js";
import { thing } from "../gestures.js";
import { battleTitle, loc, winnerName } from "../loc.js";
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
    <div className="row-item battle-row">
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

function TableSide({ seat, won, over, lang }) {
  return (
    <span className={`bt-side ${over && !won ? "is-lost" : ""}`}>
      <Avatar url={seat.avatar_url} name={loc(seat, lang)} size={28} />
      <span className="trunc bt-name">{loc(seat, lang)}</span>
      <span className="bt-team">{(seat.team || []).map((m, i) => <span key={i} className={m.fainted ? "is-out" : ""}><MonIcon species={m.species} size={24} /></span>)}</span>
    </span>
  );
}

/** The battles as a table: both teams as they ended, how long it took and when. */
export function BattleTable({ battles, selected = "", onSelect, onDelete }) {
  const { t, lang, go } = useApp();
  const narrow = useNarrow(760);
  const open = (id) => go(`#/combate/${id}`);
  return (
    <table className="h-tabla bt">
      <thead><tr><th>{t("side_a")}</th><th>{t("side_b")}</th><th className="hide-sm">{t("kind")}</th><th className="hide-sm h-num">{t("col_length")}</th><th className="h-num">{t("col_when")}</th>{onDelete && <th className="hide-sm" aria-label={t("delete")} />}</tr></thead>
      <tbody>{battles.map((b) => {
        const over = b.status === "ended";
        return (
          <tr key={b.id} {...thing("battle", b.id, battleTitle(b, lang), "game")} {...rowProps(b.id, { selected, onSelect: onSelect || open, onOpen: open, narrow: narrow || !onSelect })}>
            <td><TableSide seat={b.p1} won={b.winner_side === "p1"} over={over && !!b.winner_side} lang={lang} /></td>
            <td><TableSide seat={b.p2} won={b.winner_side === "p2"} over={over && !!b.winner_side} lang={lang} /></td>
            <td className="hide-sm">{over ? t(`kind_${b.kind}`) : <span className={`h-ins ${b.status === "failed" ? "h-ins-x" : "h-ins-on"}`}>{t(`status_${b.status}`)}</span>}</td>
            <td className="hide-sm h-num">{b.turns ? t("turns_n", { n: b.turns }) : b.mode === "realtime" && b.summary?.seconds ? t("rt_seconds_n", { n: Math.round(b.summary.seconds) }) : ""}</td>
            <td className="h-num bt-when"><Rel ts={b.updated_at} /></td>
            {onDelete && <td className="hide-sm bt-del">{b.status !== "live" && <button type="button" className="btn btn-sm btn-icon btn-ghost" onClick={() => onDelete(b)} aria-label={t("delete")} title={t("delete")}><Icon d={ICONS.trash} size={14} /></button>}</td>}
          </tr>
        );
      })}</tbody>
    </table>
  );
}

/** The chosen battle beside the list: how it ended, told in prose. */
function BattleDetail({ b }) {
  const { t, lang, go, changed } = useApp();
  const [busy, run] = useBusy();
  const told = useLoad(() => (b.status === "ended" ? api.call("battle_tell", { id: b.id, lang }) : Promise.resolve(null)), [b.id, b.status, lang]);
  const lines = (told.data?.markdown || "").split("\n").filter((x) => x.trim() && !/^[#|]/.test(x));
  const again = () => run("again", async () => {
    const x = await api.call("battle_start", { p1: { trainer_id: b.p1.trainer_id, human: false }, p2: { trainer_id: b.p2.trainer_id, human: false } });
    changed();
    go(`#/combate/${x.id}`);
  });
  const copy = async () => { await navigator.clipboard.writeText(told.data.markdown); };
  return (
    <aside className="silver-side" aria-label={battleTitle(b, lang)}>
      <div className="silver-side-pic"><img src={`/api/scenes/battle/${b.id}?v=${b.updated_at}`} alt="" width="960" height="540" /></div>
      <h2>{battleTitle(b, lang)}</h2>
      <div className="silver-side-acts">
        <a className="btn btn-primary" href={`#/combate/${b.id}`}>{b.status === "ended" ? t("replay_open") : t("open")}</a>
        {b.p1.trainer_id && b.p2.trainer_id && <Busy busy={busy.again} className="btn" onClick={again}>{t("ring_rematch")}</Busy>}
        {lines.length > 0 && <button type="button" className="btn btn-ghost" onClick={() => run("copy", copy)}>{t("told_copy")}</button>}
      </div>
      <div className="silver-told h-lee" data-look="content">{told.loading && !told.data ? <Spinner /> : lines.map((x, i) => <p key={i}>{x.replace(/\*+/g, "")}</p>)}</div>
    </aside>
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
  const [picked, setPicked] = useState("");
  const narrow = useNarrow(1100);
  const chosen = list.find((b) => b.id === picked) || list[0];
  return (
    <div className="space-y-4">
      <div className="page-head">
        <div className="min-w-0"><h1>{t("nav_history")}</h1></div>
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
            <div className={narrow ? "" : "silver-split"}>
              <div className="min-w-0">
                <BattleTable battles={list} selected={narrow ? "" : chosen?.id} onSelect={narrow ? undefined : setPicked} onDelete={del} />
                {list.length >= limit && <button type="button" className="btn mt-3" onClick={() => setLimit((l) => l + 60)}>{t("load_more")}</button>}
              </div>
              {!narrow && chosen && <BattleDetail b={chosen} />}
            </div>
          )}
      </>}
    </div>
  );
}
