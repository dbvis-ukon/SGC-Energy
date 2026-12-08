# helper (dir)

Color logic shared by the scenario map and the retrofit calculator, so both use the same scales.

## Files

| File                                       | Content                                                                                                                                                                                                                                                   |
|--------------------------------------------|-----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| [`color-helper.ts`](./color-helper.ts)     | Conversions between hex and the RGB(A) arrays deck.gl uses, opacity, interpolation between two or more colors, and shared constants. `FALLBACK_COLOR` is a bright purple, so missing data stands out on the map.                                        |
| [`display-helper.ts`](./display-helper.ts) | The heat demand scale in the colors of the German energy certificate (A+ to H), as hex for the UI and as RGB for the map. Also the reversed gradient for the retrofit level (0 % = red, 100 % = green) and a text color that stays readable on each band. |
