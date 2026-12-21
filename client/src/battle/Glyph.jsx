// The drawn signs of the replay bar (play, pause, back to the start, one step), the same in the app and in the pages friends open.
import React from "react";

export default function Glyph({ d }) {
  return <svg width="13" height="13" viewBox="0 0 24 24" fill="currentColor" stroke="currentColor" strokeWidth="2" strokeLinejoin="round" aria-hidden="true"><path d={d} /></svg>;
}
