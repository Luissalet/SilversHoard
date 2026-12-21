// Gyms: a leader (and gym trainers before), a type, a badge and rules. Challenge them, or send them to friends.
import React from "react";
import PlaceFilters, { matchesPlace } from "../components/PlaceFilters.jsx";
import { api } from "../api.js";
import { useApp } from "../context.js";
import { Empty, ErrorBox, Icon, ICONS, Spinner, useLoad, useStored } from "../components/ui.jsx";
import { useCopilotRefresh } from "../components/hooks.js";
import { Avatar, GymBadge, TeamStrip, TypeChip, originLabel } from "../components/silver.jsx";
import { loc } from "../loc.js";
import { thing } from "../gestures.js";
import { rowProps } from "../components/table.js";

/** Gyms as a list: the badge, the place, who leads it and with which team. */
export function GymTable({ gyms }) {
  const { t, lang, go } = useApp();
  const open = (id) => go(`#/gimnasio/${id}`);
  return (
    <table className="h-tabla gt">
      <thead><tr><th>{t("name")}</th><th className="hide-sm">{t("col_city")}</th><th className="hide-sm">{t("col_badge")}</th><th className="hide-sm">{t("gym_type")}</th><th>{t("col_leader")}</th><th className="hide-sm">{t("col_team")}</th><th className="hide-sm h-num">{t("nav_trainers")}</th></tr></thead>
      <tbody>{gyms.map((g) => (
        <tr key={g.id} {...thing("gym", g.id, loc(g, lang), "game")} data-proposal-path={`gyms/${g.id}`} {...rowProps(g.id, { selected: "", onSelect: open, onOpen: open, narrow: true })}>
          <td><span className="bt-side"><GymBadge image={g.badge_image} color={g.badge_color || "#c0c0c0"} size={26} label={loc(g, lang, "badge")} /><b className="trunc">{loc(g, lang)}</b></span></td>
          <td className="hide-sm">{loc(g, lang, "city")}</td><td className="hide-sm">{loc(g, lang, "badge")}</td><td className="hide-sm">{g.type && <TypeChip type={g.type} />}</td>
          <td>{g.leader && <span className="bt-side"><Avatar url={g.leader.avatar_url} name={loc(g.leader, lang)} size={30} /><span className="trunc">{loc(g.leader, lang)}</span></span>}</td>
          <td className="hide-sm">{g.leader && <TeamStrip species={g.leader.species} size={26} />}</td><td className="hide-sm h-num">{(g.trainers || []).length + (g.leader ? 1 : 0)}</td>
        </tr>
      ))}</tbody>
    </table>
  );
}

export default function Gimnasios() {
  const { t } = useApp();
  const { data, error, loading, reload } = useLoad(() => api.call("gyms_list", {}), []);
  useCopilotRefresh(reload);
  const [origin, setOrigin] = useStored("silver-gym-origin", "");
  const [region, setRegion] = useStored("silver-gym-region", "");
  const [game, setGame] = useStored("silver-gym-game", "");
  const all = data?.gyms || [];
  const list = all.filter((g) => (!origin || (g.origin || "own") === origin) && matchesPlace(g, region, game));
  return (
    <div className="space-y-4">
      <div className="page-head">
        <div className="min-w-0"><h1>{t("nav_gyms")}</h1></div>
        <div className="flex flex-wrap gap-2">
          <a className="btn btn-primary" href="#/gimnasio/nuevo"><Icon d={ICONS.plus} size={14} /> {t("new_gym")}</a>
          <a className="btn" href="#/ligas">{t("install_canon_league")}</a>
        </div>
      </div>
      {all.length > 0 && <PlaceFilters list={all} {...{ region, setRegion, game, setGame, origin, setOrigin }}
        origins={["own", "friend", "canon"].map((o) => [o, originLabel(t, o)])} />}
      {error && <ErrorBox error={error} onRetry={reload} />}
      {loading && !data ? <Spinner /> : all.length > 0 && list.length === 0 ? <p className="help">{t("no_matches")}</p> : list.length === 0 ? <Empty icon={ICONS.plus} title={t("no_gyms")} action={<a className="btn btn-primary" href="#/gimnasio/nuevo">{t("new_gym")}</a>}>{t("no_gyms_help")}</Empty> : (
        <GymTable gyms={list} />
      )}
    </div>
  );
}
