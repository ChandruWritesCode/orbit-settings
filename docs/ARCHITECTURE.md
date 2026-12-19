# How Orbit stores changes

[User guide](USAGE.md) · [Integration requirements](MODULES.md)

`orbit.py` detects the desktop layout, reads settings and builds the PyQt6 window. `studio.py` provides the advanced editors, profiles and device tools. The native property browser uses the bundled `docs/caelestia-2.5.json` catalogue. Its entries reflect one shell version. A listed property may have no effect on another version.

## Apply and recovery

The editor keeps an original copy and a draft. Review compares them. On Apply, the normal commit path validates changed JSON, checks applicable Lua and optional modules, and stops if files changed elsewhere. It snapshots the old contents before writing. Individual file replacements are atomic. A group of files can still be interrupted during a write.

For live Lua changes Orbit compares Hyprland errors before and after reloading. If an update fails, inspect the error and check the saved files before trying another edit. Keep hand-written Lua outside the generated blocks.

Snapshots are in `~/.local/state/orbit-settings/history/<timestamp>/`. The core filenames map to the following paths under `~/.config/`.

| Snapshot file | Destination |
|---|---|
| j | caelestia/shell.json |
| u | caelestia/hypr-user.lua |
| v | caelestia/hypr-vars.lua |
| g | hypr/hyprland/gestures.lua |

Shell-only snapshots contain the JSON file. Optional modules may add other entries. Prefer **Backups** for restoration. If the app cannot start, copy the damaged file somewhere private, compare it with the corresponding snapshot, then restore only the affected file. Follow the [validation steps](USAGE.md#backups-and-recovery).

## Separate state

`install.py` manages app files and the launcher separately from settings history. Its rollback checks both backup and installed file hashes. External actions such as opening a phone mirror or moving a widget through its host use independent tools. A settings snapshot cannot undo them.

Settings, snapshots and diffs may include local commands, paths or device information. Keep them out of public issue reports.
