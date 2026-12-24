# Desktop update

Use the [Fedora installer](../README.md#install-on-fedora) from a complete checkout. For an existing checkout, close Orbit, pull the default branch with `git pull --ff-only`, then run `/usr/bin/python3 install.py --check` and `/usr/bin/python3 install.py --open`. The installer backs up application files. Each change to the desktop is a separate opt-in action.

## Overview

In **Studio → Desktop → Workspace motion**, select any of the five layouts and apply it. Test with `qs -n -c orbit-overview`. Reopen the dialog to add the optional Super+Up / Super+Down shortcuts and compositor blur. Existing shortcuts are checked in the live session. The blur rule needs compositor blur to be enabled. Remove the controls separately before restoring an older overview.

Numbered workspaces appear first. Hyprland's special workspaces appear as they become available. Select a centre to activate its workspace, click an icon to focus its window, or drag an icon onto another workspace. Hover magnification varies with pointer distance. The clickable area stays anchored. Arrow keys and Enter work without a mouse. Escape dismisses the overview.

An existing five-style file with local changes keeps its own implementation when switching styles. To adopt the new template, back up the custom file, use **Restore previous overview** if available and apply a style to a supported base or missing overview. Keep your own version if you need custom changes.

## Three-finger scrolling

On an existing Orbit scrolling setup, go to **Scrolling → Use the same controls on the special workspace**. The topmost workspace now uses the same **Swipe sensitivity** and release settings as a regular workspace. An overlay must use the scrolling layout for the gesture to work. The app installer does not install a new gesture handler. Four-finger workspace gestures and mouse sensitivity are independent.

## Private Screen Time

Open **Studio → Desktop → Screen time** and check compatibility. Install tracking, reload Caelestia and open the dashboard. Click the summary for hourly totals today or yesterday, daily totals over seven days and focused time by application. A day with no tracking has no recorded usage. There is no retroactive import.

- Requires a writable user copy of Caelestia 2.5 under `~/.config/quickshell/caelestia`, Quickshell, Qt's qmlcachegen and the Hyprland session. Supports the stock dashboard and the Orbit Phone strip. A shell-only installation can use the CLI.
- Only one app is credited at a time. Unfocused time on the unlocked desktop is grouped as Desktop. Tracking pauses on session lock and after five minutes of idle time, subject to idle inhibitors. The Orbit live-wallpaper integration also reports sleep and panel-off events.
- History lives in `~/.local/state/orbit-screen-time/usage.json`. Each local date has 24 hourly totals and a map of app identifiers prefixed with @. Values are milliseconds. The tracker saves periodically and on pause. It prunes older days on writes. No titles or URLs are collected.
- **Export usage history** writes the last saved totals to a new private JSON file. It can contain personal app names. Keep it outside a public checkout. Exports are manual and are not deleted by the tracker.
- Remove the module before replacing your shell files. Reload Caelestia after removal. History is preserved. To erase it, delete only the usage file after removal. Preserve the backup until removal succeeds.

Equivalent commands from the checkout follow.

```bash
python3 screen_time.py --check
python3 screen_time.py && caelestia shell -rd
python3 screen_time.py --export ~/orbit-usage.json
python3 screen_time.py --undo && caelestia shell -rd
```

## Optional integrations for existing setups

These standalone helpers ship in the source tree. Read the matching script before use. They target particular existing modules and keep per-user backups. Run only the one you need. For example, check with `python3 integrations/orbit-bluetooth.py --check`, apply by omitting `--check`, or restore with `--undo`. Reload Caelestia after the Bluetooth patch. A mismatch means your files differ from the supported version. Keep changed files and review the backup before proceeding.

| Helper | Scope and prerequisites |
|---|---|
| orbit-bluetooth.py | BlueZ controls and pairing UI for compatible Caelestia Nexus pages. Requires PyGObject and BlueZ. |
| orbit-campus.py | Shared Wi-Fi pairing and scrcpy for an existing Orbit Phone dashboard, desktop widget and OnePlus launchers. Requires Android platform tools and a network permitting peer connections. Never share a pairing code. |
| orbit-hdr.py | Quick HDR control for a compatible Intel eDP-1 HDR panel with HyprMod and intel_backlight. Display changes can interrupt the picture. Use `--sdr` to return to SDR. |
| orbit-eco.py | Battery-aware refresh rates on a compatible Desktop Widget Control installation with Orbit idle hooks. Its optional local power measurement uses hardware-specific counters and shows active process names. |

The live wallpaper editor caches a silent playback copy under Orbit's state directory, up to 1920 × 1200 with a centre crop. Use a compatible FFmpeg build with libx264. Originals are unchanged. Allow extra disk space for the cache. Existing shell hooks need to match the wallpaper integration.

## Verification

Run `python3 -m unittest discover -s tests` and `python3 install.py --check`. Tests use temporary files. Check pointer selection, drag destinations, overlay focus and gesture behaviour in a live session before relying on them. Device support depends on local hardware. Roll back desktop modules individually before running `python3 install.py --undo` to restore the previous application.
