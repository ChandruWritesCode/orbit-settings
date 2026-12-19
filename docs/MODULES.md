# Integrations and command reference

Orbit edits settings in several independent projects. A page in the sidebar does not prove its backend is installed. The main installer copies the editor and can create the basic overview. Other integrations may need separately installed, matching files. The original machine's entire dotfiles, services, setup scripts, login configuration and hardware patches are intentionally outside this repository.

## Support matrix

| Area | Available in this source tree | What is required separately |
|---|---|---|
| Shell | Direct JSON controls and bundled preset | Existing Caelestia shell.json. |
| Lua desktop | Native layout, variables, compatible shortcuts, managed settings and gesture editing | Caelestia Lua dotfiles, working Hyprland, matching variables and hooks. |
| Scrolling | Native layout and 50% width choice. Controls for existing custom snap, wheel and reveal handlers | The original finger-following, custom edge-reveal and special-workspace Lua code must already be present. |
| Overview | Basic overview QML and version-sensitive upgrade helpers | Quickshell and a compatible gesture configuration. The full zoom transition needs separate OrbitZoom code. |
| Wallpaper | Live wallpaper and palette patch helpers, preview and settings | Compatible user-owned shell sources and multimedia tools. Colour integration with widgets needs a matching widget host. |
| Dashboard | Native tab settings, existing card switches and tab order editor | Per-card changes need the Orbit dashboard module and orbit-dashboard.ini. |
| Widgets | Host controls and settings for recognised animation, power and data modules | Desktop Widget Control and the matching add-ons for cascade, sleep, usage and battery. Geometry reference in [Preset](PRESET.md). |
| Phone | GSConnect settings link and existing phone integration preferences | GSConnect, a paired phone, the optional Orbit dashboard phone module and scrcpy for mirroring. No ADB configuration or pairing is bundled. |
| Window memory | Enable and tune an existing restore hook | A matching orbit-memory.lua and hook. No user's saved window positions are distributed. |
| Power | Idle controls, existing effect profiles and hardware-specific buttons | TLP, brightnessctl or wlr-randr for the corresponding actions. Processor tuning and walk-away detection are outside scope. |
| Lock | Existing notification, wallpaper and supported face-login preferences | Existing lock-screen integration. Orbit does not install PAM, change the keyring, enrol faces or configure GDM. |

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
