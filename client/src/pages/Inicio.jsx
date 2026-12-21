// Home: the two corners ready to fight, the last battles and what is going on.
import React, { useEffect } from "react";
import { api } from "../api.js";
import { useApp } from "../context.js";
import { Busy, Icon, ICONS, Section, useBusy, useLoad, useStored } from "../components/ui.jsx";
import { Avatar, JobProgress, useTrainers } from "../components/silver.jsx";
import { BattleTable } from "./Historial.jsx";
import { PreparedList } from "../components/GameSession.jsx";
import Ring from "../components/Ring.jsx";
import { loc } from "../loc.js";

export default function Inicio() {
  const { t, lang, ov, go, changed, version } = useApp();
  const [busy, run] = useBusy();
  const [p1, setP1] = useStored("silver-seat-1", { trainer_id: "", human: true });
  const [p2, setP2] = useStored("silver-seat-2", { trainer_id: "", human: false });
  const list = useTrainers();
  const recent = useLoad(() => api.call("battles_list", { limit: 40 }), [version]);
  const alive = (id) => list.some((x) => x.id === id);
  const another = () => {
    const others = list.filter((x) => x.id !== p1.trainer_id && x.id !== p2.trainer_id && x.species.length);
    if (others.length) setP2({ trainer_id: others[Math.floor(Math.random() * others.length)].id, human: false });
  };
  useEffect(() => {
    if (!list.length) return;
    if (!alive(p1.trainer_id)) setP1({ trainer_id: (list.find((x) => x.origin === "own" && x.species.length) || list[0]).id, human: true });
    else if (!alive(p2.trainer_id) || p2.trainer_id === p1.trainer_id) another();
  }, [list.length, p1.trainer_id, p2.trainer_id]);   // eslint-disable-line react-hooks/exhaustive-deps
  const start = (human) => run(human ? "go" : "watch", async () => {
    const battle = await api.call("battle_start", { p1: { trainer_id: p1.trainer_id, human }, p2: { trainer_id: p2.trainer_id, human: false } });
    changed();
    go(`#/combate/${battle.id}`);
  });
  const ready = alive(p1.trainer_id) && alive(p2.trainer_id);
  const going = [ov?.prepared, ov?.live_battles, ov?.jobs, ov?.active_runs].some((x) => x?.length);
  const battles = recent.data?.battles || [];
  return (
    <div className="silver-home">
      <div className="page-head">
        <h1>{t("nav_home")}</h1><span className="h-crece" />
        <a className="btn btn-ghost" href="#/entrenadores?nuevo=1"><Icon d={ICONS.plus} size={14} /> {t("new_trainer")}</a>
        <a className="btn btn-ghost" href="#/gimnasio/nuevo">{t("quick_gym")}</a>
        <a className="btn btn-ghost" href="#/personajes">{t("quick_canon")}</a>
        <a className="btn btn-ghost" href="#/compartir">{t("quick_share")}</a>
      </div>
      <Ring p1={p1} p2={p2} onP1={setP1} onP2={setP2} labels={[t("ring_you"), t("ring_rival")]}
        children={[null, <button key="other" type="button" className="btn btn-sm" onClick={another} disabled={list.length < 3}>{t("ring_another")}</button>]} />
      <div className="silver-ring-foot">
        <Busy busy={busy.go} className="btn btn-primary" disabled={!ready} onClick={() => start(true)}>{t("start_battle")}</Busy>
        <Busy busy={busy.watch} className="btn" disabled={!ready} onClick={() => start(false)}>{t("watch_battle")}</Busy>
        <a className="btn btn-ghost" href="#/combatir">{t("ring_options")}</a>
      </div>
      <div className={`silver-home-cols ${going ? "" : "is-one"}`}>
        <section aria-label={t("recent_battles")} className="min-w-0">
          <div className="silver-sub"><h2>{t("recent_battles")}</h2><a className="btn-link" href="#/historial">{t("nav_history")}</a></div>
          {battles.length > 0 ? <BattleTable battles={battles} /> : recent.data && <div className="empty"><b>{t("no_battles")}</b></div>}
        </section>
        {going && <aside className="min-w-0 space-y-4">
          {(ov?.prepared || []).length > 0 && <Section title={t("gs_prepared")} count={ov.prepared.length}><PreparedList sessions={ov.prepared} /></Section>}
          {(ov?.live_battles || []).length > 0 && <Section title={t("live_now")}>
            <div className="divide-list">{ov.live_battles.map((b) => <a key={b.id} className="row-item" href={`#/combate/${b.id}`}><Avatar url={b.p1.avatar_url} name={b.p1.name} size={28} /><span className="h-crece trunc">{loc(b.p1, lang)} vs {loc(b.p2, lang)}</span><small className="help">{t("turns_n", { n: b.turns })}</small></a>)}</div>
          </Section>}
          {(ov?.jobs || []).length > 0 && <Section title={t("running_jobs")}>
            <div className="divide-list">{ov.jobs.map((j) => <a key={j.id} href={`#/trabajo/${j.id}`} className="row-item"><span className="h-crece trunc">{j.title}</span><span className="w-[130px]"><JobProgress job={j} /></span></a>)}</div>
          </Section>}
          {(ov?.active_runs || []).length > 0 && <Section title={t("challenges")}>
            <div className="divide-list">{ov.active_runs.map((r) => (
              <a key={r.id} href={r.current?.battle_id ? `#/combate/${r.current.battle_id}` : "#/medallas"} className="row-item">
                <Avatar url={r.challenger_avatar_url} name={r.challenger_name} size={28} />
                <span className="h-crece trunc">{r.challenger_name} → {r.target_name}</span>
                <small className="help">{t("stage_of", { n: r.step + 1, total: r.stages.length })}</small>
              </a>))}</div>
          </Section>}
        </aside>}
      </div>
    </div>
  );
}
