// The two corners of a battle: who stands on each side, before it starts. Pick, change or draw a trainer from here.
import React, { useState } from "react";
import { api } from "../api.js";
import { useApp } from "../context.js";
import { Busy, Modal, useBusy } from "./ui.jsx";
import { Avatar, TeamStrip, TrainerSelect, useTrainers } from "./silver.jsx";
import { thing } from "../gestures.js";
import { loc } from "../loc.js";

export function PickTrainer({ title, value, exclude, onPick, onClose }) {
  return (
    <Modal title={title} onClose={onClose} wide>
      <TrainerSelect value={value} exclude={exclude} open onChange={(id) => { onPick(id); onClose(); }} />
    </Modal>
  );
}

function Corner({ seat, onChange, label, species, other, children }) {
  const { t, lang, changed } = useApp();
  const list = useTrainers([seat.trainer_id]);
  const trainer = list.find((x) => x.id === seat.trainer_id);
  const [pick, setPick] = useState(false);
  const [busy, run] = useBusy();
  const set = (id) => onChange({ ...seat, trainer_id: id, ai_level: undefined, ai_style: undefined, team_indices: undefined });
  const random = () => run("rnd", async () => { const tr = await api.call("trainer_random", {}); changed(); set(tr.id); });
  return (
    <div className="silver-corner" data-look="content" {...(trainer ? thing("trainer", trainer.id, loc(trainer, lang), "character") : {})}>
      <Avatar url={trainer?.avatar_url} name={trainer ? loc(trainer, lang) : "?"} size={168} />
      <div className="silver-corner-text">
        <span className="help">{label}</span>
        <b className="silver-corner-name">{trainer ? loc(trainer, lang) : t("ring_pick")}</b>
        {trainer && <TeamStrip species={species || trainer.species} size={34} />}
        <div className="silver-corner-acts">
          <button type="button" className="btn btn-sm" onClick={() => setPick(true)}>{t(trainer ? "ring_change" : "choose_trainer")}</button>
          <Busy busy={busy.rnd} className="btn btn-sm" onClick={random}>{t("ring_random")}</Busy>
          {trainer && <a className="btn btn-sm btn-ghost" href={`#/entrenador/${trainer.id}`}>{t("open")}</a>}
          {children}
        </div>
      </div>
      {pick && <PickTrainer title={label} value={seat.trainer_id} exclude={other ? [other] : []} onPick={set} onClose={() => setPick(false)} />}
    </div>
  );
}

export default function Ring({ p1, p2, onP1, onP2, labels, species = [], children = [] }) {
  return (
    <div className="silver-ring" data-look="content">
      <Corner seat={p1} onChange={onP1} label={labels[0]} species={species[0]} other={p2.trainer_id}>{children[0]}</Corner>
      <Corner seat={p2} onChange={onP2} label={labels[1]} species={species[1]} other={p1.trainer_id}>{children[1]}</Corner>
      <span className="silver-vs" aria-hidden="true">VS</span>
    </div>
  );
}
