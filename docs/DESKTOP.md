# Desktop features

[Install Orbit](../README.md#install-on-fedora) · [Overview](#overview) · [Screen Time](#private-screen-time) · [Optional tools](#optional-integrations-for-existing-setups)

## Updating an existing setup

The app installer and the desktop modules have separate lifecycles. After [updating Orbit](../README.md#update-or-roll-back), choose only the changes you want. Finish or discard pending edits before opening the module dialogs.

| Existing setup | Next step |
|---|---|
| Original Orbit Material overview or unmodified first five-style build | Apply a style again to load the current template. |
| Five-style overview with local changes | Switching styles preserves the edited implementation. Back up the QML before replacing it. |
| Earlier Orbit Screen Time installation | Check compatibility, install the update and reload the shell. Saved history stays in place. |
| No dashboard or hardware add-ons | Skip the optional helpers. The main editor works independently. |

## Overview

Open **Studio → Desktop → Workspace motion**. Pick a [layout](../README.md#workspace-motion) and select **Apply for next overview**. From a terminal in Hyprland, run `qs -n -c orbit-overview` to test it. This needs Quickshell, the Caelestia QML modules and a compatible Qt installation.

### Navigation

| Action | Result |
|---|---|
| Move near an icon | The icon follows the pointer slightly and grows as you approach. Its click target stays anchored. Hover to see the window title. |
| Click an icon or press Enter | Focus the selected window, even when two windows share an app icon. |
| Click a centre or press 1–9 | Activate a workspace. Number keys select existing numbered workspaces. |
| Up / Down or wheel | Change the selected workspace. |
| Left / Right or Shift + wheel over a workspace | Browse windows and page through crowded groups. |
| Drag an icon | Drop on another workspace or **New workspace**. Hold near an edge to scroll. |
| Escape | Cancel a drag, or close the overview when no drag is active. |

Hyprland’s special workspaces follow the numbered ones. The main overlay is labelled **Special**. Named overlays such as **Music** have separate groups. Click an app in a hidden overlay to open it and focus that specific window. Selecting a regular window returns to the numbered workspace.

### Shortcuts and blur

Reopen **Workspace motion** in full mode. Choose **Add Super+Up / Down and blur** and confirm. Super+↑ opens the overview and Super+↓ closes it. Orbit checks live bindings and preserves conflicts. Blur requires compositor blur to be enabled. The overview shows the desktop behind a translucent layer without requesting a screenshot of each window.

### Restore an overview

Remove the optional keys and blur in the same dialog first. Then choose **Restore previous overview**. Orbit restores the original file or removes the file it created. If the file changed after installation, compare `~/.config/quickshell/orbit-overview/shell.qml` with your own backup before proceeding. The restore record is `~/.local/state/orbit-settings/workspace-motion.json`. Keep it until restoration succeeds.

## Three-finger scrolling

On an existing Orbit scrolling setup, go to **Scrolling → Use the same controls on the special workspace**. The topmost workspace now uses the same **Swipe sensitivity** and release settings as a regular workspace. An overlay must use the scrolling layout for the gesture to work. The app installer does not install a new gesture handler. Four-finger workspace gestures and mouse sensitivity are independent.

## Private Screen Time

1. In full mode, open **Studio → Desktop → Screen time** and choose **Check compatibility**.
2. Choose **Install or update dashboard tracking**. Confirm the Caelestia reload when prompted.
3. Open **Dashboard**. The summary shows today’s total and a small hourly chart. Wider dashboards also show yesterday and the most-used app. With Orbit Phone, the summary sits below the phone controls.
4. Click the summary or select **Screen time**. Hover over or tap a bar to read its value.

| Range | Graph | App list |
|---|---|---|
| Today | Hourly totals since local midnight | Time in focus today |
| Yesterday | Hourly totals for the previous calendar day | Time in focus yesterday |
| Last 7 days | Daily totals including today | Combined time across those seven days |

The list ranks apps by focused time. A day before installation has no recorded history. The tracker cannot import earlier GNOME sessions.

### What gets saved
 There is no retroactive import.

- Requires a writable user copy of Caelestia 2.5 under `~/.config/quickshell/caelestia`, Quickshell, Qt's qmlcachegen and the Hyprland session. Supports the stock dashboard and the Orbit Phone strip. A shell-only installation can use the CLI.
- Only one app is credited at a time. Unfocused time on the unlocked desktop is grouped as Desktop. Tracking pauses on session lock and after five minutes of idle time, subject to idle inhibitors. The Orbit live-wallpaper integration also reports sleep and panel-off events.
- History lives in `~/.local/state/orbit-screen-time/usage.json`. Each local date has 24 hourly totals and a map of app identifiers prefixed with @. Values are milliseconds. The tracker saves every 30 seconds while active and when tracking pauses. Gaps longer than 90 seconds are skipped. It prunes older days on writes. No titles or URLs are collected.
- **Export usage history** writes the last saved totals to a new private JSON file. It can contain personal app names. Keep it outside a public checkout. Exports are manual and are not deleted by the tracker.
- Remove the module before replacing your shell files. Reload Caelestia after removal. History is preserved. To erase it, delete only the usage file after removal. Preserve the backup until removal succeeds.

### Command line

Run the compatibility check before installation. The second command reloads Caelestia if installation succeeds.

```bash
python3 screen_time.py --check
python3 screen_time.py && caelestia shell -rd
```

To export, choose a new filename outside the repository. Orbit refuses to overwrite an existing file.

```bash
python3 screen_time.py --export ~/orbit-usage.json
```

To remove tracking and reload the shell, run the following separately.

```bash
python3 screen_time.py --undo && caelestia shell -rd
```

## Live wallpaper

The wallpaper editor uses FFmpeg with libx264 to create a silent playback copy under `~/.local/state/orbit-settings/live/optimized/`. The video is centre-cropped up to 1920 × 1200. Orbit reuses a valid cached copy for an unchanged source. Keep the original accessible and allow extra disk space.

Compatible live-wallpaper hooks share a player between lock and desktop surfaces on each display. Automatic freeze uses the playback position after the unlock interval. The optional slowdown eases playback before the still image takes over. See the [dynamic wallpaper check](MODULES.md#advanced-cli) before changing existing hooks.

## Optional integrations for existing setups

These standalone helpers ship in the source tree. Read the matching script before use. They target particular existing modules and keep per-user backups. Run only the one you need. For example, check with `python3 integrations/orbit-bluetooth.py --check`, apply by omitting `--check`, or restore with `--undo`. Reload Caelestia after the Bluetooth patch. A mismatch means your files differ from the supported version. Keep changed files and review the backup before proceeding.

| Helper | Scope and prerequisites |
|---|---|
| orbit-bluetooth.py | BlueZ controls and pairing UI for compatible Caelestia Nexus pages. Requires PyGObject and BlueZ. |
| orbit-campus.py | Shared Wi-Fi pairing and scrcpy for an existing Orbit Phone dashboard, desktop widget and OnePlus launchers. Requires Android platform tools and a network permitting peer connections. Never share a pairing code. |
| orbit-hdr.py | Quick HDR control for a compatible Intel eDP-1 HDR panel with HyprMod and intel_backlight. Display changes can interrupt the picture. Use `--sdr` to return to SDR. |
| orbit-eco.py | Battery-aware refresh rates on a compatible Desktop Widget Control installation with Orbit idle hooks. Its optional local power measurement uses hardware-specific counters and shows active process names. |

## Verification

Run `python3 -m unittest discover -s tests` and `python3 install.py --check`. Tests use temporary files. Check pointer selection, drag destinations, overlay focus and gesture behaviour in a live session before relying on them. Device support depends on local hardware. Roll back desktop modules individually before running `python3 install.py --undo` to restore the previous application.
