# icons (dir)

Icons inside the badges.

## Files

| File                                 | Content                                                                                                                                                                       |
|--------------------------------------|-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| [`BadgeIcon.tsx`](./BadgeIcon.tsx)   | One icon with an optional caption. The outer box has a fixed size and only the glyph scales, so dragging a slider doesn't make the badge reflow.                              |
| [`icon-helper.ts`](./icon-helper.ts) | Maps technology keys to the SVG icons and computes the icon scale from the share. Only for badges: the SVGs use gradient ids, which break when the same icon is mounted elsewhere first. |
