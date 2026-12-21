// Every trainer: your own, friends', in-game characters and random ones. Create one, import, or roll a random one.
import React, { useEffect, useState } from "react";
import { api } from "../api.js";
import { useApp } from "../context.js";
import { Busy, Empty, ErrorBox, Field, Icon, ICONS, Modal, Spinner, useBusy, useLoad, useNarrow, useStored } from "../components/ui.jsx";
import { useCopilotRefresh } from "../components/hooks.js";
import { nameOf } from "../battle/dex.js";
import { thing } from "../gestures.js";
import { loc } from "../loc.js";
import MadeFrom from "../components/MadeFrom.jsx";
import { rowProps } from "../components/table.js";
import { Avatar, FormatSelect, MonIcon, TeamStrip, TrainerFilters, useCharacterCatalog, originLabel } from "../components/silver.jsx";

function NewTrainer({ onClose }) {
  const { t, go, changed, settings } = useApp();
  const [name, setName] = useState("");
  const [paste, setPaste] = useState("");
  const [format, setFormat] = useState(settings.default_format || "gen9nationaldexag");
  const [busy, run] = useBusy();
  const create = () => run("c", async () => {
    const tr = await api.call("trainer_create", { name, paste: paste.trim(), format });
    changed();
    go(`#/entrenador/${tr.id}${tr.team.length ? "" : "?builder=1"}`);
  });
  const random = () => run("r", async () => {
    const team = await api.call("team_random", { format: "gen9randombattle" });
    const text = await api.call("team_import", { text: JSON.stringify(team.sets) });
    setPaste(text.paste);
  });
  return (
    <Modal title={t("new_trainer")} onClose={onClose} wide
      footer={<><button type="button" className="btn" onClick={onClose}>{t("cancel")}</button><Busy busy={busy.c} className="btn btn-primary" disabled={!name.trim()} onClick={create}>{t("create")}</Busy></>}>
      <p className="help">{t("new_trainer_help")}</p>
      <Field label={t("name")}><input className="field" value={name} onChange={(e) => setName(e.target.value)} maxLength={60} /></Field>
      <Field label={t("format")}><FormatSelect id="new-format" value={format} onChange={setFormat} /></Field>
      <Field label={t("team_paste_optional")} hint={t("team_paste_help")}>
        <textarea className="field" rows={6} value={paste} onChange={(e) => setPaste(e.target.value)} placeholder={"Garchomp @ Choice Scarf\nAbility: Rough Skin\n- Earthquake\n- Outrage"} />
      </Field>
      <Busy busy={busy.r} className="btn btn-sm" onClick={random}>{t("fill_random_team")}</Busy>
    </Modal>
  );
}

const record = (r) => (r.wins + r.losses + r.ties ? `${r.wins}–${r.losses}${r.ties ? `–${r.ties}` : ""}` : "");

/** The chosen trainer beside the list: who they are, with whom they fight and what to do with them. */
function TrainerDetail({ tr, onChanged }) {
  const { t, lang, go } = useApp();
  const full = useLoad(() => api.call("trainer_get", { id: tr.id }), [tr.id, tr.updated_at]);
  const summary = full.data?.id === tr.id ? full.data.summary : null;
  const fight = () => { localStorage.setItem("silver-seat-2", JSON.stringify({ trainer_id: tr.id, human: false })); go("#/combatir"); };
  return (
    <aside className="silver-side" aria-label={loc(tr, lang)}>
      <div className="silver-side-person" data-look="content"><Avatar url={tr.avatar_url} name={loc(tr, lang)} size={150} /></div>
      <h2 className="text-[15px]">{loc(tr, lang)}</h2>
      {tr.title && <div className="help">{loc(tr, lang, "title")}</div>}
      <div className="silver-side-acts">
        <button type="button" className="btn btn-primary" onClick={fight}>{t("fight")}</button>
        <a className="btn" href={`#/entrenador/${tr.id}`}>{t("open")}</a>
      </div>
      <MadeFrom trainer={tr} onDone={onChanged} />
      <div className="silver-roster">
        {(summary || tr.species.map((s) => ({ species: s }))).map((m, i) => (
          <div key={i} className="silver-roster-row"><MonIcon species={m.species} spriteid={m.sprite_id} size={34} /><span className="min-w-0"><b className="trunc block">{m.nickname || m.species}</b>
            <small className="trunc block">{m.moves ? m.moves.map((x) => nameOf("move", x.name, lang)).join(", ") : " "}</small></span></div>
        ))}
      </div>
      {tr.dialogue?.intro && <p className="silver-quote h-lee" data-look="content">{tr.dialogue.intro}</p>}
      {tr.notes && <p className="help">{tr.notes.slice(0, 320)}{tr.notes.length > 320 ? "…" : ""}</p>}
    </aside>
  );
}

export default function Entrenadores({ query }) {
  const { t, lang, changed, go, notify, confirm } = useApp();
  const [q, setQ] = useState("");
  const [origin, setOrigin] = useStored("silver-trainer-origin", "");
  const [game, setGame] = useStored("silver-trainer-game", "");
  const [region, setRegion] = useStored("silver-trainer-region", "");
  const catalog = useCharacterCatalog();
  const [showNew, setShowNew] = useState(false);
  const [view, setView] = useStored("silver-trainer-view", "list");
  const [picked, setPicked] = useStored("silver-trainer-picked", "");
  const narrow = useNarrow(1100);
  const asked = query?.get("nuevo") === "1";
  useEffect(() => { if (asked) setShowNew(true); }, [asked]);
  const [showTrash, setShowTrash] = useState(false);
  const { data, error, loading, reload } = useLoad(() => api.call("trainers_list", { query: q, origin, game, region }), [q, origin, game, region]);
  const trash = useLoad(() => (showTrash ? api.call("trash_list") : Promise.resolve(null)), [showTrash]);
  useCopilotRefresh(reload);
  const [busy, run] = useBusy();
  const random = () => run("rnd", async () => { const tr = await api.call("trainer_random", {}); changed(); go(`#/entrenador/${tr.id}`); });
  const list = data?.trainers || [];
  const restore = (kind, id) => run(`r${id}`, async () => { await api.call("trash", { kind, ids: [id], action: "restore" }); notify(t("restored")); trash.reload(); reload(); changed(); });
  const purge = async (kind, id) => {
    if (!(await confirm({ title: t("purge"), message: t("purge_msg") }))) return;
    run(`p${id}`, async () => { await api.call("trash", { kind, ids: [id], action: "purge" }); trash.reload(); });
  };
  const open = (id) => go(`#/entrenador/${id}`);
  const chosen = list.find((x) => x.id === picked) || list[0];
  const attrs = (tr) => thing("trainer", tr.id, loc(tr, lang), "character");
  return (
    <div className="space-y-3">
      <div className="page-head">
        <div className="min-w-0"><h1>{t("nav_trainers")}</h1></div>
        <div className="flex flex-wrap gap-2">
          <button type="button" className="btn btn-primary" onClick={() => setShowNew(true)}><Icon d={ICONS.plus} size={14} /> {t("new_trainer")}</button>
          <Busy busy={busy.rnd} className="btn" onClick={random}>{t("random_trainer")}</Busy>
          <a className="btn" href="#/personajes">{t("from_games")}</a>
          <a className="btn" href="#/compartir">{t("import")}</a>
        </div>
      </div>
      <div className="flex flex-wrap items-center gap-2">
        <input className="field max-w-xs" placeholder={t("search_trainers")} value={q} onChange={(e) => setQ(e.target.value)} aria-label={t("search_trainers")} />
        <TrainerFilters games={catalog.data?.games || []} {...{ origin, setOrigin, game, setGame, region, setRegion }} />
        <span className="flex-1" />
        <div className="seg" role="group" aria-label={t("chars_view")}>
          {["list", "shelf"].map((v) => <button key={v} type="button" aria-pressed={view === v} onClick={() => setView(v)}>{t(`view_${v}`)}</button>)}
        </div>
        <button type="button" className="btn btn-ghost" aria-pressed={showTrash} onClick={() => setShowTrash((s) => !s)}><Icon d={ICONS.trash} size={13} /> {t("trash")}</button>
      </div>
      {catalog.error && <ErrorBox error={catalog.error} onRetry={catalog.reload} />}
      {error && <ErrorBox error={error} onRetry={reload} />}
      {loading && !data ? <Spinner /> : list.length === 0 ? (
        <Empty icon={ICONS.plus} title={t("no_trainers")} action={<a className="btn btn-primary" href="#/personajes">{t("install_canon")}</a>}>{t("no_trainers_help")}</Empty>
      ) : (
        <div className={narrow ? "" : "silver-split"}>
          {view === "list" ? (
            <table className="h-tabla tt">
              <thead><tr><th>{t("name")}</th><th className="hide-sm">{t("title_field")}</th><th>{t("col_team")}</th><th className="hide-sm">{t("col_ai")}</th><th className="hide-sm">{t("col_origin")}</th><th className="h-num">{t("col_record")}</th></tr></thead>
              <tbody>{list.map((tr) => (
                <tr key={tr.id} {...attrs(tr)} {...rowProps(tr.id, { selected: narrow ? "" : chosen?.id, onSelect: setPicked, onOpen: open, narrow })}>
                  <td><span className="bt-side"><Avatar url={tr.avatar_url} name={loc(tr, lang)} size={28} /><b className="trunc">{loc(tr, lang)}</b>{tr.favorite ? <Icon d={ICONS.star} size={12} fill="currentColor" /> : null}</span></td>
                  <td className="hide-sm">{loc(tr, lang, "title")}</td>
                  <td><TeamStrip species={tr.species} size={26} /></td>
                  <td className="hide-sm">{t(`lvl_${tr.ai_level}`)}</td>
                  <td className="hide-sm">{tr.made_from?.name ? t("nav_cast") : originLabel(t, tr.origin)}</td>
                  <td className="h-num">{record(tr.record)}</td>
                </tr>
              ))}</tbody>
            </table>
          ) : (
            <div className="silver-shelf" data-look="content">
              {list.map((tr) => (
                <button key={tr.id} type="button" className="silver-stand" {...attrs(tr)} aria-pressed={!narrow && chosen?.id === tr.id} onClick={() => (narrow ? open(tr.id) : setPicked(tr.id))} onDoubleClick={() => open(tr.id)}>
                  <Avatar url={tr.avatar_url} name={loc(tr, lang)} size={104} /><b className="trunc">{loc(tr, lang)}</b><TeamStrip species={tr.species} size={18} />
                </button>
              ))}
            </div>
          )}
          {!narrow && chosen && <TrainerDetail tr={chosen} onChanged={reload} />}
        </div>
      )}
      {showTrash && (
        <div className="panel space-y-2">
          <h2>{t("trash")}</h2>
          {!trash.data ? <Spinner /> : [...trash.data.trainers.map((x) => ["trainer", x]), ...trash.data.gyms.map((x) => ["gym", x]), ...trash.data.leagues.map((x) => ["league", x])].length === 0 ? <p className="help">{t("trash_empty")}</p> : (
            <div className="divide-list">
              {[...trash.data.trainers.map((x) => ["trainer", x]), ...trash.data.gyms.map((x) => ["gym", x]), ...trash.data.leagues.map((x) => ["league", x])].map(([kind, x]) => (
                <div key={x.id} className="row-item">
                  <span className="chip">{t(`kind_obj_${kind}`)}</span>
                  <span className="min-w-0 flex-1 trunc">{loc(x, lang)}</span>
                  <button type="button" className="btn btn-sm" onClick={() => restore(kind, x.id)}>{t("restore")}</button>
                  <button type="button" className="btn btn-sm btn-danger" onClick={() => purge(kind, x.id)}>{t("purge")}</button>
                </div>
              ))}
            </div>
          )}
        </div>
      )}
      {showNew && <NewTrainer onClose={() => { setShowNew(false); if (asked) go("#/entrenadores"); }} />}
    </div>
  );
}
