import { en } from "./en.ts";

export type TextKey = keyof typeof en;

/** A text from the catalog, with each {name} replaced by its value. */
export function text(key: TextKey, values: Record<string, string | number> = {}): string {
  return en[key].replace(/\{(\w+)\}/g, (_, name: string) => {
    const value = values[name];
    if (value === undefined) throw new Error(`The text "${key}" needs a value for "${name}"`);
    return String(value);
  });
}
