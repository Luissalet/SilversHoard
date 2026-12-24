// Expression portraits: the 16 faces of every form, normal or shiny, the ones that are missing and the ones that look too alike
// (portrait_coverage). One colour at a time, so a page asks for a couple of hundred small pictures and not for twice as many.
import React, { useEffect, useState } from "react";
import { api } from "../api.js";
import { useApp } from "../context.js";
import { Empty, ErrorBox, Section, Spinner, Switch, Tabs, useLoad, useStored } from "../components/ui.jsx";
import { L, makeSprites } from "../battle/dex.js";

const S = {
  title: ["Retratos", "Portraits"],
  intro: ["Las 16 expresiones de cada Pokémon y forma, las que faltan y las que cuesta distinguir a tamaño real.",
    "The 16 expressions of every Pokémon and form, the missing ones and the ones that are hard to tell apart at real size."],
  search: ["Pokémon o forma (p. ej. Mega Delphox)", "Pokémon or form (e.g. Mega Delphox)"],
  all: ["Todos", "All"], missing: ["Faltan", "Missing"], alike: ["Parecidos", "Look alike"],
  shiny: ["Variocolor", "Shiny"],
  sum: ["{complete} de {forms} formas completas. Faltan {missing} retratos.", "{complete} of {forms} forms complete. {missing} portraits missing."],
  sum_alike: ["{n} formas tienen expresiones muy parecidas.", "{n} forms have expressions that look much alike."],
  no_review: ["La comparación de expresiones no está hecha para esta biblioteca.", "The expressions of this library have not been compared."],
  have: ["{n} de 16", "{n} of 16"],
  pair: ["{a} y {b}", "{a} and {b}"],
  no_library: ["La biblioteca de retratos no está instalada.", "The portrait library is not installed."],
  none: ["Ninguna forma coincide.", "No form matches."],
  none_missing: ["No falta ningún retrato.", "No portrait is missing."],
  more: ["Ver más ({n})", "Show more ({n})"],
};
const E = {
  Normal: "Normal", Happy: "Contento", Pain: "Dolor", Angry: "Enfado", Worried: "Preocupado", Sad: "Triste", Crying: "Llanto", Shouting: "Grito",
  "Teary-Eyed": "Lloroso", Determined: "Decidido", Joyous: "Alegre", Inspired: "Ilusión", Surprised: "Sorpresa", Dizzy: "Mareo", Sigh: "Suspiro", Stunned: "Aturdido",
};
const PAGE = 12;
const sprites = makeSprites();

function Form({ form, emotions, shiny, lang, s }) {
  const side = form[shiny ? "shiny" : "normal"];
  const label = (e) => (lang === "en" ? e : E[e] || e);
  const alike = new Set(side.alike.flatMap((p) => [p.a, p.b]));
  return (
    <article className="panel space-y-2" data-form={form.id}>
      <div className="flex flex-wrap items-baseline gap-2">
        <b>{form.name}</b>{form.num > 0 && <span className="help num">#{form.num}</span>}
        <span className={side.missing.length ? "chip" : "help"}>{s("have", { n: side.have })}</span>
      </div>
      <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(64px, 1fr))", gap: 6 }}>
        {emotions.map((e) => {
          const lacks = side.missing.includes(e);
          return (
            <figure key={e} style={{ margin: 0, textAlign: "center", minWidth: 0 }}>
              {lacks
                ? <div aria-hidden="true" style={{ width: 60, height: 60, margin: "0 auto", border: "1px dashed currentColor", opacity: 0.45 }} />
                : <img src={sprites.portrait(form.id, e, { num: form.num, shiny })} alt="" width="60" height="60" loading="lazy"
                  style={{ imageRendering: "pixelated", display: "block", margin: "0 auto", outline: alike.has(e) ? "2px solid var(--accent)" : "none" }} />}
              <figcaption className="help" style={{ fontSize: 11, overflow: "hidden", textOverflow: "ellipsis" }}>{label(e)}</figcaption>
            </figure>
          );
        })}
      </div>
      {side.alike.length > 0 && (
        <p className="help">{s("alike")}: {side.alike.slice(0, 6).map((p) => s("pair", { a: label(p.a), b: label(p.b) })).join(" · ")}{side.alike.length > 6 ? " …" : ""}</p>
      )}
    </article>
  );
}

export default function Retratos() {
  const { lang } = useApp();
  const s = (k, v = {}) => L(S[k], lang).replace(/\{(\w+)\}/g, (_, x) => (v[x] ?? ""));
  const [text, setText] = useState("");
  const [query, setQuery] = useState("");
  const [show, setShow] = useStored("silver-portraits-show", "all");
  const [shiny, setShiny] = useStored("silver-portraits-shiny", false);
  const [limit, setLimit] = useState(PAGE);
  useEffect(() => { const t = setTimeout(() => { setQuery(text.trim()); setLimit(PAGE); }, 250); return () => clearTimeout(t); }, [text]);
  const { data, error, reload } = useLoad(() => api.call("portrait_coverage", { query, show, colour: shiny ? "shiny" : "normal", limit }), [query, show, shiny, limit]);
  if (error) return <ErrorBox error={error.code === "not_found" ? { message: s("no_library") } : error} onRetry={reload} />;
  const t = data?.totals;
  return (
    <div className="space-y-5">
      <div>
        <h1>{s("title")}</h1>
        <p className="help">{s("intro")}</p>
      </div>
      <div className="panel space-y-2">
        <div className="flex flex-wrap items-center gap-2">
          <input className="field flex-1" style={{ minWidth: 200 }} value={text} onChange={(e) => setText(e.target.value)} placeholder={s("search")} aria-label={s("search")} />
          <span className="flex items-center gap-2">
            <Switch checked={!!shiny} onChange={(v) => { setShiny(v); setLimit(PAGE); }} label={s("shiny")} /><span aria-hidden="true">{s("shiny")}</span>
          </span>
        </div>
        <Tabs value={show} onChange={(v) => { setShow(v); setLimit(PAGE); }} tabs={["all", "missing", "alike"].map((id) => ({ id, label: s(id) }))} />
        {t && <p className="help">{s("sum", t)} {data.reviewed ? s("sum_alike", { n: t.alike_forms }) : s("no_review")}</p>}
      </div>
      {!data ? <Spinner /> : !data.forms.length ? <Empty title={show === "missing" && !query ? s("none_missing") : s("none")} /> : (
        <Section title={s(show)} count={data.matches}>
          <div className="space-y-3">
            {data.forms.map((f) => <Form key={f.id} form={f} emotions={data.emotions} shiny={!!shiny} lang={lang} s={s} />)}
          </div>
          {data.next_offset && limit < 200 && (
            <button type="button" className="btn" style={{ marginTop: 12 }} onClick={() => setLimit(Math.min(200, limit + PAGE))}>{s("more", { n: data.matches - data.forms.length })}</button>
          )}
        </Section>
      )}
    </div>
  );
}
