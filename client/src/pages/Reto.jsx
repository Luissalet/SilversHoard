import React from "react";
import { api } from "../api.js";
import { useApp } from "../context.js";
import { Spinner, useLoad } from "../components/ui.jsx";
import { FamilyLoadError } from "../components/family.jsx";
import Fabrica from "./Fabrica.jsx";
import Frontera from "./Frontera.jsx";
import Recorrido from "./Recorrido.jsx";

export default function Reto({ param }) {
  const { t } = useApp();
  const { data: run, error, reload } = useLoad(() => api.call("challenge_get", { id: param }), [param]);
  if (error) return <FamilyLoadError error={error} onRetry={reload} back="#/combatir" />;
  if (!run) return <Spinner />;
  if (run.map?.w) return <Recorrido param={param} />;
  if (run.frontier) return <Frontera param={param} />;
  if (run.factory && ["pick", "swap"].includes(run.factory.phase)) return <Fabrica param={param} />;
  return <div className="space-y-4">
    <div className="page-head"><h1>{run.target_name}</h1></div>
    <div className="panel divide-list p-0">
      {(run.stages || []).map((stage, index) => <div className="row-item flex-wrap" key={index}>
        <span className="min-w-0 flex-1">{stage.name || stage.trainer_name}</span>
        {stage.battle_id && <a className="btn btn-sm" href={"#/combate/" + encodeURIComponent(stage.battle_id)}>
          {t("nav_battle")}</a>}
      </div>)}
    </div>
  </div>;
}
