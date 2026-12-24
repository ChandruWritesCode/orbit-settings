# Chandru’s setup

**A small-screen desktop with two comfortable columns.** Slide between windows with three fingers, reveal the desktop at the ends, and switch workspaces with a four-finger zoom. Dark surfaces follow the wallpaper. Widgets enter in sequence after switching workspaces.

This describes the original desktop with its companion modules. A standard Caelestia installation receives the compatible settings. It does not gain missing gesture handlers, custom dashboard code or widgets just by selecting this preset.

## Try the profile

1. Open Orbit and select **Presets**. This is also the initial page.
2. Read the availability count. Expand **Review** for each section to inspect old and new values. Existing matches are hidden. Expand **Show or hide unavailable settings** for skipped fields.
3. Clear the selection if you want to start with a single section. **Windows** changes the layout. **Shortcuts** can reassign existing keys. Select these explicitly.
4. Click **Stage selected**. The pending list shows the result. Visit another page to fine-tune the values. **Discard** resets the draft.
5. Click **Apply**. Reopen the relevant panel or use **Reload shell** when offered. Recover earlier values from **Backups**.

If Orbit reports a shortcut collision, deselect **Shortcuts**, apply other groups and resolve the individual binding in the editor. If the screen shows zero changes, everything available already matches. A changed or mismatched preset file is rejected. Run the matching source and JSON file from the same release.

## New desktop features

The preset does not start Screen Time, export history, enable hardware helpers or replace your overview template. Choose [Workspace motion](DESKTOP.md#overview) or [Screen Time](DESKTOP.md#private-screen-time) separately. The motion values below describe compatible controls in the snapshot.

## What is in this snapshot

| Area | Reference behaviour |
|---|---|
| Windows | Scrolling layout, 50% columns, rightward insertion, manual expansion, focus wrapping, 0 px inner and outer gaps, 5 px single-window gap. |
| Input | Natural trackpad scrolling, two-finger scroll multiplier 1.57, pointer sensitivity 0.8 only when an existing device block can be identified. |
| Custom navigation | Three fingers sideways follow the strip, up opens overview and down closes it. Desktop reveal stops at 25%, 50% and 100%. Four fingers sideways use the zoom handler. |
| Motion | Fast movement, reduced effects on battery, five overview rows, 50 ms entry delay, 600 ms animation and 55 ms stagger for supported widgets. |
| Panels | Hover bar, 350 ms delayed reveal with the add-on, five workspace indicators, clock with date and seconds. |
| Appearance | 16 px corners, 96% window opacity, 76% base and 62% layer opacity. The wallpaper palette uses a vivid sample from the lower region, dark mode and OLED-black surfaces. |
| Wallpaper | Four seconds after unlock, automatic freeze, 1× playback. Choose a local video first. The snapshot has a zero-duration automatic freeze fade. |
| Dashboard and phone | Dashboard, Media, Phone in third position, Performance and Weather where present. Mirroring uses native quality with audio forwarding off. |
| Widgets | Existing battery card refreshes every four seconds. Covered-widget sleep delay is 400 ms. Account data is supplied locally. |
| Apps and keys | Local app choices include Ptyxis and Files in new windows, VS Code, Zen and an audio mixer. Super+O and Super+B are offered only for available Obsidian and ChatGPT launchers. Existing matching app targets are retained. |
| Idle | Five minutes to lock and seven minutes to screen off where matching idle actions already exist. Review before enabling on a shared device. |

The preset records the values Orbit read when this review build was prepared. In particular, its snap-strength control reads **83%** and special-workspace mirroring reads **off**. Those readings differ from earlier design targets. They were kept as observed. No changes were made to the originating machine.

## What the files mean

- [chandru.json](../presets/chandru.json) contains **319 settings** and two symbolic app shortcuts. The 319 comprise 318 original field values and the explicit scrolling layout. Only this file is consumed by the GUI. App choices are resolved from a small mapping in Orbit. No personal command strings are imported.
- [shell-extras.json](../presets/shell-extras.json) is a reference for status icon and toggle order, GIF speed, measurement units, fuzzy search, notification preferences and a few other native preferences. Use it to compare individual fields. Pasting it over shell.json would remove unrelated settings.
- [widget-layout.json](../presets/widget-layout.json) records the twelve cards, positions, sizes, grid and visual options. It is a reference for the widget editor, without account settings, monitor names or the original device bindings. It is not a drop-in Desktop Widget Control configuration.

The preset's **visual groups** start checked when changes are available. These are Appearance, Panels, Launcher, Dashboard, Widgets, Wallpaper colours and Motion. Other groups require explicit selection. The panel and launcher groups also include behaviour such as notification timing. Read their changes first. Matching values may represent a fallback where an override is absent.

## Rebuild the widget layout

The original display was 1920 × 1200 with a 56 px grid. In Desktop Widget Control, select Edit and use the coordinates below as starting points. Move right-side cards inward on smaller screens. The Phosphor theme and standard look were selected in the host. A compatible Orbit colour hook can override the resulting colours.

| Card | Grid x, y | Size |
|---|---|---|
| RAM ring | 0, 1 | S |
| CPU graph | 4, 1 | S |
| Network | 0, 5 | M |
| Usage limits | 0, 9 | M |
| GitHub profile | 0, 13 | L |
| LED clock | 26, 1 | M |
| Focus timer | 26, 5 | S |
| Weather | 30, 5 | S |
| Media | 26, 9 | M |
| Battery power | 26, 13 | M |
| Calendar | 26, 17 | M |
| Phone | 11, 17 | W |

## Boundaries

Personal images, GIF files, videos, account IDs, city, secrets, app history, pairing data, interfaces, debug endpoints, facial authentication, startup commands and arbitrary user shortcuts are excluded. App-specific data remains local. The preset does not install software, pair phones, enable remote debugging, change CPU policy or modify the display manager.

For exact field IDs and typed values see [Settings](SETTINGS.md). Maintainers updating the reviewed preset should follow [Contributing](../CONTRIBUTING.md).
