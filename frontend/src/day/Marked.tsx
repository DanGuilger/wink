import { Fragment } from "react";

/** Text whose key words come between double asterisks, so a glance is enough. */
export function Marked({ children }: { children: string }) {
  let at = 0;
  return children.split("**").map((part, i) => {
    const key = at;
    at += part.length + 2;
    return i % 2 ? <b key={key}>{part}</b> : <Fragment key={key}>{part}</Fragment>;
  });
}
