import React, { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { api } from "./api.js";
import { initialLang, makeT, saveLang } from "./i18n.js";
import { AppContext } from "./context.js";
import { createSerialPoll } from "./polling.js";
import { ConfirmDialog, Icon, ICONS, Spinner } from "./components/ui.jsx";
import { FamilyPage } from "./components/family.jsx";
import { useCopilotRefresh } from "./components/hooks.js";
import { makeSprites } from "./battle/dex.js";
import { lazyChunk } from "./lazy.js";
import Inicio from "./pages/Inicio.jsx";
import MusicPlayer from "./music/MusicPlayer.jsx";
import { useGestures } from "./gestures.js";
import { currentTheme, setTheme } from "./theme.js";

export { useApp } from "./context.js";

// Each page comes when it is opened: the first load carries the shell and the home page only.
const Combatir = lazyChunk(() => import("./pages/Combatir.jsx"));
const Combate = lazyChunk(() => import("./pages/Combate.jsx"));
const Entrenadores = lazyChunk(() => import("./pages/Entrenadores.jsx"));
const Entrenador = lazyChunk(() => import("./pages/Entrenador.jsx"));
const Gimnasios = lazyChunk(() => import("./pages/Gimnasios.jsx"));
const Gimnasio = lazyChunk(() => import("./pages/Gimnasio.jsx"));
const Ligas = lazyChunk(() => import("./pages/Ligas.jsx"));
const Liga = lazyChunk(() => import("./pages/Liga.jsx"));
const Instalaciones = lazyChunk(() => import("./pages/Instalaciones.jsx"));
const Fabrica = lazyChunk(() => import("./pages/Fabrica.jsx"));
const Frontera = lazyChunk(() => import("./pages/Frontera.jsx"));
const Personajes = lazyChunk(() => import("./pages/Personajes.jsx"));
const Personaje = lazyChunk(() => import("./pages/Personaje.jsx"));
const Historial = lazyChunk(() => import("./pages/Historial.jsx"));
const Trabajo = lazyChunk(() => import("./pages/Trabajo.jsx"));
const Copa = lazyChunk(() => import("./pages/Copa.jsx"));
const Recorrido = lazyChunk(() => import("./pages/Recorrido.jsx"));
const Reto = lazyChunk(() => import("./pages/Reto.jsx"));
const Medallas = lazyChunk(() => import("./pages/Medallas.jsx"));
const Progreso = lazyChunk(() => import("./pages/Progreso.jsx"));
const Creditos = lazyChunk(() => import("./pages/Creditos.jsx"));
const Retratos = lazyChunk(() => import("./pages/Retratos.jsx"));
const Amigos = lazyChunk(() => import("./pages/Amigos.jsx"));
const Campal = lazyChunk(() => import("./pages/Campal.jsx"));
const Video = lazyChunk(() => import("./pages/Video.jsx"));
const Compartir = lazyChunk(() => import("./pages/Compartir.jsx"));
const Ajustes = lazyChunk(() => import("./pages/Ajustes.jsx"));
const EfectosPixel = lazyChunk(() => import("./pages/EfectosPixel.jsx"));
const Pokeathlon = lazyChunk(() => import("./pages/Pokeathlon.jsx"));
const Concursos = lazyChunk(() => import("./pages/Concursos.jsx"));
const Bases = lazyChunk(() => import("./pages/Bases.jsx"));
const Musica = lazyChunk(() => import("./pages/Musica.jsx"));
const Reparto = lazyChunk(() => import("./pages/Reparto.jsx"));
const Momento = lazyChunk(() => import("./pages/Momento.jsx"));
const Arenas = lazyChunk(() => import("./pages/Arenas.jsx"));
const ArenaEditor = lazyChunk(() => import("./pages/Arenas.jsx").then((m) => ({ default: m.ArenaEditor })));

const I = {
  home: ICONS.home,
  swords: "M14.5 17.5L3 6V3h3l11.5 11.5M13 19l6-6M16 16l4 4M19 21l2-2M9.5 6.5L13 3h3v3l-3.5 3.5M5 14l-2 2 4 4 2-2",
  people: "M9 11a4 4 0 100-8 4 4 0 000 8zM2 21v-1a7 7 0 0114 0v1M17 11a3 3 0 100-6M22 21v-1a5 5 0 00-4-4.9",
  gym: "M3 21h18M5 21V10l7-5 7 5v11M9 21v-6h6v6M12 9.5h.01",
  trophy: "M8 21h8M12 17v4M7 4h10v5a5 5 0 01-10 0zM7 6H4a3 3 0 003 4M17 6h3a3 3 0 01-3 4",
  tower: "M7 21V9l5-6 5 6v12M5 21h14M10 21v-4h4v4M10 11h4M10 14h4",
  arena: "M3 5h18v14H3zM12 5v14M12 9.5a2.5 2.5 0 100 5 2.5 2.5 0 000-5M6.5 9a1.5 1.5 0 100 3 1.5 1.5 0 000-3",
  mass: "M5 8a2 2 0 100-4 2 2 0 000 4zM12 7a2 2 0 100-4 2 2 0 000 4zM19 8a2 2 0 100-4 2 2 0 000 4zM8 15a2 2 0 100-4 2 2 0 000 4zM16 15a2 2 0 100-4 2 2 0 000 4zM12 21a2 2 0 100-4 2 2 0 000 4z",
  chart: "M4 20V10M10 20V4M16 20v-7M22 20H2",
  book: "M4 4h6a2 2 0 012 2v14a2 2 0 00-2-2H4zM20 4h-6a2 2 0 00-2 2v14a2 2 0 012-2h6z",
  history: "M3 12a9 9 0 109-9 9 9 0 00-7 3.4M3 4v4h4M12 7v5l3 3",
  badge: "M12 2l3 6 6 .8-4.5 4.2 1.2 6.5L12 16.4 6.3 19.5l1.2-6.5L3 8.8 9 8z",
  podium: "M3 21h18M4 21v-6h5v6M9.5 21V10h5v11M15 21v-8h5v8M12 3l1 2.1 2.3.3-1.7 1.6.4 2.3-2-1.1-2 1.1.4-2.3-1.7-1.6 2.3-.3z",
  share: "M18 8a3 3 0 100-6 3 3 0 000 6zM6 15a3 3 0 100-6 3 3 0 000 6zM18 22a3 3 0 100-6 3 3 0 000 6zM8.6 13.5l6.8 4M15.4 6.5l-6.8 4",
  settings: ICONS.settings,
  stopwatch: "M12 21a8 8 0 100-16 8 8 0 000 16zM12 9v4l2.5 2M9.5 2h5M12 2v3M18.5 6.5l1.2-1.2",
  ribbon: "M12 14a6 6 0 100-12 6 6 0 000 12zM8.5 13L7 22l5-3 5 3-1.5-9",
  tent: "M3 20L12 4l9 16zM12 4v16M9 20l3-6 3 6",
  cast: "M4 4h9v7a4.5 4.5 0 01-9 0zM11 13.5a4.5 4.5 0 009-2.5V7h-4M7 7.5h.01M10 7.5h.01M7 10.5c1 .8 2 .8 3 0",
  music: "M9 18V5l12-2v13M9 18a3 3 0 11-3-3c1.7 0 3 1.3 3 3zM21 16a3 3 0 11-3-3c1.7 0 3 1.3 3 3z",
  menu: "M4 6h16M4 12h16M4 18h16",
};

const PAGES = [
  { path: "", key: "nav_home", icon: I.home, component: Inicio },
  { path: "combatir", key: "nav_battle", icon: I.swords, component: Combatir, badge: "live" },
  { path: "combate", key: "nav_battle", component: Combate, hidden: true, parent: "combatir" },
  { path: "trabajo", key: "nav_battle", component: Trabajo, hidden: true, parent: "combatir" },
  { path: "copa", key: "nav_battle", component: Copa, hidden: true, parent: "combatir" },
  { path: "campal", key: "nav_mass", icon: I.mass, component: Campal },
  { path: "entrenadores", key: "nav_trainers", icon: I.people, component: Entrenadores },
  { path: "entrenador", key: "nav_trainers", component: Entrenador, hidden: true, parent: "entrenadores" },
  { path: "gimnasios", key: "nav_gyms", icon: I.gym, component: Gimnasios },
  { path: "gimnasio", key: "nav_gyms", component: Gimnasio, hidden: true, parent: "gimnasios" },
  { path: "arenas", key: "nav_arenas", icon: I.arena, component: Arenas },
  { path: "arena", key: "nav_arenas", component: ArenaEditor, hidden: true, parent: "arenas" },
  { path: "reto", key: "nav_battle", component: Reto, hidden: true, parent: "combatir" },
  { path: "recorrido", key: "nav_gyms", component: Recorrido, hidden: true, parent: "gimnasios" },
  { path: "ligas", key: "nav_leagues", icon: I.trophy, component: Ligas },
  { path: "liga", key: "nav_leagues", component: Liga, hidden: true, parent: "ligas" },
  { path: "instalaciones", key: "nav_facilities", icon: I.tower, component: Instalaciones },
  { path: "fabrica", key: "nav_facilities", component: Fabrica, hidden: true, parent: "instalaciones" },
  { path: "frontera", key: "nav_facilities", component: Frontera, hidden: true, parent: "instalaciones" },
  { path: "pokeathlon", key: "nav_facilities", label: ["Pokéathlon", "Pokéathlon"], icon: I.stopwatch, component: Pokeathlon },
  { path: "concursos", key: "nav_contests", icon: I.ribbon, component: Concursos },
  { path: "bases", key: "nav_bases", icon: I.tent, component: Bases },
  { path: "reparto", key: "nav_cast", icon: I.cast, component: Reparto },
  { path: "personajes", key: "nav_canon", icon: I.book, component: Personajes },
  { path: "personaje", key: "nav_canon", component: Personaje, hidden: true, parent: "personajes" },
  { path: "historial", key: "nav_history", icon: I.history, component: Historial },
  { path: "momento", key: "nav_history", component: Momento, hidden: true, parent: "historial" },
  { path: "musica", label: ["Música", "Music"], icon: I.music, component: Musica },
  { path: "medallas", key: "nav_badges", icon: I.badge, component: Medallas },
  { path: "amigos", key: "nav_friends", icon: I.podium, component: Amigos },
  { path: "progreso", key: "nav_progress", icon: I.chart, component: Progreso },
  { path: "creditos", key: "nav_settings", component: Creditos, hidden: true, parent: "ajustes" },
  { path: "retratos", key: "nav_settings", label: ["Retratos", "Portraits"], component: Retratos, hidden: true, parent: "ajustes" },
  { path: "efectos", key: "nav_settings", component: EfectosPixel, hidden: true, parent: "ajustes" },
  { path: "compartir", key: "nav_share", icon: I.share, component: Compartir },
  { path: "ajustes", key: "nav_settings", icon: I.settings, component: Ajustes },
  // a battle's replay alone on a 16:9 stage, recorded as a clip by battle_video: no sidebar, no page chrome
  { path: "video", key: "nav_battle", component: Video, hidden: true, parent: "combatir", bare: true },
];

const NAV = [
  ["", ["", "historial"]],
  ["nav_g_play", ["combatir", "campal", "instalaciones", "pokeathlon", "concursos"]],
  ["nav_g_people", ["entrenadores", "personajes", "reparto"]],
  ["nav_g_places", ["gimnasios", "ligas", "arenas", "bases"]],
  ["nav_g_marks", ["medallas", "progreso", "amigos"]],
  ["nav_g_app", ["musica", "compartir", "ajustes"]],
];
const pageLabel = (p, t, lang) => (p.label ? p.label[lang === "en" ? 1 : 0] : t(p.key));

const NAV_COUNT = { entrenadores: "trainers", gimnasios: "gyms", ligas: "leagues", historial: "battles", medallas: "badges" };

function readHash() {
  const raw = window.location.hash.replace(/^#\/?/, "");
  const q = raw.indexOf("?");
  const path = q >= 0 ? raw.slice(0, q) : raw;
  const query = q >= 0 ? raw.slice(q + 1) : "";
  const parts = path.split("/").filter(Boolean).map((p) => { try { return decodeURIComponent(p); } catch { return p; } });
  return { page: parts[0] || "", param: parts[1] || null, query: new URLSearchParams(query), hash: window.location.hash };
}

function useHashRoute() {
  const [route, setRoute] = useState(readHash);
  useEffect(() => {
    const onChange = () => {
      const next = readHash();
      setRoute((cur) => {
        if (cur.page !== next.page || cur.param !== next.param) document.querySelector(".silver-roll")?.scrollTo(0, 0);
        return next;
      });
    };
    window.addEventListener("hashchange", onChange);
    return () => window.removeEventListener("hashchange", onChange);
  }, []);
  return route;
}

function Toasts({ toasts, onClose }) {
  return (
    <div className="toasts" aria-live="polite">
      {toasts.map((toast) => <ToastItem key={toast.id} toast={toast} onClose={onClose} />)}
    </div>
  );
}

function ToastItem({ toast, onClose }) {
  useEffect(() => {
    const timer = setTimeout(() => onClose(toast.id), toast.kind === "error" ? 10000 : 4500);
    return () => clearTimeout(timer);
  }, [toast, onClose]);
  return (
    <div className={`toast ${toast.kind === "error" ? "toast-error" : "toast-ok"}`} role={toast.kind === "error" ? "alert" : "status"}>
      <Icon d={toast.kind === "error" ? ICONS.warn : ICONS.check} size={15} />
      <div className="min-w-0 flex-1">
        <div>{toast.message}</div>
        {toast.hint && <div className="help">{toast.hint}</div>}
        {toast.action && <a className="btn-link" href={toast.action.href} onClick={() => onClose(toast.id)}>{toast.action.label}</a>}
      </div>
      <button type="button" className="btn-icon btn-ghost toast-x" onClick={() => onClose(toast.id)} aria-label="×"><Icon d={ICONS.close} size={13} /></button>
    </div>
  );
}

export default function App() {
  const route = useHashRoute();
  const [lang, setLang] = useState(initialLang);
  const t = useMemo(() => makeT(lang), [lang]);
  const [ov, setOv] = useState(null);
  const [ovError, setOvError] = useState(null);
  const [toasts, setToasts] = useState([]);
  const [confirmReq, setConfirmReq] = useState(null);
  const [version, setVersion] = useState(0);
  const confirmResolve = useRef(null);

  useEffect(() => { document.documentElement.lang = lang; }, [lang]);

  const refreshOv = useCallback(async () => {
    try {
      setOv(await api.overview());
      setOvError(null);
    } catch (e) {
      setOvError(e);
    }
  }, []);
  const changed = useCallback(() => { setVersion((v) => v + 1); refreshOv(); }, [refreshOv]);
  useCopilotRefresh(changed);

  const busy = !!(ov && ((ov.jobs || []).length || (ov.live_battles || []).some((b) => b.status === "running")));
  useEffect(() => {
    const poll = createSerialPoll(refreshOv, { intervalMs: busy ? 3000 : 8000, isHidden: () => document.hidden });
    const onVisible = () => poll.wake();
    document.addEventListener("visibilitychange", onVisible);
    return () => { poll.stop(); document.removeEventListener("visibilitychange", onVisible); };
  }, [refreshOv, busy]);

  const closeToast = useCallback((id) => setToasts((list) => list.filter((x) => x.id !== id)), []);
  const pushToast = useCallback((toast) => setToasts((list) => [...list.slice(-2), { ...toast, id: Math.random().toString(36).slice(2) }]), []);
  const notify = useCallback((message, kind = "ok", action) => pushToast({ message, kind, action }), [pushToast]);
  const errorText = useCallback((error) => {
    if (!error) return "";
    const label = error.code && t.has(`err_${error.code}`) ? t(`err_${error.code}`) : "";
    const base = error.message || String(error);
    return label && label !== base ? `${label}: ${base}` : base;
  }, [t]);
  const toastError = useCallback((error) => pushToast({ message: errorText(error), hint: error?.hint || "", kind: "error" }), [pushToast, errorText]);
  const confirm = useCallback((request) => new Promise((resolve) => {
    confirmResolve.current = resolve;
    setConfirmReq(request);
  }), []);
  const closeConfirm = useCallback((answer) => {
    setConfirmReq(null);
    if (confirmResolve.current) confirmResolve.current(answer);
    confirmResolve.current = null;
  }, []);
  const changeLang = useCallback((next) => { api.setLanguage(next); saveLang(next); setLang(next); }, []);
  const settings = ov?.settings || {};
  const sprites = useMemo(() => makeSprites({ set: settings.sprite_set || "gen5ani" }), [settings.sprite_set]);
  const go = useCallback((hash) => { window.location.hash = hash; }, []);

  const value = useMemo(() => ({
    t, lang, setLang: changeLang, ov, ovError, refreshOv, changed, version, notify, toastError, errorText, confirm, route, sprites, settings, go,
  }), [t, lang, changeLang, ov, ovError, refreshOv, changed, version, notify, toastError, errorText, confirm, route, sprites, settings, go]);

  const page = PAGES.find((p) => p.path === route.page) || PAGES[0];
  const Component = page.component;
  const current = page.hidden ? page.parent : page.path;
  const badges = { live: (ov?.live_battles || []).length + (ov?.jobs || []).length };
  const [menu, setMenu] = useState(false);
  const [theme, setThemeState] = useState(currentTheme);
  const flipTheme = useCallback(() => { const next = currentTheme() === "light" ? "dark" : "light"; setTheme(next); setThemeState(next); }, []);
  useEffect(() => setMenu(false), [route]);
  const pages = useMemo(() => PAGES.filter((p) => !p.hidden).map((p) => ({ path: p.path, icon: p.icon, title: p.label || [makeT("es")(p.key), makeT("en")(p.key)] })), []);
  useGestures({ pages, flipTheme, value });

  if (page.bare) {
    return (
      <AppContext.Provider value={value}>
        <React.Suspense fallback={null}><Component key={`${page.path}/${route.param || ""}`} param={route.param} query={route.query} /></React.Suspense>
      </AppContext.Provider>
    );
  }

  return (
    <AppContext.Provider value={value}>
      <a href="#main" className="sr-only focus:not-sr-only focus:absolute focus:z-50 skip-link focus:p-2"
        onClick={(event) => {
          event.preventDefault();
          document.getElementById("main").focus();
        }}>{t("skip")}</a>
      <div className="h-app silver-shell" data-sin="inspector" data-ve={menu ? "lateral" : undefined}>
        <header className="h-barra h-arriba">
          <button type="button" className="h-btn h-btn-0 h-btn-i silver-menu" aria-expanded={menu} aria-label={t("sections")} onClick={() => setMenu((m) => !m)}><Icon d={menu ? ICONS.close : I.menu} size={16} /></button>
          <a className="silver-brand" href="#/"><i className="h-canal" /><b>Silver</b></a>
          <span className="silver-where trunc">{pageLabel(PAGES.find((p) => p.path === current) || PAGES[0], t, lang)}</span>
          <span className="h-crece" />
          <button type="button" className="silver-find" aria-label={t("find_or_do")} onClick={() => window.hoardGestures?.palette?.({})}><Icon d={ICONS.search} size={14} /><span className="h-crece">{t("find_or_do")}</span><kbd className="h-tecl">Ctrl K</kbd></button>
          <span className="h-crece" />
          {badges.live > 0 && <a className="h-btn h-btn-0 h-btn-s" href="#/combatir">{t("running_n", { n: badges.live })}</a>}
          <a className="h-btn h-btn-s" href="#/combatir"><Icon d={I.swords} size={13} /> {t("nav_battle")}</a>
        </header>
        <aside className="h-lateral h-panel">
          <nav aria-label={t("sections")} className="silver-nav">
            {NAV.map(([group, paths]) => (
              <div key={group} role="group" aria-label={group ? t(group) : undefined}>
                {group && <span className="silver-nav-group">{t(group)}</span>}
                {paths.map((path) => {
                  const p = PAGES.find((x) => x.path === path);
                  const n = p.badge ? badges[p.badge] : 0;
                  return (
                    <a key={p.path} href={`#/${p.path}`} className="h-fila" aria-current={p.path === current ? "page" : undefined}>
                      <Icon d={p.icon} size={15} strokeWidth={1.6} />
                      <span className="h-crece">{pageLabel(p, t, lang)}</span>
                      {n > 0 ? <span className="h-ins h-ins-on" aria-label={t("badge_n", { n })}>{n > 99 ? "99+" : n}</span>
                        : NAV_COUNT[p.path] && ov?.counts?.[NAV_COUNT[p.path]] > 0 && <small>{ov.counts[NAV_COUNT[p.path]]}</small>}
                    </a>
                  );
                })}
              </div>
            ))}
          </nav>
          <div className="silver-nav-foot">
            <button type="button" className="h-btn h-btn-s" onClick={() => changeLang(lang === "es" ? "en" : "es")}>{t("language")}</button>
            <button type="button" className="h-btn h-btn-s" onClick={flipTheme}>{t(theme === "light" ? "theme_dark" : "theme_light")}</button>
          </div>
        </aside>
        <main id="main" tabIndex={-1} className="h-centro">
          <div className="silver-roll h-rueda">
          {ovError && !ov && (
            <div className="banner banner-danger mb-4" role="alert">
              {t("unreachable")}: {ovError.message}. <button type="button" className="btn-link" onClick={refreshOv}>{t("retry")}</button>
            </div>
          )}
          <FamilyPage key={page.path + "/" + (route.param || "")}
            arrival={Boolean(route.param && route.query.get("from") === "family")}>
            <React.Suspense fallback={<div className="flex items-center gap-2" role="status"><Spinner /> {t("loading")}</div>}>
              <Component param={route.param} query={route.query} />
            </React.Suspense>
          </FamilyPage>
          </div>
        </main>
        <footer className="h-estado h-barra h-abajo">
          <span>{ov?.engine?.running ? t("engine_on", { v: ov.engine.node || "" }) : t("engine_idle")}</span>
          {ov && <span>{t("status_counts", { t: ov.counts?.trainers ?? 0, b: ov.counts?.battles ?? 0 })}</span>}
          <span className="h-crece" />
          <a href="#/creditos">{t("credits")}</a>
          <button type="button" onClick={() => changeLang(lang === "es" ? "en" : "es")} aria-label={t("language_label")}>{t("language")}</button>
          <button type="button" onClick={flipTheme}>{t(theme === "light" ? "theme_dark" : "theme_light")}</button>
          {ov?.version && <span>{ov.version}</span>}
        </footer>
      </div>
      <Toasts toasts={toasts} onClose={closeToast} />
      <MusicPlayer lang={lang} version={version} />
      <ConfirmDialog request={confirmReq} onClose={closeConfirm} />
    </AppContext.Provider>
  );
}
