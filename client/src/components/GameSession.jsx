// The game session a battle belongs to: prepared from a reservation of another app, played here and saved back there.
import React, { useEffect, useRef, useState } from "react";
import { api } from "../api.js";
import { useApp } from "../context.js";
import { Avatar } from "./silver.jsx";
import { Busy, ErrorBox, Field, Icon, ICONS, Spinner, useBusy } from "./ui.jsx";
import { usePoll } from "./hooks.js";
import { loc } from "../loc.js";

/** A button that opens an item of another app of the family, at its exact place. */
export function FamilyButton({ item, children, className = "btn" }) {
  const { lang } = useApp();
  const root = useRef(null);
  if (!item?.uri) return null;
  const open = async (event) => {
    const button = event.currentTarget;
    const links = window.hoardLinks;
    if (links) {
      void links.enhance(root.current, { lang, observe: false, describe: false, fallback: "tab" }).open(button, { tab: event.ctrlKey || event.metaKey });
      return;
    }
    const params = new URLSearchParams({ uri: item.uri, ...(item.locator ? { locator: item.locator } : {}) });
    const target = await fetch(`/api/family/open?${params}`).then((r) => r.json()).catch(() => null);
    if (target?.ok && target.url) window.open(target.url, "_blank", "noopener");
  };
  return <span ref={root} className="inline-flex"><button type="button" className={className} data-hoard-uri={item.uri} data-hoard-locator={item.locator || undefined} onClick={open}>{children}</button></span>;
}

export function whenText(iso, lang) {
  const at = iso ? new Date(iso) : null;
  if (!at || Number.isNaN(at.getTime())) return "";
  return new Intl.DateTimeFormat(lang === "en" ? "en-GB" : "es-ES", { weekday: "long", day: "numeric", month: "long", hour: "2-digit", minute: "2-digit" }).format(at);
}

/** The battle of a reservation before anybody plays it. */
export function PreparedBattle({ battle, setData }) {
  const { t, lang, changed, confirm, go } = useApp();
  const [busy, run] = useBusy();
  const session = battle.session || {};
  const mine = battle.p1?.trainer_id ? battle.p1 : null;
  const play = () => run("play", async () => {
    const b = await api.call("game_session_play", { id: battle.id, lang });
    changed();
    setData(b);
  });
  const remove = async () => {
    if (!(await confirm({ title: t("delete_battle"), message: t("delete_battle_msg") }))) return;
    run("del", async () => { await api.call("battles_delete", { ids: [battle.id] }); changed(); go("#/"); });
  };
  return (
    <div className="space-y-4">
      <div className="page-head">
        <div className="min-w-0">
          <h1 className="trunc">{session.title || t("gs_title")}</h1>
          <div className="help flex flex-wrap items-center gap-2">
            <span className={`chip ${battle.status === "prepared" ? "chip-accent" : ""}`}>{t(`status_${battle.status}`)}</span>
            <span className="chip">{battle.format_info?.name || battle.format}</span>
            {battle.mode === "realtime" && <span className="chip chip-rt">{t("rt_chip")}</span>}
          </div>
        </div>
      </div>
      <section className="panel space-y-4" aria-label={t("gs_title")}>
        {session.start && <p className="m-0"><span className="label">{t("gs_planned")}</span><time dateTime={session.start} style={{ fontSize: 18 }}>{whenText(session.start, lang)}</time></p>}
        {battle.status === "prepared" ? <div className="flex items-center gap-3">
          {mine && <Avatar url={mine.avatar_url} name={loc(mine, lang)} size={64} />}
          <p className="help m-0">{mine ? t("gs_play_help", { name: loc(mine, lang) }) : t("gs_play_help_any")}</p>
        </div> : <p className="help m-0">{t("gs_cancelled")}</p>}
        <div className="flex flex-wrap gap-2">
          {battle.status === "prepared" && <>
            <Busy busy={busy.play} className="btn btn-primary" onClick={play}><Icon d={ICONS.play} size={14} /> {t("gs_play_now")}</Busy>
            <a className="btn" href={`#/combatir?partida=${encodeURIComponent(battle.id)}`}>{t("gs_choose")}</a>
          </>}
          <FamilyButton item={session.origin}>{t("gs_open_plan")}</FamilyButton>
          <Busy busy={busy.del} className="btn btn-ghost" onClick={remove}>{t("delete")}</Busy>
        </div>
      </section>
    </div>
  );
}

/** On a battle of a session: where it stands, the way back, and another battle for the same session. */
export function SessionPanel({ battle, setData }) {
  const { t, lang, changed } = useApp();
  const [busy, run] = useBusy();
  const [minutes, setMinutes] = useState("");
  const [error, setError] = useState(null);
  const session = battle.session;
  const sending = session?.delivery === "sending";
  useEffect(() => { setMinutes(String(session?.minutes || "")); }, [session?.id, session?.minutes]);
  usePoll(async () => {
    const b = await api.call("battle_get", { id: battle.id, since: 10 ** 9 });
    if (b.session?.delivery !== "sending") setData((old) => (old ? { ...old, session: b.session } : old));
  }, 1200, !!sending);
  if (!session) return null;
  const save = () => run("save", async () => {
    setError(null);
    try {
      const next = await api.call("game_session_save", { id: battle.id, minutes: Number(minutes) || 0 });
      setData((old) => (old ? { ...old, session: next } : old));
      changed();
    } catch (e) { setError(e); }
  });
  const played = session.status === "played";
  const done = session.delivery === "done";
  return (
    <section className="panel space-y-3" aria-label={t("gs_title")}>
      <div className="flex flex-wrap items-center gap-x-3 gap-y-1">
        <h2 className="m-0">{session.title || t("gs_title")}</h2>
        {session.start && <time className="help" dateTime={session.start}>{whenText(session.start, lang)}</time>}
      </div>
      <p className="help m-0" role="status">
        {sending ? <><Spinner /> {t("gs_sending")}</> : done ? t("gs_saved", { minutes: session.minutes }) : played ? t(session.delivery === "failed" ? "gs_failed" : "gs_pending") : t("gs_play_help_any")}
      </p>
      {!done && session.error && <p className="help m-0">{session.error}</p>}
      <ErrorBox error={error} />
      {session.battles.length > 1 && <div className="flex flex-wrap gap-2">{session.battles.map((id, i) => (
        <a key={id} className="btn btn-sm" aria-current={id === battle.id ? "page" : undefined} href={`#/combate/${id}`}>{t("gs_battle_n", { n: i + 1 })}</a>))}</div>}
      <div className="flex flex-wrap items-end gap-2">
        {done && <FamilyButton item={session.session} className="btn btn-primary">{t("gs_open_session")}</FamilyButton>}
        {!done && <FamilyButton item={session.origin}>{t("gs_open_plan")}</FamilyButton>}
        {battle.status === "ended" && <a className="btn" href={`#/combatir?partida=${encodeURIComponent(battle.id)}`}>{t("gs_another")}</a>}
        {played && !sending && <>
          <Field label={t("gs_minutes")} className="w-32"><input className="field" type="number" min="1" max="1440" value={minutes} onChange={(e) => setMinutes(e.target.value)} /></Field>
          <Busy busy={busy.save} className="btn" onClick={save}>{t(done ? "gs_save" : "gs_retry")}</Busy>
        </>}
      </div>
    </section>
  );
}

/** Any other finished battle: attach its replay to a session already logged in the game library. */
export function AttachSession({ battle, setData }) {
  const { t, lang, notify } = useApp();
  const [open, setOpen] = useState(false);
  const [rows, setRows] = useState(null);
  const [error, setError] = useState(null);
  const [busy, run] = useBusy();
  if (battle.status !== "ended" || battle.session || !battle.log_length) return null;
  if (battle.game_session) return <FamilyButton item={battle.game_session}>{t("gs_open_session")}</FamilyButton>;
  const load = () => { setOpen(true); run("load", async () => { setError(null); try { setRows((await api.call("game_sessions_recent", {})).sessions); } catch (e) { setError(e); } }); };
  const attach = (session) => run(session.uri, async () => {
    setError(null);
    try {
      const r = await api.call("battle_attach_session", { id: battle.id, session: session.uri });
      setData((old) => (old ? { ...old, game_session: r.session } : old));
      notify(t("gs_attached"));
    } catch (e) { setError(e); }
  });
  if (!open) return <button type="button" className="btn" onClick={load}>{t("gs_attach")}</button>;
  return (
    <section className="panel space-y-2 w-full" aria-label={t("gs_attach")}>
      <div className="flex flex-wrap items-center justify-between gap-2"><h2 className="m-0">{t("gs_attach")}</h2>
        <button type="button" className="btn btn-sm" onClick={() => setOpen(false)}>{t("cancel")}</button></div>
      <p className="help m-0">{t("gs_attach_help")}</p>
      <ErrorBox error={error} onRetry={load} />
      {busy.load && <Spinner />}
      {rows && !rows.length && <p className="help">{t("gs_attach_empty")}</p>}
      {rows && <div className="divide-list">{rows.map((s) => (
        <div key={s.uri} className="row-item">
          <span className="min-w-0 flex-1"><b className="trunc block">{s.game}</b><span className="help">{whenText(s.played_at, lang)} · {s.minutes} min{s.notes ? ` · ${s.notes}` : ""}</span></span>
          <Busy busy={busy[s.uri]} className="btn btn-sm" onClick={() => attach(s)}>{t("gs_attach").split(" ")[0]}</Busy>
        </div>))}</div>}
    </section>
  );
}

/** Reserved games waiting to be played, on the home page. */
export function PreparedList({ sessions }) {
  const { t, lang } = useApp();
  return <div className="panel divide-list p-0">{sessions.map((s) => (
    <a key={s.id} className="row-item" href={`#/combate/${s.battles[0]}`}>
      <span className="min-w-0 flex-1"><b className="trunc block">{s.title || t("gs_title")}</b><span className="help">{[whenText(s.start, lang), s.format].filter(Boolean).join(" · ")}</span></span>
      <span className="chip chip-accent">{t("status_prepared")}</span>
    </a>))}</div>;
}
