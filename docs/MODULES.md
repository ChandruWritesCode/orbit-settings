# Integrations and command reference

Orbit edits settings in several independent projects. A page in the sidebar does not prove its backend is installed. The installer copies the editor, overview template and Screen Time helper into the user’s app directory. Installing the app leaves the running desktop unchanged. Use [the desktop guide](DESKTOP.md) to enable modules. Standalone hardware helpers live in the source checkout under `integrations/` and require matching files or hardware.

## Support matrix

| Area | Available in this source tree | What is required separately |
|---|---|---|
| Shell | Direct JSON controls and bundled preset | Existing Caelestia shell.json. |
| Lua desktop | Native layout, variables, compatible shortcuts, managed settings and gesture editing | Caelestia Lua dotfiles, working Hyprland, matching variables and hooks. |
| Scrolling | Native layout and 50% width choice. Controls for existing custom snap, wheel and reveal handlers | The Orbit touch and manual scrolling blocks must already exist. The special workspace switch adapts those blocks to the active overlay. |
| [Workspace motion](DESKTOP.md#overview) | Five icon layouts, proximity zoom, special workspace focus, drag destinations and optional Super+Up / Down with blur | Quickshell, Hyprland, Caelestia QML and qmlcachegen. Swipe-driven workspace zoom uses a separate OrbitZoom module. |
| [Screen Time](DESKTOP.md#private-screen-time) | Opt-in summary, hourly and weekly charts, per-app totals, JSON export and removal | Writable Caelestia 2.5 user shell with a supported dashboard. The CLI works independently of Studio. |
| Wallpaper | Live wallpaper and palette patch helpers, preview and settings | Compatible user-owned shell sources and multimedia tools. Colour integration with widgets needs a matching widget host. |
| Dashboard | Native tab settings, existing card switches and tab order editor | Per-card changes need the Orbit dashboard module and orbit-dashboard.ini. |
| Widgets | Host controls and settings for recognised animation, power and data modules | Desktop Widget Control and the matching add-ons for cascade, sleep, usage and battery. Geometry reference in [Preset](PRESET.md). |
| Phone | GSConnect settings link and existing phone integration preferences | GSConnect, a paired phone, the optional Orbit dashboard phone module and scrcpy for mirroring. No ADB configuration or pairing is bundled. |
| Window memory | Enable and tune an existing restore hook | A matching orbit-memory.lua and hook. No user's saved window positions are distributed. |
| Power | Idle controls, existing effect profiles and hardware-specific buttons | TLP, brightnessctl or wlr-randr for the corresponding actions. Processor tuning and walk-away detection are outside scope. |
| Lock | Existing notification, wallpaper and supported face-login preferences | Existing lock-screen integration. Orbit does not install PAM, change the keyring, enrol faces or configure GDM. |

## Standalone helpers

Run these checks from the source checkout without sudo. Each checks one integration. A successful check does not establish that a physical device works. Read [compatibility and rollback](DESKTOP.md#optional-integrations-for-existing-setups) before applying a helper.

| Check | What it targets |
|---|---|
| `python3 integrations/orbit-bluetooth.py --check` | BlueZ actions and Nexus pairing components |
| `python3 integrations/orbit-campus.py --check` | Shared Wi-Fi support for an existing Orbit Phone installation |
| `python3 integrations/orbit-hdr.py --check` | Intel eDP-1 brightness and HDR quick controls |
| `python3 integrations/orbit-eco.py --check` | Battery-aware polling for a compatible widget host |

## Advanced CLI

Use `python3 orbit.py FLAG` from a trusted checkout. Run one operation at a time. These helpers are retained for compatible source layouts. **Only the three rows explicitly marked with a check command support that dry-run workflow.** Other flags can modify files immediately. Back up before use. An unsupported upstream version should be left unchanged.

| Operation | Check where supported | Meaning and reversal |
|---|---|---|
| `--dynamic` | `--dynamic --check` | Validate or install live-wallpaper hooks. A new installation can generate a silent sample locally. Undo with `--undo-dynamic`. |
| `--colours` | `--colours --check` | Integrate the wallpaper palette with recognised shell and widget files. Undo with `--undo-colours`. |
| `--material-overview` | `--material-overview --check` | Upgrade a matching installed overview and close gesture. Undo with `--undo-material-overview`. |
| `--overview` | None | Assign three-finger up and down to open and close an existing overview. Restore the previous bindings from history. |
| `--niri` | None | Switch a supported older overview to a scrolling presentation. Undo with `--undo-niri`. This does not install the niri compositor. |
| `--scroll-edge` | None | Legacy scrolling helper for a particular Lua layout. Undo with `--undo-scroll-edge`. Avoid mixing it with the newer custom scrolling block. |
| `--efficient` | None | Patch matching visualiser, notification and overview components. Undo with `--undo-efficient`. |
| `--measure` | None | Read a short power and process sample using BAT0. Not a cross-device battery-life benchmark. |
| `--new-windows` | None | Set compatible terminal and file manager commands to request separate windows. Use history to revert. |
| `--maximize` | None | Request Super+F for maximize and Super+Alt+F for fullscreen where supported. Use history to revert. |
| `--sample-palette` | None | Internal wallpaper event helper. May change the active palette. |

The dynamic and colour operations can also install the app, restart shell components and write separate module backups. An undo action only reverses the code it recognises. It need not remove media, backups or caches. Avoid experimental flags on a primary desktop until their checks and recovery paths have been tested on a disposable account.
