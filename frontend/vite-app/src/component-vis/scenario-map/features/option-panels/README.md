# option-panels (dir)

Everything floating on the map: a stack of round buttons in the top right, the legend and the attribution. Buttons
that open a panel use a flyout next to the stack; only one flyout is open at a time.

## Sub-directories

| Directory                 | Content                                                               |
|---------------------------|-----------------------------------------------------------------------|
| [`controls/`](./controls) | The individual buttons and the flyout with the display options        |
| [`info/`](./info)         | Legend and map attribution                                            |
| [`helper/`](./helper)     | Shared styles and the 3D toggle icon                                  |

## Files

| File                                       | Content                                                                                                                                         |
|--------------------------------------------|-------------------------------------------------------------------------------------------------------------------------------------------------|
| [`MapOptionStack.tsx`](./MapOptionStack.tsx) | The button stack: back, compass, 3D toggle and display options. `MapControlPanelKey` lists the flyouts; add a key there for a new one.        |
| [`MapControlButton.tsx`](./MapControlButton.tsx) | Round icon button used by the stack, with active and disabled states and an accessible label.                                             |
