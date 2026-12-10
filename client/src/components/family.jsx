import React, { useEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { useApp } from "../context.js";
import { ErrorBox } from "./ui.jsx";

export function FamilyPage({ arrival, children }) {
  const { t } = useApp();
  const page = useRef(null);
  const [title, setTitle] = useState("");
  useEffect(() => {
    setTitle("");
    if (!arrival) return undefined;
    const node = page.current;
    let heading;
    let timer;
    function arrive() {
      heading = node.querySelector("h1");
      if (!heading) return;
      observer.disconnect();
      heading.setAttribute("tabindex", "-1");
      heading.setAttribute("data-hoard-arrived", "");
      heading.focus({ preventScroll: true });
      const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
      heading.scrollIntoView({ block: "center", behavior: reduced ? "instant" : "smooth" });
      if (!heading.matches("[data-family-missing]")) setTitle(heading.textContent.trim());
      timer = setTimeout(() => heading.removeAttribute("data-hoard-arrived"), 4000);
    }
    const observer = new MutationObserver(arrive);
    observer.observe(node, { childList: true, subtree: true });
    arrive();
    return () => {
      observer.disconnect();
      clearTimeout(timer);
      heading?.removeAttribute("data-hoard-arrived");
    };
  }, [arrival]);
  return <div ref={page} className="silver-page">
    <span className="sr-only" role="status">{title ? t("family_arrived", { title }) : ""}</span>
    {children}
  </div>;
}

export function FamilyLoadError({ error, onRetry, back }) {
  const { t, route } = useApp();
  if (route.query.get("from") !== "family" || (error && error.status !== 404 && error.code !== "not_found")) {
    return <ErrorBox error={error || { message: t("family_missing") }} onRetry={onRetry} />;
  }
  return <div className="space-y-4">
    <h1 data-family-missing>{t("family_missing")}</h1>
    <a className="btn" href={back}>{t("family_back")}</a>
  </div>;
}

export function FamilyText({ children }) {
  const { lang } = useApp();
  return <hoard-links lang={lang} fallback="tab"><span key={children}>{children}</span></hoard-links>;
}

export function FamilyRelated({ kind, id, editing }) {
  const { lang, t } = useApp();
  const panel = useRef(null);
  const [heading, setHeading] = useState(null);
  const [state, setState] = useState({ name: "idle", count: 0 });
  const [slow, setSlow] = useState(false);
  useEffect(() => {
    const node = panel.current;
    setHeading(node.closest(".silver-page")?.querySelector("h1")?.parentElement || null);
    function status(event) {
      const name = event.detail.state;
      const count = node.shadowRoot?.querySelectorAll("a[data-uri]").length || 0;
      setState({ name, count });
      if (name === "unavailable") {
        const note = node.shadowRoot?.querySelector(".note");
        if (note) note.textContent = t(node._data?.reason === "memory_unavailable" ? "family_stopped" : "family_error");
      }
    }
    function open(event) {
      const link = event.composedPath().find((element) => element.dataset?.uri);
      if (!link || (event.button !== 0 && event.button !== 1)) return;
      const links = window.hoardLinks;
      if (!links) return;
      event.preventDefault();
      event.stopImmediatePropagation();
      link.setAttribute("data-hoard-uri", link.dataset.uri);
      const handle = links.enhance(node.shadowRoot, { lang, observe: false, describe: false, fallback: "tab" });
      void handle.open(link, { tab: event.button === 1 || event.ctrlKey || event.metaKey });
    }
    node.addEventListener("hoard-related-state", status);
    node.addEventListener("click", open, true);
    node.addEventListener("auxclick", open, true);
    return () => {
      node.removeEventListener("hoard-related-state", status);
      node.removeEventListener("click", open, true);
      node.removeEventListener("auxclick", open, true);
    };
  }, [lang, t]);
  useEffect(() => {
    setSlow(false);
    if (state.name !== "loading") return undefined;
    const timer = setTimeout(() => setSlow(true), 1200);
    return () => clearTimeout(timer);
  }, [state.name]);

  return <>
    {heading && !editing && state.count > 0 && createPortal(
      <button type="button" className="btn-link help" onClick={() => {
        panel.current.shadowRoot?.querySelector("button")?.focus({ preventScroll: true });
        panel.current.scrollIntoView({ block: "center" });
      }}>{t("family_related_count", { count: state.count })}</button>, heading)}
    <div className="family-related" hidden={editing}>
      <hoard-related ref={panel} uri={id ? "hoard://silver/" + kind + "/" + encodeURIComponent(id) : undefined}
        lang={lang} limit="6" data-private={editing ? "" : undefined} private-label={t("family_private")} />
      {slow && <p className="help" role="status">{t("family_slow")}</p>}
    </div>
  </>;
}
