import { en } from "./en.ts";
import { text } from "./text.ts";

const known = (key: string): key is keyof typeof en => key in en;

/** A trait as it reads in the middle of a sentence. Names are what they are. */
export function nameOf(trait: string): string {
  const [sort, ...rest] = trait.split(":");
  const key = `trait.${sort}.${rest.join(":")}`;
  return known(key) ? text(key) : rest.join(":");
}

export function listOf(traits: readonly string[]): string {
  const [first = "", second] = traits.map(nameOf);
  return second ? text("taste.and", { first, second }) : first;
}

export const asTitle = (words: string) => words.charAt(0).toLocaleUpperCase() + words.slice(1);
