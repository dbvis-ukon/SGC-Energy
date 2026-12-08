# controls (dir)

The buttons in the map's control stack and the flyout they open.

## Files

| File                                             | Content                                                                                                                                              |
|--------------------------------------------------|------------------------------------------------------------------------------------------------------------------------------------------------------|
| [`MapBackButton.tsx`](./MapBackButton.tsx)       | Zooms out one scope level (building → cluster → quarter) and moves the camera along. Hidden at the cluster overview, which is the outermost level for now. |
| [`MapCompassControl.tsx`](./MapCompassControl.tsx) | Compass that follows the map's rotation; a click turns the map back to north.                                                                    |
| [`Map3DToggle.tsx`](./Map3DToggle.tsx)           | Switches between flat and 3D buildings; hovering shows a preview of the other state.                                                                |
| [`MapDisplayOptions.tsx`](./MapDisplayOptions.tsx) | Contents of the display flyout: color encoding, network on/off and carrier, badge icons.                                                          |
| [`MapControlFlyout.tsx`](./MapControlFlyout.tsx) | The flyout panel and its building blocks (section, divider, row, choice), styled for the dark glass look.                                           |
