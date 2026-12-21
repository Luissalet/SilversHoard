// What Silver adds to the family's gestures (Space to look, Ctrl K to act on what is selected, the tray): its own actions and its
// search. The gestures themselves come from /api/family/gestures.js.
import { useEffect, useRef } from "react";
import { api } from "./api.js";
import { loc } from "./loc.js";

const only = (kind, n) => (things) => things.length > 0 && things.every((x) => x.app === "silver" && x.kind === kind) && (!n || things.length === n);
const PATHS = { trainer: "entrenador", battle: "combate", gym: "gimnasio", league: "liga", cup: "copa", arena: "arena", mass: "campal", character: "personaje", run: "reto", job: "trabajo", song: "musica" };
export const thing = (kind, id, title, type) => (id ? { "data-hoard-thing": `hoard://silver/${kind}/${encodeURIComponent(id)}`, "data-hoard-type": type, "data-hoard-title": title || undefined } : {});

export function useGestures({ pages, flipTheme, value }) {
  const ref = useRef(null);
  ref.current = { pages, flipTheme, ...value };
  useEffect(() => {
    const now = () => ref.current;
    const go = (path) => { window.location.hash = path; };
    const call = async (name, args, then) => {
      try { then?.(await api.call(name, args)); now().changed(); } catch (error) { now().toastError(error); }
    };
    const start = (p1, p2) => call("battle_start", { p1, p2 }, (b) => go(`#/combate/${b.id}`));
    const copy = async (name, id) => {
      try {
        const { markdown } = await api.call(name, { id, lang: now().lang });
        await navigator.clipboard.writeText(markdown);
        now().notify(now().t("told_copied"));
      } catch (error) { now().toastError(error); }
    };
    const actions = [
      { id: "fight", title: { es: "Combatir contra este entrenador", en: "Battle this trainer" }, icon: "play", keywords: "retar jugar fight", when: only("trainer", 1), run: ([x]) => { localStorage.setItem("silver-seat-2", JSON.stringify({ trainer_id: x.id, human: false })); go("#/combatir"); } },
      { id: "duel", title: { es: "Que se enfrenten", en: "Make them battle" }, icon: "play", keywords: "ia ver watch", when: only("trainer", 2), run: ([a, b]) => start({ trainer_id: a.id }, { trainer_id: b.id }) },
      { id: "cup", title: { es: "Empezar una copa con ellos", en: "Start a cup with them" }, icon: "game", keywords: "torneo tournament", when: (things) => things.length > 2 && only("trainer")(things),
        run: (things) => call("cup_start", { trainer_ids: things.map((x) => x.id) }, (c) => go(`#/copa/${c.id}`)) },
      { id: "copy", title: { es: "Duplicar", en: "Duplicate" }, icon: "copy", when: only("trainer", 1), run: ([x]) => call("trainer_duplicate", { id: x.id }, (t) => go(`#/entrenador/${t.id}`)) },
      { id: "tell", title: { es: "Copiar la crónica", en: "Copy the story" }, icon: "text", keywords: "narrar relato texto tell", when: only("battle", 1), run: ([x]) => copy("battle_tell", x.id) },
      { id: "tell-cup", title: { es: "Copiar la crónica", en: "Copy the story" }, icon: "text", keywords: "narrar relato texto tell", when: only("cup", 1), run: ([x]) => copy("cup_tell", x.id) },
      { id: "challenge", title: { es: "Retar al gimnasio", en: "Challenge the gym" }, icon: "play", when: only("gym", 1), run: ([x]) => go(`#/gimnasio/${x.id}?retar=1`) },
      { id: "random", title: { es: "Combate al azar entre dos entrenadores", en: "Random battle between two trainers" }, icon: "play", when: (things) => !things.length, run: async () => {
        try { const [a, b] = [await api.call("trainer_random", { ai_level: "hard" }), await api.call("trainer_random", { ai_level: "hard" })]; await start({ trainer_id: a.id }, { trainer_id: b.id }); } catch (error) { now().toastError(error); } } },
      { id: "new-trainer", title: { es: "Crear entrenador", en: "Create a trainer" }, icon: "plus", when: (things) => !things.length, run: () => go("#/entrenadores?nuevo=1") },
      { id: "new-gym", title: { es: "Crear gimnasio", en: "Create a gym" }, icon: "plus", when: (things) => !things.length, run: () => go("#/gimnasio/nuevo") },
      { id: "new-arena", title: { es: "Dibujar una arena", en: "Draw an arena" }, icon: "plus", when: (things) => !things.length, run: () => go("#/arena/nueva") },
      { id: "import", title: { es: "Importar lo que manda un amigo", en: "Import what a friend sent" }, icon: "open", when: (things) => !things.length, run: () => go("#/compartir") },
      { id: "theme", title: { es: "Cambiar entre claro y oscuro", en: "Switch between light and dark" }, icon: "moon", when: (things) => !things.length, run: () => now().flipTheme() },
      ...now().pages.map((p) => ({ id: `go-${p.path || "home"}`, title: { es: p.title[0], en: p.title[1] }, icon: "go", weight: -1, when: (things) => !things.length, run: () => go(`#/${p.path}`) })),
    ];
    const open = (x) => {
      if (x.app !== "silver" || !PATHS[x.kind]) return false;
      go(x.kind === "song" ? `#/musica?song=${encodeURIComponent(x.id)}` : `#/${PATHS[x.kind]}/${encodeURIComponent(x.id)}`);
      return true;
    };
    window.hoardGestures = Object.assign(window.hoardGestures || {}, { actions, open, ctrlK: true });
    const provide = () => window.hoardGestures?.provide?.("silver", async (text) => {
      if (text.trim().length < 2) return [];
      const { trainers } = await api.call("trainers_list", { query: text });
      return trainers.slice(0, 8).map((x) => ({ group: { es: "Entrenadores", en: "Trainers" }, title: loc(x, now().lang), detail: loc(x, now().lang, "title"), icon: "person", always: true, run: () => go(`#/entrenador/${x.id}`) }));
    });
    if (window.hoardGestures.provide) provide();
    else document.addEventListener("hoard-gestures", provide, { once: true });
    const converted = () => now().changed();
    document.addEventListener("hoard-converted", converted);
    document.addEventListener("hoard-proposal-applied", converted);
    return () => { document.removeEventListener("hoard-gestures", provide); document.removeEventListener("hoard-converted", converted); document.removeEventListener("hoard-proposal-applied", converted); };
  }, []);
}
