# Orbit Studio · preview

Close the old Orbit window. For the single-file installer, run `/usr/bin/python3 Orbit-Installer.pyz --open` from the folder containing it. Use `--check` for a compatibility check or `--undo` to restore the previous app. Run as your regular desktop user.

If you downloaded the source archive instead, run these commands from the extracted orbit-settings directory.

```bash
/usr/bin/python3 install.py --check
/usr/bin/python3 install.py --open
```

The first command opens an offscreen window, reads your existing configuration and confirms that a no-change render matches the input. The second repeats the check, backs up the installed app and updates the per-user launcher. Installation does not select a preset or change the running shell. It leaves your desktop settings and CPU policy alone. Keep the installer for rollback.

## First run

1. **Studio → Compatibility** lists available tools and files. **All 306 settings** searches the native shell paths. Double-click a row, check the type and stage a change. Inherited means there is no explicit value. Favourite stars are saved locally. Complex arrays use JSON. For entry lists, drag to reorder and tick to enable.
2. **Review** shows local file differences, including any private data in adjacent lines. Do not post these without checking. **Discard** clears the draft. **Apply** writes configuration and creates a restore point. The 15-second preview supports visual JSON changes only and needs the app to remain running. A pending application restart or shell reload may be needed for some effects.
3. **Presets** offers Chandru’s setup. Choose sections manually. The bundled preset is optional. **Saved profiles** and **Export profile** handle a smaller set of explicit non-sensitive boolean, numeric and enum shell settings. Imported values merge into existing settings.
4. **Automatic profiles** can switch these exported profiles and still images by power source, time or monitor condition. They are off by default, run once per minute while Orbit is open, pause for dialogs or drafts and save changes automatically when conditions change. Select Paused before quitting to disable future runs.
5. **Snapshots** can compare, rename, pin, delete and restore complete settings or one file. Always review dependencies before restoring a single file. Device tools, widget IPC, wallpaper actions and external programs act independently of Apply.
6. **Hyprland** editors add a generated rule block at the end of hypr-user.lua. The editor covers its own rules. Remove individual entries and stage to undo them. Preserve the markers and keep manual Lua above the block. Review keyboard changes before applying.
7. **Widget controls** require the running Desktop Widget Control host. Applying a template position moves a selected matching widget immediately. The host may refuse occupied cells. **Phone & mirror** uses the installed GSConnect helper and lists already authorised ADB devices separately. Keep using the dashboard for initial USB setup.
8. **Video editor** exports a new silent copy with trim, centre crop and FPS controls using ffmpeg. Time-range preview uses mpv. The original file is retained. **Power monitor** samples battery flow every four seconds only while open.

## Desktop actions

These dialogs work independently of the main settings draft. Apply or discard pending edits before using them.

| Studio → Desktop | When changes appear | How to reverse them |
|---|---|---|
| [Workspace motion](DESKTOP.md#overview) | The next time the overview opens | Remove optional shortcuts and blur, then restore the previous overview in the same dialog. |
| [Screen time](DESKTOP.md#private-screen-time) | After installing the module and reloading Caelestia | Export any history you want to keep, choose **Remove dashboard tracking** and reload the shell. Removal keeps local history. |

In shell-only mode, Workspace motion still lists the five layouts. The shortcut and blur action requires the Lua configuration. For a compatible dashboard, use the [Screen Time commands](DESKTOP.md#command-line) from a full checkout.

## Rollback

Close Orbit. Run `/usr/bin/python3 install.py --undo` from this project. It restores the previous application files if they still match their installation hashes. Installer history is stored in ~/.local/state/orbit-settings/install-history. To undo desktop edits, use Orbit Backups before rolling the app back. The installer does not undo external device actions.

## What this preview covers

The 64 items in OPTIONS.md are a target list. This build does not complete every item. The planner's candidate list compares against the original dedicated pages. Studio now exposes their raw metadata separately. All 306 entries can be inspected. Native validation of every possible value, command, enum and plugin is not established. Keep working defaults when uncertain.

| Area | Included | Partial or pending |
|---|---|---|
| A | Diagnostics, local diff, visual trial, snapshots, profiles, favourites | Per-line exclusion, persistent automation while closed, structured profile migrations |
| B | Font and density controls, wallpaper browser, silent video export, contrast tool, native clock and GIF settings | Per-monitor playlists, full app theme sync and side-by-side palette designer |
| C | Drag-sort compatible dashboard tabs, existing card switches, native entry lists, service, media, notification and session properties | Freeform card resizing, calendar accounts, moving the shell edge, per-app quiet hours |
| D | App, workspace, keyboard, pointer and animation rule editors, display settings with timed confirmation, shared overlay scrolling controls, five icon overview styles and memory viewer | Freeform overview designer, monitor mirroring and VRR, selective memory clearing, new physics engine |
| E | Device settings, keyboard layouts, shortcut import and reference sheet, gesture rehearsal and accessibility presets | Raw multitouch recording, chord layers, per-app keymaps and complete button remapping |
| F | Local widget catalogue, optional Screen Time dashboard, grid editor, style and options, matching template positions, pause and resume | One-click complete layout migration, widget dependency installation and per-workspace rules |
| G | Battery flow and health, installed audio and network tools, paired phone actions, authorised mirroring, privacy presets | Charge-limit writes, full native routing, universal hotspot onboarding and per-app clipboard policy |
| H | Metadata editor, dependency report, optional module checks, local installer with rollback, RTL preview | Verified distribution packages, full translations, signed updates, and cross-distro certification |

The live Hyprland socket, widget host, phone, display switching and hardware actions require testing on the target session. Check [module requirements](MODULES.md) before enabling optional integrations.
