// The battle screen: the field with both sides (sprites on their platforms, HP cards, team dots, field effects, trainers and their
// lines) and the log. Reads the state kept by useBattlePlayer; draws nothing it does not know.
import React, { useEffect, useMemo, useRef, useState } from "react";
import { L, STATUS_COLORS, STATUS_SHORT, STATUS_SHORT_EN, STAT_SHORT, TYPE_COLORS, TYPE_INK, nameOf, typeName, toID } from "./dex.js";
import { battleT } from "./strings.js";
import { combinationValues, withCombinations } from "./expert-combinations.js";
import SoundButton from "./SoundControl.jsx";
import AbilityBanner from "./AbilityBanner.jsx";
import BallRelease from "./BallRelease.jsx";
import BattleHud, {BallIcon} from "./BattleHud.jsx";
import { useBackdropSetting, useMoveFxSetting, usePrefersReducedMotion } from "./fx/setting.js";
import { backdropFileUrl, backdropUrl, fieldLayer, pixelBackdropUrl, seedOf, weatherLayer } from "./fx/backdrop.js";

const WEATHER_CLASS = { raindance: "w-rain", primordialsea: "w-rain", sunnyday: "w-sun", desolateland: "w-sun", sandstorm: "w-sand", hail: "w-snow",
  snowscape: "w-snow", snow: "w-snow", deltastream: "w-wind" };
const TERRAIN_CLASS = { electricterrain: "t-electric", grassyterrain: "t-grassy", psychicterrain: "t-psychic", mistyterrain: "t-misty" };

function hpColor(frac) {
  if (frac > 0.5) return "var(--hp-ok)";
  if (frac > 0.2) return "var(--hp-mid)";
  return "var(--hp-low)";
}

const KEYFRAMES = {
  // `lunge` ({dx, dy} in px, from the effect layer) sends a striking Pokémon toward its target instead of the small default hop
  // `ps`: Showdown's animation of the move already moves the sprite, so no hop of our own
  move: (back, a) => a?.ps ? [{ transform: "none" }, { transform: "none" }] : [{ transform: "translate(0,0)" }, { transform: a?.lunge ? `translate(${a.lunge.dx}px,${a.lunge.dy}px)` : back ? "translate(26px,-14px)" : "translate(-26px,14px)", offset: 0.4 }, { transform: "translate(0,0)" }],
  // a hit: the sprite flashes white (brightness with no colour) and shakes
  hit: () => [{ transform: "translateX(0)", filter: "brightness(1)" }, { transform: "translateX(-7px)", filter: "brightness(4) saturate(0)", offset: 0.12 },
    { transform: "translateX(6px)", filter: "brightness(1)", offset: 0.35 }, { transform: "translateX(-4px)", filter: "brightness(3) saturate(0)", offset: 0.55 },
    { transform: "translateX(0)", filter: "brightness(1)" }],
  heal: () => [{ filter: "drop-shadow(0 0 0 #6fe08a)" }, { filter: "drop-shadow(0 0 14px #6fe08a)" }, { filter: "drop-shadow(0 0 0 #6fe08a)" }],
  faint: () => [{ transform: "translateY(0)", opacity: 1 }, { transform: "translateY(40px)", opacity: 0 }],
  switch: () => [{ transform: "scale(0.2)", opacity: 0, filter: "brightness(3)" }, { transform: "scale(0.2)", opacity: 0, offset: 0.48 }, { transform: "scale(1)", opacity: 1, filter: "brightness(1)" }],
  status: () => [{ filter: "saturate(1)" }, { filter: "saturate(2.2) hue-rotate(20deg)" }, { filter: "saturate(1)" }],
  boost: () => [{ filter: "brightness(1)" }, { filter: "brightness(1.5)" }, { filter: "brightness(1)" }],
  unboost: () => [{ filter: "brightness(1)" }, { filter: "brightness(0.6)" }, { filter: "brightness(1)" }],
  tera: () => [{ filter: "drop-shadow(0 0 0 #fff)" }, { filter: "drop-shadow(0 0 22px #fff) brightness(1.6)" }, { filter: "drop-shadow(0 0 6px #fff)" }],
};
const DURATION = { move: 420, hit: 420, heal: 600, faint: 650, switch: 720, status: 520, boost: 450, unboost: 450, tera: 900 };

function Sprite({ mon, back, sprites, anim, slotKey, size, scale = 1 }) {
  const reduced = usePrefersReducedMotion();
  const [src, setSrc] = useState("");
  const [failed, setFailed] = useState(0);
  const ref = useRef(null);
  const species = mon?.species || "";
  useEffect(() => {
    setFailed(0);
    setSrc(species ? sprites.pokemon(species, { back, shiny: mon?.shiny }) : "");
    try { ref.current?.getAnimations?.().forEach((a) => a.cancel()); } catch { /* nothing to cancel */ }
  }, [species, mon?.name, back, mon?.shiny, sprites]);
  const mine = anim && anim.key === slotKey ? anim : null;
  useEffect(() => {
    const el = ref.current;
    if (!mine || !el || !el.animate || !KEYFRAMES[mine.type] || reduced && mine.type === "switch") return;
    try {
      el.animate(KEYFRAMES[mine.type](back, mine), { duration: DURATION[mine.type] || 400, easing: "ease-out", fill: mine.type === "faint" ? "forwards" : "none" });
    } catch { /* animations are decoration */ }
  }, [mine?.id]); // eslint-disable-line react-hooks/exhaustive-deps
  if (!mon) return null;
  const onError = () => {
    if (failed === 0) { setSrc(sprites.fallback(species, { back })); setFailed(1); } else setFailed(2);
  };
  const cls = ["b-sprite", back ? "is-back" : "is-front", sprites.pixelated ? "pixelated" : "", mon.fainted ? "is-fainted" : ""];
  return (
    <div className={cls.filter(Boolean).join(" ")} data-fx-pos={slotKey} style={{ "--sprite-size": `${size}px`, "--sprite-scale": scale }}>
      {mine?.type === "switch" && <BallRelease key={mine.id} id={mine.id} back={back} />}
      <div className="b-sprite-img" ref={ref}>
        {failed < 2 && src ? <img key={`${failed}:${src}`} src={src} alt={mon.species} onError={onError} draggable={false} /> : <div className="b-sprite-missing" aria-label={mon.species}>{mon.species.slice(0, 2)}</div>}
      </div>
      {mon.tera && <span className="b-tera-glow" style={{ "--tera": TYPE_COLORS[mon.tera] || "#fff" }} aria-hidden="true" />}
      {mine && (mine.type === "hit" || mine.type === "heal") && mine.delta ? (
        <span key={mine.id} className={`b-float ${mine.delta < 0 ? "is-loss" : "is-gain"}`}>{mine.delta < 0 ? "−" : "+"}{Math.round(Math.abs(mine.delta) * 100)}%</span>
      ) : null}
      {mine && (mine.type === "boost" || mine.type === "unboost") ? <span key={mine.id} className={`b-arrows ${mine.type}`} aria-hidden="true" /> : null}
    </div>
  );
}

function InfoCard({mon, side, lang, exact, t, sprites, reaction, identity, epoch, time, outcome}) {
  if (!mon) return null;
  const boosts = Object.entries(mon.boosts || {}).filter(([,v])=>v);
  const stShort = lang === 'en' ? STATUS_SHORT_EN : STATUS_SHORT;
  return <div className={`b-card hud-card ${side}`}><BattleHud {...{mon,sprites,lang,identity,epoch,time,outcome}} event={reaction?.type} eventId={reaction?.id}
    corner={side === 'me' ? 'left' : 'right'} exact={exact && mon.maxhp !== 100} levelLabel={t('lv')} healthLabel={t('hp')}>
    {mon.status && <span className="b-status" style={{background:STATUS_COLORS[mon.status]}}>{stShort[mon.status] || mon.status}</span>}
    {mon.tera && <span className="b-chip" style={{background:TYPE_COLORS[mon.tera]}}>{typeName(mon.tera,lang)}</span>}
    {boosts.map(([k,v])=><span key={k} className={`b-chip ${v>0?'up':'down'}`}>{L(STAT_SHORT[k] || [k,k],lang)} {v>0?'+':''}{v}</span>)}
  </BattleHud></div>;
}

function TeamDots({ side, total }) {
  const team = side.team || [];
  const n = Math.max(total || 0, team.length);
  return (
    <div className="b-dots" aria-hidden="true">
      {Array.from({ length: n }, (_, i) => {
        const m = team[i];
        const cls = !m || !m.seen ? "unknown" : m.fainted ? "fainted" : m.status ? "status" : "ok";
        return <BallIcon key={i} ball={m?.seen ? m.pokeball : 'unknown'} state={cls === 'fainted' ? 'is-out' : ''} title={m?.seen ? m.name : '?'}/>;
      })}
    </div>
  );
}

function SideConditions({ side, lang }) {
  const entries = Object.entries(side.conditions || {});
  if (!entries.length) return null;
  return (
    <div className="b-conds">
      {entries.map(([k, n]) => <span key={k} className="b-chip">{nameOf("move", k, lang)}{n > 1 ? ` ×${n}` : ""}</span>)}
    </div>
  );
}

export function LogPanel({ log, lang, compact }) {
  const t = battleT(lang);
  const ref = useRef(null);
  useEffect(() => {
    const el = ref.current;
    if (el) el.scrollTop = el.scrollHeight;
  }, [log.length]);
  return (
    <div className={`b-log ${compact ? "compact" : ""}`} ref={ref} aria-live="polite" aria-label={t("log")}>
      {log.map((e, i) => (e.kind === "turn" ? <div key={i} className="b-log-turn">{e.text}</div> : <div key={i} className={`b-log-line k-${e.kind}`}>{e.kind === "combo" ? <strong>{e.text}</strong> : e.text}</div>))}
    </div>
  );
}

/**
 * props: player (useBattlePlayer), seats {p1: {name, avatarUrl, backUrl, winUrl, dialogue}, p2}, me ('p1'|'p2' at the bottom), sprites (makeSprites),
 * lang, exact (show HP numbers), children (controls under the field), bubble ({side, text}) for a trainer line.
 */
/** A Pokémon's portrait with an emotion; falls back to Normal, a battle sprite, then its initials. */
export function Portrait({ sprites, species, emotion = "Normal", num = 0, shiny = false, className = "" }) {
  return <PortraitImage key={`${species}:${emotion}:${num}:${shiny}:${sprites?.server || ""}`} {...{ sprites, species, emotion, num, shiny, className }} />;
}

function PortraitImage({ sprites, species, emotion, num, shiny, className }) {
  const [step, setStep] = useState(0);
  if (!species || !sprites) return null;
  const portrait = step < 2 ? sprites.portrait?.(species, step === 0 ? emotion : "Normal", { num, shiny }) : "";
  const src = portrait || sprites.fallback(species, {shiny});
  if (step > 2) return <span className={`b-portrait ${className}`} aria-label={species}>{species.slice(0, 2)}</span>;
  if (!src) return null;
  return <img key={`${step}:${src}`} className={`b-portrait ${className}`} src={src} alt={species} draggable={false} onError={() => setStep((s) => s + 1)} />;
}

// how a Pokémon looks when its trainer speaks (bubble.mood), and on the result screen
const MOOD = { intro: "Determined", win: "Joyous", lose: "Sad", last: "Determined", on_ko: "Joyous", on_faint: "Sad", on_super: "Happy",
  on_switch: "Determined", last_low: "Worried", after: "Normal", banter: "Normal" };
const other = (side) => (side === "p1" ? "p2" : "p1");
const newTalk = (lines) => ({ lines, at: 0, faint: { p1: 0, p2: 0 }, switched: { p1: 0, p2: 0 }, lastSwitch: { p1: 0, p2: 0 }, last: { p1: false, p2: false }, low: { p1: false, p2: false }, shown: new Set() });

export default function Arena({ player, seats = {}, me = "p1", sprites, lang = "es", exact = true, children, bubble, toolbar, backdrop = "", banter = null, combinations = [] }) {
  const t = battleT(lang);
  const st = player.state;
  const foe = me === "p1" ? "p2" : "p1";
  const anim = player.anim ? { ...player.anim, key: `${player.anim.side}${player.anim.slot}` } : null;
  const doubles = st.gametype === "doubles" || st.gametype === "triples";
  const slots = st.gametype === "triples" ? [0, 1, 2] : doubles ? [0, 1] : [0];
  const weather = WEATHER_CLASS[toID(st.field.weather)] || "";
  const terrain = TERRAIN_CLASS[toID(st.field.terrain)] || "";
  const activeOf = (sid, slot) => {
    const s = st.sides[sid];
    const i = s.active[slot];
    return i === null || i === undefined ? null : s.team[i];
  };
  const fieldLabel = useMemo(() => {
    const parts = [];
    if (st.field.weather) parts.push(nameOf("move", st.field.weather, lang) || st.field.weather);
    if (st.field.terrain) parts.push(nameOf("move", st.field.terrain, lang));
    for (const [k, on] of Object.entries(st.field.pseudo || {})) if (on) parts.push(nameOf("move", k, lang));
    return parts;
  }, [st.field.weather, st.field.terrain, st.field.pseudo, lang]);
  const ended = st.ended;

  // move effects: a canvas layer (loaded on demand) that plays each move between the sprites; off with the setting or reduced motion
  const [fxPref, setFxPref] = useMoveFxSetting();
  const reduced = usePrefersReducedMotion();
  const fxOn = fxPref && !reduced;
  const stageRef = useRef(null);
  const underRef = useRef(null);
  const overRef = useRef(null);
  const [fx, setFx] = useState(null);
  useEffect(() => {
    if (!fxOn) return undefined;
    let dead = false;
    let stage = null;
    let detach = null;
    import("./fx/stage.js").then((m) => {
      if (dead || !stageRef.current || !underRef.current || !overRef.current) return;
      stage = new m.FxStage({ host: stageRef.current, under: underRef.current, over: overRef.current });
      detach = player.attachFx(stage);
      setFx(stage);
    }).catch(() => { /* the effects are decoration: the screen works without them */ });
    return () => { dead = true; detach?.(); stage?.destroy(); setFx(null); };
  }, [fxOn, player]);
  // animations that load per move (Reborn's) start loading as soon as the log names the move
  useEffect(() => { fx?.preloadMoves(player.lines); }, [fx, player.total]); // eslint-disable-line react-hooks/exhaustive-deps
  const fxMons = [];
  for (const sid of [me, foe]) for (const i of slots) fxMons.push({ side: sid, slot: i, status: activeOf(sid, i)?.status || "" });
  const fxSig = fxMons.map((m) => m.status).join(",");
  useEffect(() => { fx?.sync({ weather: st.field.weather, mons: fxMons }); }, [fx, st.field.weather, fxSig]); // eslint-disable-line react-hooks/exhaustive-deps

  // Showdown's backdrop for the format's generation (one per battle, kept in replays) and its weather and terrain overlays
  const [backdropPref] = useBackdropSetting();
  const showdownField = backdropPref !== "silver";
  // a gym's own backdrop (its designer chose it) shows whatever the setting; otherwise the one Showdown would pick
  const bdUrl = useMemo(() => (backdrop ? backdropFileUrl(backdrop)
    : backdropPref === "pixel" ? pixelBackdropUrl(seedOf(`${st.sides.p1.name}|${st.sides.p2.name}|${st.tier}`))
    : showdownField ? backdropUrl({ gen: st.gen, seed: seedOf(`${st.sides.p1.name}|${st.sides.p2.name}|${st.tier}`) }) : ""),
  [backdrop, backdropPref, showdownField, st.gen, st.sides.p1.name, st.sides.p2.name, st.tier]);
  const wLayer = showdownField ? weatherLayer(st.field.weather) : null;
  const fLayer = showdownField ? fieldLayer([st.field.terrain, ...Object.entries(st.field.pseudo || {}).filter(([, on]) => on).map(([k]) => k)]) : null;

  const winnerSide = ended && !st.tie ? (st.sides.p1.name === st.winner ? "p1" : st.sides.p2.name === st.winner ? "p2" : "") : "";
  // the face of a side's Pokémon on the field (or the last one that was)
  const leadOf = (sid) => activeOf(sid, 0) || st.sides[sid].team.find((m) => m.active) || st.sides[sid].team[st.sides[sid].team.length - 1] || null;
  // a portrait that pops up for a moment: in pain at a K.O., determined when it Mega Evolves, uses a Z-Move or Terastallizes
  const [pop, setPop] = useState(null);
  useEffect(() => {
    if (anim?.type === "switch") {
      setPop((p) => p?.side === anim.side && p.slot === (anim.slot ?? 0) ? null : p);
      return undefined;
    }
    if (!anim || !["faint", "tera", "phase"].includes(anim.type)) return undefined;
    const slot = anim.slot ?? 0;
    const mon = activeOf(anim.side, slot);
    if (!mon) return undefined;
    // a change of tactics: the band crosses the field with the trainer's line, for longer so it can be read
    const phase = anim.type === "phase";
    setPop({ id: anim.id, side: anim.side, slot, teamIndex: st.sides[anim.side].active[slot], epoch: player.abilityEpoch,
      species: mon.species, shiny: !!mon.shiny, emotion: anim.type === "faint" ? "Pain" : phase ? "Angry" : "Determined",
      cut: anim.type !== "faint", line: phase ? anim.line || t("phase_change") : "" });
  }, [anim?.id]); // eslint-disable-line react-hooks/exhaustive-deps
  // A new animation must not cancel the old portrait's expiry timer.
  useEffect(() => {
    if (!pop) return undefined;
    const h = setTimeout(() => setPop(null), pop.cut ? (pop.line ? 3200 : 1300) : 1500);
    return () => clearTimeout(h);
  }, [pop]);
  useEffect(() => { setPop(null); }, [player.abilityEpoch]);
  // what the trainers say on their own during the battle: their lines for a knockout, a fainted Pokémon, a super-effective hit or a
  // switch (seats[side].dialogue.on_*), for sending their last Pokémon (last) and for that one falling to half its HP (last_low, once),
  // and the lines the family's model wrote for the AI's moves (banter: [{turn, side, line}])
  const [auto, setAuto] = useState(null);
  const talk = useRef(newTalk(player.lines));
  const atStart = st.turn === 0;
  useEffect(() => {
    if (talk.current.lines !== player.lines || atStart) {
      talk.current = newTalk(player.lines);
      setAuto(null);
    }
  }, [player.lines, atStart]);
  const say = (side, text, mood) => {
    const k = talk.current;
    if (!text || Date.now() - k.at < 2500) return false;
    k.at = Date.now();
    setAuto({ id: `${side}${Date.now()}`, side, text, mood });
    return true;
  };
  useEffect(() => {
    if (!anim) return;
    const k = talk.current;
    const line = (side, key) => seats[side]?.dialogue?.[key] || "";
    if (anim.type === "faint") {
      k.faint[anim.side] = anim.id;
      const o = other(anim.side);
      const first = anim.id % 2 ? [o, "on_ko"] : [anim.side, "on_faint"];
      const second = anim.id % 2 ? [anim.side, "on_faint"] : [o, "on_ko"];
      if (!say(first[0], line(...first), first[1])) say(second[0], line(...second), second[1]);
    } else if (anim.type === "super") {
      if (anim.id % 2 === 0) say(other(anim.side), line(other(anim.side), "on_super"), "on_super");
    } else if (anim.type === "switch") {
      const n = (k.switched[anim.side] += 1);
      const replacing = k.faint[anim.side] > k.lastSwitch[anim.side];
      k.lastSwitch[anim.side] = anim.id;
      // its last Pokémon comes out (a change of tactics on "last" already says that line)
      const s = st.sides[anim.side];
      if (s.teamSize > 1 && s.teamSize - s.team.filter((m) => m.fainted).length === 1 && !k.last[anim.side] && seats[anim.side]?.dialogue?.phase_when !== "last"
        && say(anim.side, line(anim.side, "last"), "last")) k.last[anim.side] = true;
      else if (n > slots.length && !replacing) say(anim.side, line(anim.side, "on_switch"), "on_switch");
    } else if (anim.type === "hit" && anim.delta < 0) {
      // its last Pokémon down to half its HP: the trainer says it, once
      const s = st.sides[anim.side];
      const mon = activeOf(anim.side, anim.slot ?? 0);
      if (mon && mon.hp > 0 && mon.maxhp && mon.hp * 2 <= mon.maxhp && !k.low[anim.side] && s.teamSize - s.team.filter((m) => m.fainted).length === 1
        && say(anim.side, line(anim.side, "last_low"), "last_low")) k.low[anim.side] = true;
    }
  }, [anim?.id]); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => {
    if (!banter?.length || !st.turn) return;
    const k = talk.current;
    const fresh = banter.filter((x) => (x.turn === st.turn || x.turn === st.turn - 1) && !k.shown.has(`${x.turn}${x.side}`));
    const pick = fresh[fresh.length - 1];
    if (pick && say(pick.side, pick.line, "banter")) k.shown.add(`${pick.turn}${pick.side}`);
  }, [st.turn, banter?.length, player.lines]); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => {
    if (!auto) return undefined;
    const h = setTimeout(() => setAuto((a) => (a && a.id === auto.id ? null : a)), 3200);
    return () => clearTimeout(h);
  }, [auto?.id]); // eslint-disable-line react-hooks/exhaustive-deps
  const said = bubble && bubble.text ? bubble : auto;
  const bubbleMon = said && said.text ? leadOf(said.side) : null;
  return (
    <div className="b-wrap">
      <div className="b-main">
        <div className={`b-stage ${weather} ${terrain} ${doubles ? "is-doubles" : ""}${bdUrl ? " has-backdrop" : ""}`} ref={stageRef}>
          <AbilityBanner notices={player.abilities} lang={lang} me={me} resetKey={player.abilityEpoch}/>
          {bdUrl && <div className="b-backdrop" style={{ backgroundImage: `url(${bdUrl})` }} aria-hidden="true" />}
          {fLayer && <div className="b-layer" style={{ backgroundImage: `url(${fLayer.url})`, opacity: fLayer.opacity }} aria-hidden="true" />}
          {wLayer && <div className="b-layer" style={{ backgroundImage: `url(${wLayer.url})`, opacity: wLayer.opacity }} aria-hidden="true" />}
          <div className="b-platform foe" />
          <div className="b-platform me" />
          {fxOn && <canvas className="b-fx under" ref={underRef} aria-hidden="true" />}
          {fxOn && <canvas className="b-fx over" ref={overRef} aria-hidden="true" />}
          {!reduced && (
            <button type="button" className={`b-fx-toggle${fxPref ? " is-on" : ""}`} aria-pressed={fxPref} title={t("move_fx")} aria-label={t("move_fx")}
              onClick={() => setFxPref(!fxPref)}>✦</button>
          )}
          {fieldLabel.length > 0 && <div className="b-field-label">{fieldLabel.join(" · ")}</div>}
          {st.turn > 0 && <div className="b-turn">{t("turn_n", { n: st.turn })}</div>}
          <SoundButton lang={lang} />

          <div className="b-trainer foe">
            {seats[foe]?.avatarUrl && <img src={seats[foe].avatarUrl} alt="" className={sprites.pixelated ? "pixelated" : ""} draggable={false} />}
            <span className="trunc">{st.sides[foe].name !== foe ? st.sides[foe].name : seats[foe]?.name}</span>
          </div>
          <div className="b-trainer me">
            {seats[me]?.avatarUrl && <img src={seats[me].backUrl || seats[me].avatarUrl} alt="" className={sprites.pixelated ? "pixelated" : ""} draggable={false} />}
            <span className="trunc">{st.sides[me].name !== me ? st.sides[me].name : seats[me]?.name}</span>
          </div>

          <div className="b-cards foe">
            {slots.map((i) => <InfoCard key={i} mon={activeOf(foe, i)} side="foe" lang={lang} exact={exact} t={t} sprites={sprites} identity={`${foe}:${st.sides[foe].active[i]}`} epoch={player.abilityEpoch} time={player.portraitTime} reaction={anim?.key === `${foe}${i}` ? anim : null} outcome={st.ended && !st.tie ? (st.winner === st.sides[foe].name ? 'win' : 'lose') : ''} />)}
            <TeamDots side={st.sides[foe]} total={st.sides[foe].teamSize} />
            <SideConditions side={st.sides[foe]} lang={lang} />
          </div>
          <div className="b-cards me">
            {slots.map((i) => <InfoCard key={i} mon={activeOf(me, i)} side="me" lang={lang} exact={exact} t={t} sprites={sprites} identity={`${me}:${st.sides[me].active[i]}`} epoch={player.abilityEpoch} time={player.portraitTime} reaction={anim?.key === `${me}${i}` ? anim : null} outcome={st.ended && !st.tie ? (st.winner === st.sides[me].name ? 'win' : 'lose') : ''} />)}
            <TeamDots side={st.sides[me]} total={st.sides[me].teamSize} />
            <SideConditions side={st.sides[me]} lang={lang} />
          </div>

          <div className="b-mons foe">
            {slots.map((i) => (
              <div key={i} className={`b-slot s${i}`}>
                <Sprite mon={activeOf(foe, i)} back={false} sprites={sprites} anim={anim} slotKey={`${foe}${i}`} size={doubles ? 104 : 124} scale={(sprites.scale?.[1] || 1) * (doubles ? 0.86 : 1)} />
              </div>
            ))}
          </div>
          <div className="b-mons me">
            {slots.map((i) => (
              <div key={i} className={`b-slot s${i}`}>
                <Sprite mon={activeOf(me, i)} back sprites={sprites} anim={anim} slotKey={`${me}${i}`} size={doubles ? 128 : 156} scale={(sprites.scale?.[0] || 1) * (doubles ? 0.86 : 1)} />
              </div>
            ))}
          </div>

          {said && said.text && (
            <div key={said.id || said.text} className={`b-bubble ${said.side === me ? "me" : "foe"}`}>
              {bubbleMon && <Portrait sprites={sprites} species={bubbleMon.species} shiny={bubbleMon.shiny} emotion={MOOD[said.mood] || "Normal"} />}
              <span>{said.text}</span>
            </div>
          )}
          {pop && !ended && pop.epoch === player.abilityEpoch && st.sides[pop.side].active[pop.slot] === pop.teamIndex && activeOf(pop.side, pop.slot)?.species === pop.species && (
            <div key={pop.id} className={`b-pop-portrait ${pop.side === me ? "me" : "foe"}${pop.cut ? " is-cut" : ""}${pop.line ? " has-line" : ""}`} aria-hidden="true">
              <Portrait sprites={sprites} species={pop.species} shiny={pop.shiny} emotion={pop.emotion} />
              {pop.line && <span className="b-pop-line">{pop.line}</span>}
            </div>
          )}
          {ended && (
            <div className="b-result">
              <b>{st.tie ? t("tie") : t("winner", { name: st.winner })}</b>
              <span>{t("turns", { n: st.turn })}</span>
              {winnerSide && seats[winnerSide]?.avatarUrl && <img src={seats[winnerSide].winUrl || seats[winnerSide].avatarUrl} alt="" className={sprites.pixelated ? "pixelated" : ""} />}
              {winnerSide && (
                <div className="b-result-faces">
                  {leadOf(winnerSide) && <Portrait sprites={sprites} species={leadOf(winnerSide).species} shiny={leadOf(winnerSide).shiny} emotion={MOOD.win} />}
                  {leadOf(winnerSide === "p1" ? "p2" : "p1") && <Portrait sprites={sprites} species={leadOf(winnerSide === "p1" ? "p2" : "p1").species} shiny={leadOf(winnerSide === "p1" ? "p2" : "p1").shiny} emotion="Crying" className="is-loser" />}
                </div>
              )}
            </div>
          )}
          {!st.started && !st.preview && player.total === 0 && <div className="b-loading">{t("waiting_start")}</div>}
        </div>
        {toolbar}
        {children}
      </div>
      <LogPanel log={withCombinations(player.log, combinations, player.applied,
        (pair) => t("expert_pair", combinationValues(pair, {p1: seats.p1?.name, p2: seats.p2?.name}, (move) => nameOf("move", move, lang))))} lang={lang} />
    </div>
  );
}

export function TypeBadge({ type, lang }) {
  if (!type) return null;
  return <span className="b-type" style={{ background: TYPE_INK[type] || "#777" }}>{typeName(type, lang)}</span>;
}
