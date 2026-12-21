// The cast: the characters other apps keep (a novel's), and bringing them here to fight, alone or in a cup.
import React, { useState } from "react";
import { api } from "../api.js";
import { useApp } from "../context.js";
import { Busy, ErrorBox, Rel, Spinner, useBusy, useLoad } from "../components/ui.jsx";
import { useCopilotRefresh } from "../components/hooks.js";
import { Avatar } from "../components/silver.jsx";

const seconds = (value) => (typeof value === "string" ? Date.parse(value) / 1000 : value);

export default function Reparto() {
  const { t, lang, go, notify, changed } = useApp();
  const [q, setQ] = useState("");
  const [picked, setPicked] = useState([]);
  const [busy, run] = useBusy();
  const { data, error, loading, reload } = useLoad(() => api.call("cast_list", { query: q }), [q]);
  useCopilotRefresh(reload);
  const list = data?.characters || [];
  const chosen = list.filter((c) => picked.includes(c.uri));
  const news = chosen.filter((c) => !c.trainer);
  const toggle = (uri) => setPicked((p) => (p.includes(uri) ? p.filter((x) => x !== uri) : [...p, uri]));
  const bring = (cup) => run(cup ? "cup" : "bring", async () => {
    const r = await api.call("cast_bring", { uris: picked, cup, lang, title: cup ? chosen[0]?.project?.title || "" : "" });
    if (r.failed.length) notify(t("cast_failed", { n: r.failed.length, why: r.failed[0].error }), "error");
    changed();
    if (r.cup) { go(`#/copa/${r.cup.id}`); return; }
    if (r.trainers.length) notify(t("cast_brought", { n: r.trainers.length }));
    setPicked([]);
    reload();
  });
  const refresh = (c) => run(c.uri, async () => {
    const r = await api.call("trainer_refresh_character", { id: c.trainer.id });
    notify(r.changed ? t("cast_proposed", { n: r.changed }) : t("cast_same"));
    if (r.changed) go(`#/entrenador/${c.trainer.id}`); else reload();
  });
  return (
    <div className="space-y-3">
      <div className="page-head">
        <h1>{t("nav_cast")}</h1>
        <input className="field max-w-[240px]" type="search" value={q} onChange={(e) => setQ(e.target.value)} placeholder={t("cast_search")} aria-label={t("cast_search")} />
        <span className="h-crece" />
        <Busy busy={busy.cup} className="btn" disabled={picked.length < 2} onClick={() => bring(true)}>{t("cast_cup")}</Busy>
        <Busy busy={busy.bring} className="btn btn-primary" disabled={!news.length} onClick={() => bring(false)}>{news.length ? t("cast_bring_n", { n: news.length }) : t("cast_bring")}</Busy>
      </div>
      {error && <ErrorBox error={error} onRetry={reload} />}
      {data && !data.hub && <div className="banner">{t("cast_no_hub")} <button type="button" className="btn-link" onClick={reload}>{t("retry")}</button></div>}
      {loading && !data ? <Spinner /> : data?.hub && !list.length ? <div className="empty"><b>{q ? t("no_matches") : t("cast_empty")}</b>{!q && <span>{t("cast_empty_help")}</span>}</div> : list.length > 0 && (
        <table className="h-tabla ct">
          <thead><tr>
            <th className="ct-pick"><input type="checkbox" className="h-cas" aria-label={t("select_shown")} checked={picked.length > 0 && list.every((c) => picked.includes(c.uri))} onChange={(e) => setPicked(e.target.checked ? list.map((c) => c.uri) : [])} /></th>
            <th>{t("name")}</th><th className="hide-sm">{t("description")}</th><th className="hide-sm">{t("cast_col_story")}</th><th className="hide-sm h-num">{t("col_when")}</th><th>{t("cast_here")}</th></tr></thead>
          <tbody>{list.map((c) => (
            <tr key={c.uri} data-hoard-thing={c.uri} data-hoard-type="character" data-hoard-title={c.title} tabIndex={0} aria-selected={picked.includes(c.uri)}
              onClick={(e) => { if (!e.target.closest("a, button, input")) toggle(c.uri); }}
              onKeyDown={(e) => { if (e.target !== e.currentTarget) return; const next = e.key === "ArrowDown" ? e.currentTarget.nextElementSibling : e.key === "ArrowUp" ? e.currentTarget.previousElementSibling : null; if (next) { e.preventDefault(); next.focus(); } if (e.key === "Enter") toggle(c.uri); }}>
              <td className="ct-pick"><input type="checkbox" className="h-cas" checked={picked.includes(c.uri)} onChange={() => toggle(c.uri)} aria-label={c.title} /></td>
              <td><b>{c.title}</b></td><td className="hide-sm ct-text">{c.summary}</td><td className="hide-sm">{c.project?.title || c.app_name}</td><td className="hide-sm h-num">{c.updated && <Rel ts={seconds(c.updated)} />}</td>
              <td>{c.trainer ? <span className="bt-side"><a className="bt-side" href={`#/entrenador/${c.trainer.id}`}><Avatar url={c.trainer.avatar_url} name={c.trainer.name} size={28} /><span className="trunc">{c.trainer.name}</span></a>
                {c.changed && <Busy busy={busy[c.uri]} className="btn btn-sm" title={t("cast_changed")} onClick={() => refresh(c)}>{t("cast_refresh")}</Busy>}</span> : null}</td>
            </tr>
          ))}</tbody>
        </table>
      )}
    </div>
  );
}
