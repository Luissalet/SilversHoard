// A noted moment opened by its address: goes straight to its battle at that turn.
import React, { useEffect } from "react";
import { api } from "../api.js";
import { useApp } from "../context.js";
import { FamilyLoadError } from "../components/family.jsx";
import { Spinner, useLoad } from "../components/ui.jsx";

export default function Momento({ param }) {
  const { t } = useApp();
  const { data, error, reload } = useLoad(() => api.call("replay_mark_get", { id: param }), [param]);
  useEffect(() => { if (data?.path) window.location.replace(`${data.path}&from=family`); }, [data?.path]);
  if (error) return <FamilyLoadError error={error} onRetry={reload} back="#/historial" />;
  return <div className="flex items-center gap-2"><Spinner /> {t("loading")}</div>;
}
