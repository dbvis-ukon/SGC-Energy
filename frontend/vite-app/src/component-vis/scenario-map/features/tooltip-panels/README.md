# tooltip-panels (dir)

Pop-ups for hovered or selected map features. **Unused:** the details are shown in the sidebar instead.

Pop-ups and tooltips depend on a mouse cursor and don't work well on touch devices. To work in any browser, the
prototype relies on plain clicks and drags only.

## Files

| File                             | Content                                                                                                                                              |
|----------------------------------|------------------------------------------------------------------------------------------------------------------------------------------------------|
| [`MapPopup.tsx`](./MapPopup.tsx) | Pop-up with collapsible sections per building, edge or injection point, including the applied retrofit measures and a link to the retrofit calculator. **Unused:** not imported. |
| [`MapTooltip.tsx`](./MapTooltip.tsx) | Older pointer tooltip. **Unused:** fully commented out.                                                                                                       |
