// A finished battle or a played cup told in prose, to read here or copy.
import React, { useEffect, useState } from "react";
import { api } from "../api.js";
import { useApp } from "../context.js";
import { Busy, useBusy } from "./ui.jsx";

export default function Chronicle({ tool, id }) {
  const { t, lang, notify } = useApp();
  const [told, setTold] = useState(null);
  const [busy, run] = useBusy();
  useEffect(() => setTold(null), [tool, id, lang]);
  const read = () => run("read", async () => setTold(await api.call(tool, { id, lang })));
  const copy = () => run("copy", async () => {
    await navigator.clipboard.writeText(told.markdown);
    notify(t("told_copied"));
  });
  const lines = (told?.markdown || "").split("\n").filter((x) => x.trim() && !/^[#|]/.test(x));
  return (
    <section className="panel space-y-2" aria-label={t("told_title")}>
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h2 className="m-0">{t("told_title")}</h2>
        <div className="flex flex-wrap gap-2">
          {told ? <Busy busy={busy.copy} className="btn btn-sm" onClick={copy}>{t("told_copy")}</Busy>
            : <Busy busy={busy.read} className="btn btn-sm" onClick={read}>{t("told_read")}</Busy>}
        </div>
      </div>
      {lines.map((x, i) => <p key={i} className="m-0">{x.replace(/\*+/g, "")}</p>)}
    </section>
  );
}
