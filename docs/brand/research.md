# Brand research

Research behind Wink's visual identity, done on 2026-12-15 after a first
brand book draft was rejected as predictable. Four studies: Render, Neon, the
2024–2026 state of the art, and the pigeon itself.

## Render (render.com)

Read from the site's own HTML, CSS and JS bundles.

- **A generated signature.** The hero sits on a landscape drawn by a
  hand-written WebGL fragment shader: three noise ridges, colour that flows
  "like poured glaze", sun glow, haze, crest light and grain. No three.js.
- **The scene reacts to the product.** Speed, glints, a scanline and a success
  tint follow the demo's deploy state, eased exponentially.
- **Colour as weather.** Named tones (dawn, glacier, linen, twilight…) each set
  five roles: warm, mid, cool, near, sun. Every section can change "weather"
  and stay one brand.
- **Kinetic type.** Headlines "burn" in letter by letter: blur, lift and a hot
  gradient cooling to ink, 18–24 ms apart.
- **A small easing language.** `cubic-bezier(.16,1,.3,1)` for arrivals, a hard
  in-out for state changes, one springy pop.
- **Product shown as a simulation**, never a screenshot: live log, travelling
  pulses, scrubbable timeline.
- **Performance as craft.** 24–30 fps cap, pixel-ratio cap, render only when
  visible, static fallback, full reduced-motion paths.

## Neon (neon.com)

Read from the open-source site repository and the live bundles. Neon had two
eras:

- **2024 to January 2026: cinematic.** Pre-rendered 3D loops of glass, chrome
  and light; idle and active videos crossfading on hover at safe frames;
  edge-lit cards from stacked radial gradients; heavy cursor springs
  (stiffness 50, damping 20, mass 6); Rive cards; everything feathered with
  masks and grain.
- **Since January 2026: systematic.** Black with green rationed to data,
  pixel and dot-matrix visuals, engraved monochrome 3D, Rive state machines
  driven by data binding, a Canvas2D dot globe with hand-tuned easing.
- **No real-time 3D in either era.** Complexity comes from offline-rendered
  video and Rive, mounted only when visible.

## State of the art, 2024–2026

What separates premium from amateur:

1. One owned signature system (Render's hills, Stripe's gradient, Resend's
   cube), not a pile of effects.
2. Motion as continuity: "we fly instead of teleport" (Family).
3. Hand-tuned timing and physics instead of default easing.
4. The product itself shown working.
5. A novelty budget: bold in one moment, quiet everywhere else (Dia, Family's
   delight curve).
6. Visible hand-made craft in an era of generic AI imagery.
7. Materials with weight: glass, metal, paper.
8. Typography as identity, including editorial serifs returning to tech.
9. Texture over gloss: grain, dithering, linework.
10. Performance and progressive enhancement as part of the craft.

Mascots that do not look childish split a one-colour emblem from a richer
character, build the emblem with a rigorous construction (Twitter's bird from
circles), let the character do its job rather than mug, and follow rules of
restraint (GitHub keeps Mona out of serious topics).

The single closest reference is **Messenger** by abeto: a calm, adult web game
about making deliveries.

Warnings: the cartoon wink is Mailchimp's signature; "Wink" is also a
smart-home brand (a trademark search is pending); teal is Perplexity's.

## The pigeon

- **The neck colour is structural, not pigment.** Interference in a keratin
  cortex about 450–500 nm thick over melanin produces it. Green barbules turn
  purple as the viewing angle grows, and purple ones turn green. Measured
  peaks: 500 and 700 nm at about 5°, 470 and 670 nm at about 40° (Okazaki
  2019). "Purple" is a blue plus red mix, not a single wavelength.
- **Rendering it is solved science.** Belcour and Barla's thin-film model
  (2017) runs in a fragment shader; rock dove feathers were rendered in
  SIGGRAPH 2022 and in the SIGGRAPH Asia 2024 best paper (Yu et al.).
- **Palette from physics** (real, dim reflectance, keratin on melanin, 480 nm):
  `#1F4637` facing, `#2E3C45` at 30°, `#40374E` at 40°, `#543C57` at 50°.
- **Other colours:** slate plumage around `#67717A`, near-black wing bars, an
  orange "gravel" iris around `#B14A1E`, coral to dark-red feet, off-white cere.
- **History.** In 1850 Paul Julius Reuter flew stock prices by pigeon between
  Aachen and Brussels, beating the train by hours (Reuters' own fact sheet):
  news by pigeon is part of the history of news agencies. The Paris siege
  post (1870–71) carried microfilmed messages of about 0.05 g each. Marey
  photographed and sculpted pigeon flight in successive phases (1883–87).
- **Homing.** Pigeons combine sun compass, magnetic and olfactory cues and
  landmarks, and keep faithfully to learned routes.

## Building the pigeon in 3D

Tried on 2026-12-16, after two rejected drafts drawn in vector code.

- **Blender 4.5, driven by scripts**, gives film-quality stills and video. Its
  standard material already simulates thin-film interference, so each facet of
  the neck shows its own color depending on the angle.
- **The same geometry runs live in the browser** with three.js, about 700
  vertices, over a background rendered in Blender, and stays close to the film.
- **The page really folds.** The body is one continuous sheet that rolls up, so
  the headline read on the page ends up wrapped around the pigeon.
- **The logo comes from the model:** its visible facets, projected and cut into
  vector shapes.
- Not measured yet: the live scene on the modest hardware profile.

## Sources

- Render: https://render.com and its `_next/static` bundles; brand kit linked
  from the site.
- Neon: https://github.com/neondatabase/website (commit `9707cbe` for the
  2024–25 site, `main` for today), https://neon.com/brand,
  https://neon.com/blog/new-neon-logo, https://pixelpoint.io/case-studies/neon/
- Family: https://benji.org/family-values
- Messenger: https://www.awwwards.com/messenger.html
- Dia: https://browsercompany.substack.com/p/the-strategy-behind-dias-design
- GitHub mascots: https://brand.github.com/graphic-elements/mascots
- Twitter bird construction: https://www.fastcompany.com/90310504/4-things-you-didnt-know-about-twitters-logo
- Pigeon iridescence: Yin et al. 2006, Phys. Rev. E 74, 051916; Okazaki 2019,
  https://plaza.umin.ac.jp/~e-jabs/7/7.76.pdf; Yu et al. 2024,
  https://par.nsf.gov/servlets/purl/10592960
- Thin-film rendering: Belcour and Barla 2017,
  https://belcour.github.io/blog/research/publication/2017/05/01/brdf-thin-film.html;
  https://github.com/KhronosGroup/glTF/blob/main/extensions/2.0/Khronos/KHR_materials_iridescence/README.md
- Reuters 1850: https://www.thomsonreuters.com/content/dam/ewp-m/documents/careers/en/pdf/reutersfactsheet2018.pdf
- Marey: https://www.moma.org/collection/works/50605
