// The cast: the characters other apps keep (a novel's), and bringing them here to fight, alone or in a cup.
import React, { useState } from "react";
import { api } from "../api.js";
import { useApp } from "../context.js";
import { Busy, Empty, ErrorBox, Rel, Spinner, useBusy, useLoad } from "../components/ui.jsx";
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
    if (r.trainers.length) notify(r.trainers.length === 1 ? t("cast_brought_1", { name: r.trainers[0].name }) : t("cast_brought", { n: r.trainers.length }));
    setPicked([]);
    reload();
  });
  const refresh = (c) => run(c.uri, async () => {
    const r = await api.call("trainer_refresh_character", { id: c.trainer.id });
    notify(r.changed ? t("cast_proposed", { n: r.changed }) : t("cast_same"));
    if (r.changed) go(`#/entrenador/${c.trainer.id}`); else reload();
  });
  return (
    <div className="space-y-4">
      <div className="page-head">
        <div className="min-w-0"><h1>{t("nav_cast")}</h1><p className="help">{t("cast_help")}</p></div>
        <div className="flex flex-wrap gap-2">
          <Busy busy={busy.bring} className="btn btn-primary" disabled={!news.length} onClick={() => bring(false)}>{news.length ? t("cast_bring_n", { n: news.length }) : t("cast_bring")}</Busy>
          <Busy busy={busy.cup} className="btn" disabled={picked.length < 2} onClick={() => bring(true)}>{t("cast_cup")}</Busy>
          <a className="btn" href="#/entrenadores">{t("nav_trainers")}</a>
        </div>
      </div>
      <input className="field max-w-xs" type="search" value={q} onChange={(e) => setQ(e.target.value)} placeholder={t("cast_search")} aria-label={t("cast_search")} />
      {error && <ErrorBox error={error} onRetry={reload} />}
      {data && !data.hub && <div className="banner banner-warn">{t("cast_no_hub")} <button type="button" className="btn-link" onClick={reload}>{t("retry")}</button></div>}
      {loading && !data ? <Spinner /> : data?.hub && !list.length ? <Empty title={q ? t("no_matches") : t("cast_empty")}>{!q && t("cast_empty_help")}</Empty> : list.length > 0 && (
        <div className="panel scroll-x p-0"><table className="tbl w-full">
          <thead><tr>
            <th><input type="checkbox" aria-label={t("select_shown")} checked={picked.length > 0 && list.every((c) => picked.includes(c.uri))} onChange={(e) => setPicked(e.target.checked ? list.map((c) => c.uri) : [])} /></th>
            <th>{t("name")}</th><th className="cast-more">{t("description")}</th><th className="cast-more">{t("cast_col_story")}</th><th className="r cast-more">{t("col_when")}</th><th>{t("cast_here")}</th></tr></thead>
          <tbody>{list.map((c) => (
            <tr key={c.uri} data-hoard-thing={c.uri} data-hoard-type="character" data-hoard-title={c.title} tabIndex={0} aria-selected={picked.includes(c.uri)}
              onClick={(e) => { if (!e.target.closest("a, button, input")) toggle(c.uri); }}
              onKeyDown={(e) => { if (e.target !== e.currentTarget) return; const next = e.key === "ArrowDown" ? e.currentTarget.nextElementSibling : e.key === "ArrowUp" ? e.currentTarget.previousElementSibling : null; if (next) { e.preventDefault(); next.focus(); } if (e.key === "Enter") toggle(c.uri); }}>
              <td><input type="checkbox" checked={picked.includes(c.uri)} onChange={() => toggle(c.uri)} aria-label={c.title} /></td>
              <td><b>{c.title}</b></td><td className="cast-more">{c.summary}</td><td className="cast-more">{c.project?.title || c.app_name}</td><td className="r cast-more">{c.updated && <Rel ts={seconds(c.updated)} />}</td>
              <td>{c.trainer ? <span className="flex flex-wrap items-center gap-2"><a className="flex items-center gap-2" href={`#/entrenador/${c.trainer.id}`}><Avatar url={c.trainer.avatar_url} name={c.trainer.name} size={28} /><span className="trunc">{c.trainer.name}</span></a>
                {c.changed && <Busy busy={busy[c.uri]} className="btn btn-sm" title={t("cast_changed")} onClick={() => refresh(c)}>{t("cast_refresh")}</Busy>}</span> : null}</td>
            </tr>
          ))}</tbody>
        </table></div>
      )}
    </div>
  );
}
