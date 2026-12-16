# Color and sky

The palette is a rooftop at six in the evening. Values are in
[`tokens.json`](tokens.json).

| Name | Hex | Where it comes from |
|---|---|---|
| Paper | `#F4ECDD` | The newspaper |
| Window | `#FFC98A` | Lit windows |
| Dusk | `#E79B62` | The low sky |
| Sky | `#C08A95` | The high sky |
| Eye | `#F2571C` | The pigeon's eye |
| Tile | `#A83A16` | The rooftop |
| Night | `#1A1420` | The city after dark |
| Ink | `#1E1519` | The print |
| Wall | `#211A30` | The building below the rooftop, behind the topics |

**Eye orange is the brand's signal.** It marks what is active and what is for
you. It is never decoration, and it never counts unread items.

## Themes

Two themes, *Paper* (light) and *Night* (dark), follow the system setting.
Every text color passes 4.5:1 against its background in both.

## Neck

In 3D the neck's colors come from light on a thin film and change with the
angle. The flat values in `tokens.json` exist only to draw the symbol.

## Sky

The scene in the app follows the reader's clock:

| Sky | Hours |
|---|---|
| Dawn | 05:00 to 07:59 |
| Day | 08:00 to 16:59 |
| Dusk | 17:00 to 19:59 |
| Night | 20:00 to 04:59 |

Text over the scene sits on the empty side of the sky, never on the pigeon.
