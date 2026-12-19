# Orbit feature ballot

These are proposals. None of the items below is approved just because it appears here. Some extend an existing control. The [field reference](SETTINGS.md) and [Caelestia inventory](SHELL.md) give the exact current coverage. Pick IDs in any order, for example **A1, B2, D1**. You can also give a precise setting path.

## A · Setup and recovery

- **A1** Compatibility report — Detect supported versions, missing packages, writable files and mismatched configuration formats before editing.
- **A2** Change preview — Show each proposed change by file, with a compact text comparison and a way to exclude an individual edit.
- **A3** Try and revert — Temporarily apply visual changes for 15 seconds, then undo them unless confirmed.
- **A4** Snapshot manager — Name, compare, pin, prune and selectively restore backups.
- **A5** Portable profiles — Create, clone, rename and export personal presets with secrets, commands and machine paths excluded.
- **A6** Automatic profiles — Switch selected settings on battery, docking, external monitor connection or a schedule. Include a pause switch.
- **A7** Settings navigation — Pin favourites, show modified settings only, reset individual fields and search by config path.

## B · Appearance and media

- **B1** Typography — Choose font families, sizes, weights, italics and variable font axes for headings, labels, body, icons and monospace text.
- **B2** Shape and density — Preview spacing, padding, corners, deformation and compact or comfortable density across panels.
- **B3** Wallpaper collection — Add folders, favourites, per-display images, shuffle and scheduled day or night wallpapers.
- **B4** Live wallpaper editor — Trim loops, set frame limits, choose a crop and preview the unlock fade on AC or battery.
- **B5** Colour studio — Preview palette variants side by side, save palettes, inspect contrast and choose accents separately for each component.
- **B6** Desktop clock and visualiser — Place and scale the clock, tune its backdrop and shadow, and change the spectrum spacing and auto-hide.
- **B7** Images and GIFs — Add GIF speed, bundled asset reset, aspect ratio guides and file size warnings to existing image previews.
- **B8** App appearance — Opt into matching GTK, Qt, cursor, icons and browser colour preferences with a per-toolkit restore action.

## C · Bar, dashboard and shell

- **C1** Bar layout — Reorder modules, choose an edge, change reveal width and delay, and assign edge and wheel actions independently.
- **C2** Workspace indicators — Select numbers, icons, names, custom labels, special workspace icons, ignored apps and per-monitor filtering.
- **C3** Tray and popouts — Pin or hide tray icons, substitute icons, rearrange status icons and control which popouts respond to hover.
- **C4** Dashboard editor — Drag cards and tabs, change spans, set the opening tab, adjust spacing and preview the compact layout.
- **C5** Performance cards — Select CPU and GPU sensors, disks, interfaces, graph history, units, thresholds and update intervals.
- **C6** Media player — Select player priority, aliases, album artwork, lyric provider, position controls and visualiser behaviour.
- **C7** Calendar and weather — Week start, multiple locations, units, timezone, event sources and opt-in calendar integrations.
- **C8** Quick settings — Sort toggles, select utility cards and define which actions may appear in the sidebar.
- **C9** Notifications — Per-app rules, urgency, history, grouping, quiet hours, fullscreen behaviour and swipe thresholds.
- **C10** Indicators and toasts — Position and size, feedback for charging, media, keyboard, microphone, VPN and audio device changes.
- **C11** Session menu — Arrange logout, shut down, restart and hibernate, edit icons and choose confirmation behaviour.
- **C12** Launcher — Favourites, hidden apps, prefixes, fuzzy search scopes, custom actions, result limits and wallpaper grid size.

## D · Window management and navigation

- **D1** Window rules — Pick a running app and set its initial workspace, size, opacity, floating behaviour and whether Orbit remembers it.
- **D2** Scrolling editor — Preview column widths, add reveal stops, tune velocity and friction, test snapping on release and set per-workspace behaviour.
- **D3** Workspace manager — Rename workspaces, pin them to monitors, choose layouts, set persistent workspaces and edit special workspace shortcuts.
- **D4** Overview designer — Grid or strip, zoom, live previews, blur, drop zones, card controls and keyboard focus behaviour.
- **D5** Animation editor — Tune easing curves, zoom, crossfades and stagger timings, with a reduced-motion profile.
- **D6** Window memory — Inspect and clear saved layouts, exclude apps, restore floating geometry across monitors and reset stale entries.
- **D7** Multiple displays — Arrange monitors visually, set scale, rotation, refresh rate, adaptive sync and mirrored output with timed recovery.
- **D8** Window groups — Tab styling, automatic grouping rules, group navigation, split placement and gaps by layout.

## E · Input and shortcuts

- **E1** Gesture recorder — Assign swipes and pinches by finger count and direction with a live test area.
- **E2** Device profiles — Select a specific mouse, keyboard or touchpad and edit its supported acceleration, handedness and scrolling options.
- **E3** Keyboard layouts — Multiple layouts, per-window switching, compose keys, modifier remapping and indicator behaviour.
- **E4** Shortcut layers — Chords, submaps, per-app bindings, long press, release, repeat and a conflict inspector across layers.
- **E5** Shortcut portability — Export a printable cheat sheet, import reviewed bindings and compare with stock defaults.
- **E6** Mouse actions — Configure button and wheel mappings, drag thresholds, modifier grabs and edge actions.
- **E7** Accessibility — Large text, high contrast, pointer visibility, low motion and keyboard-only navigation tests.

## F · Desktop widgets

- **F1** Layout designer — Drag, resize, align, lock and duplicate widgets on a grid with per-monitor layouts and display scaling.
- **F2** Widget templates — Preview and adapt the bundled layout reference, assign missing widget types and preserve each user's own accounts.
- **F3** Widget styling — Per-card colour, radius, font, padding, transparency, border and shadow overrides.
- **F4** Visibility rules — Show by workspace, monitor, battery state or app. Tune coverage thresholds and pause hidden data sources.
- **F5** Data refresh — Per-source intervals and manual refresh with stale data and error indicators.
- **F6** Widget catalogue — Browse local providers, inspect dependencies, preview widget examples and remove optional integrations.

## G · Laptop, connectivity and privacy

- **G1** Battery panel — Live watts, rolling averages, charge limits if supported, battery health and separate screen-on comparisons.
- **G2** Power settings — Detect the active power service and tune only chosen display and effects policies. Leave CPU settings alone by default.
- **G3** Audio — Per-app volume, default devices, microphone feedback, safe maximum level and Bluetooth audio profiles.
- **G4** Network controls — Wi-Fi and Bluetooth device lists, VPN providers, connection status and configurable refresh intervals.
- **G5** Phone integration — Generalise GSConnect beyond one phone, detect available actions, handle reconnects and show transfer failures.
- **G6** Mirroring controls — Choose an authorised device, USB or hotspot mode, playback quality, orientation, audio, disconnect and an explicit TCP-off action.
- **G7** Lock screen — Layout, clock, wallpaper, sensitive notification redaction and idle rules. Leave system authentication and keyring configuration untouched.
- **G8** Privacy controls — Local-only mode, clipboard retention, screen-sharing indicators and redaction of diagnostics and exports.

## H · Project and distribution

- **H1** Platform support — Detect distro-specific binaries, support XDG directories and test Fedora and Arch against a version matrix.
- **H2** Optional module manager — Versioned add-ons with dependency checks, dry runs, individual enable or disable and rollback.
- **H3** Settings coverage — Generate controls from verified shell metadata with typed editors for lists, maps and nested objects.
- **H4** Update checks — Compare compatible releases, display changes and verify downloaded packages before installation.
- **H5** Developer tools — Redacted diagnostics, configuration validation, logs and developer documentation for new controls.
- **H6** Distribution — Tagged releases, Fedora packaging, an Arch package recipe, automated tests and a documented uninstall process.
- **H7** Localisation — Translations, locale-aware measurements, time formats and right-to-left layout.
- **H8** Advanced editors — Guarded configuration editor, references, automatic formatting and side-by-side review of manual changes.
