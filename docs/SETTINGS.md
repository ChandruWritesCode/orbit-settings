# Control reference

336 fields across 22 pages in the review build. The original installation has 335 fields on 20 pages. The public build adds Studio, Presets and an explicit layout selector. Buttons and individual expanded keyboard combinations are counted separately from fields.

The last column uses stored values from the bundled preset. Percentage sliders store fractions, so 0.5 means 50%. Time units follow the field specification. App names are symbolic choices resolved locally. Local choice means the preset leaves that field alone. Availability depends on the configuration.

See [Usage](USAGE.md) for immediate actions, [the preset](PRESET.md) for opt-in sections and [the shell inventory](SHELL.md) for the native property map.

## Studio

Advanced settings, profiles, widgets and device tools.

See [Studio](STUDIO.md).

## Presets

Choose which parts of a desktop setup to try.

See [preset workflow](PRESET.md).

## Appearance

Window shape, glass and shell colours.

| Group | Control | Field | Input | Preset |
|---|---|---|---|---|
| Window style | Corner radius | `windowRounding` | 0 … 36 px · step 1 | 16 |
| Window style | Corner smoothness | `windowRoundingPower` | 1 … 5  · step 0.1 | 2.6 |
| Window style | Window opacity | `windowOpacity` | 65 … 100% · step 1% | 0.96 |
| Window style | Border width | `windowBorderSize` | 0 … 6 px · step 1 | 1 |
| Window style | Window shadows | `shadowEnabled` | On / off | Off |
| Window style | Shadow spread | `shadowRange` | 0 … 40 px · step 1 | 0 |
| Window style | Active border · Choose a fixed colour or follow the palette | `activeWindowBorderColour` | Border colour | Palette |
| Window style | Inactive border | `inactiveWindowBorderColour` | Border colour | Palette |
| Window style | Dim unfocused windows | `decoration.dim_inactive` | On / off | On |
| Window style | Dimming strength | `decoration.dim_strength` | 0 … 100% · step 5% | 0.5 |
| Glass and shell | Translucent panels | `j.appearance.transparency.enabled` | On / off | On |
| Glass and shell | Panel opacity | `j.appearance.transparency.base` | 35 … 100% · step 1% | 0.76 |
| Glass and shell | Layer opacity | `j.appearance.transparency.layers` | 25 … 100% · step 1% | 0.62 |
| Glass and shell | Background blur | `blurEnabled` | On / off | On |
| Glass and shell | Blur radius on AC | `blurSize` | 1 … 16 px · step 1 | 7 |
| Glass and shell | Blur passes on AC | `blurPasses` | 1 … 4  · step 1 | 2 |
| Glass and shell | Blur pop-ups | `blurPopups` | On / off | On |
| Glass and shell | Shell text scale | `j.appearance.font.scale` | 80 … 150% · step 5% | 1 |
| Glass and shell | Shell corner scale | `j.appearance.rounding.scale` | 0 … 200% · step 5% | 1 |

## Images & GIFs

Choose shell assets and preview them as animated or still images.

| Group | Control | Field | Input | Preset |
|---|---|---|---|---|
| Animated GIFs | Power / session menu · Animated GIF • beside the power buttons | `j.paths.sessionGif` | Local image | Local choice |
| Animated GIFs | Dashboard music player · Animated GIF • playback in the shell reacts to music | `j.paths.mediaGif` | Local image | Local choice |
| Still images | Empty notification panel · Still image • GIFs display the first frame only | `j.paths.noNotifsPic` | Local image | Local choice |
| Still images | Empty lock-screen notifications · Still image • GIFs display the first frame only | `j.paths.lockNoNotifsPic` | Local image | Local choice |

## Live wallpaper

Loop on lock and settle into a still after unlocking.

| Group | Control | Field | Input | Preset |
|---|---|---|---|---|
| Wallpaper | Dynamic wallpaper | `live.enabled` | On / off | On |
| Wallpaper | Video | `live.video` | Local video | Local choice |
| Playback | Play after unlock | `live.seconds` | 0 … 15 s · step 1 | 4 |
| Playback | Freeze on the last frame · Resume from here the next time you lock | `live.automatic` | On / off | On |
| Playback | Fade into frozen frame · After playback, ease into the still. Set 0 for an instant stop. | `live.freezeFade` | 0 … 5000 ms · step 50 | 0 |
| Playback | Fixed still frame · Position along the video | `live.frame` | 0 … 100 % · step 1 | 34 |
| Playback | Fade to still | `live.fade` | 0 … 2500 ms · step 10 | 650 |
| Playback | Playback speed | `live.speed` | 0.25 … 2 × · step 0.05 | 1 |
| Playback | Lock screen blur | `live.blur` | 0 … 100% · step 1% | 0.1 |
| On battery | Use still images only · Disable playback when unplugged | `live.saver` | On / off | Off |
| On battery | Separate battery video · Leave empty to use the main video | `live.battery` | Local video | Local choice |
| On battery | Battery still frame · Applies to the separate video | `live.batteryFrame` | 0 … 100 % · step 1 | 40 |

## Wallpaper colours

Material You colours from the finished wallpaper.

| Group | Control | Field | Input | Preset |
|---|---|---|---|---|
| Sampling | Match desktop to wallpaper · Switch off to bring back your saved themes | `tint.enabled` | On / off | On |
| Sampling | Update on each new still · Turn off to keep the palette until you apply edits or resample | `tint.automatic` | On / off | On |
| Sampling | Choose colour by | `tint.method` | balanced = Balanced, dominant = Most common, vivid = Most vivid, secondary = Second hue, fixed = Custom colour | vivid |
| Sampling | Sample area | `tint.region` | full = Whole wallpaper, center = Centre, top = Top half, bottom = Bottom half, left = Left half, right = Right half | bottom |
| Sampling | Ignore dark pixels below · For balanced, vivid and second hue | `tint.floor` | 0 … 70 % · step 1 | 10 |
| Sampling | Ignore small colour changes · Avoid flicker between similar stills | `tint.stable` | 0 … 40 % · step 1 | 8 |
| Sampling | For neutral images | `tint.neutral` | fallback = Use custom colour, grey = Greyscale | fallback |
| Sampling | Custom colour | `tint.fallback` | Accent colour | #7cc9b4 |
| Material You | Palette style | `tint.variant` | tonalspot = Tonal spot, vibrant = Vibrant, expressive = Expressive, fidelity = Fidelity, content = Content, neutral = Neutral, rainbow = Rainbow, fruitsalad = Fruit salad, monochrome = Monochrome | vibrant |
| Material You | Appearance | `tint.mode` | follow = Follow Caelestia, dark = Dark, light = Light | dark |
| Material You | Black surfaces in dark mode | `tint.oled` | On / off | On |
| Material You | Colour intensity | `tint.chroma` | 0 … 200% · step 1% | 1 |
| Material You | Hue shift | `tint.hue` | -180 … 180 ° · step 1 | 0 |
| Material You | Extra contrast | `tint.contrast` | 0 … 100% · step 1% | 0.15 |
| Desktop elements | Caelestia shell · Bar, launcher, dashboard, notifications, quick controls and lock screen | `tint.shell` | On / off | On |
| Desktop elements | Workspace overview | `tint.overview` | On / off | On |
| Desktop elements | Focused window border | `tint.borders` | On / off | On |
| Desktop elements | Border opacity | `tint.borderOpacity` | 0 … 100% · step 1% | 0.9 |
| Desktop elements | Orbit Settings accents | `tint.orbit` | On / off | On |
| Desktop widgets | Widget colours | `tint.widgets` | full = Cards and accents, accent = Accents only, off = Keep widget theme | full |
| Desktop widgets | Accent tone | `tint.widgetAccent` | primary = Primary, secondary = Secondary, tertiary = Tertiary | secondary |
| Desktop widgets | Widget colour transition | `tint.duration` | 0 … 2000 ms · step 10 | 350 |

## Windows

Scrolling columns and workspace spacing.

| Group | Control | Field | Input | Preset |
|---|---|---|---|---|
| Scrolling layout | Layout · Use scrolling to arrange columns side by side | `general.layout` | dwindle, master, scrolling | scrolling |
| Scrolling layout | Column width · Minimum 50% of the available area | `column_width` | 50 … 100% · step 5% | 0.5 |
| Scrolling layout | Expand a single window | `fullscreen_on_one_column` | On / off | Off |
| Scrolling layout | New windows appear on | `direction` | right, left | right |
| Scrolling layout | Bring focused column into view | `focus_fit_method` | 1 = Fit, 0 = Center, 2 = Clamped center | 0 |
| Scrolling layout | Wrap at the last column | `wrap_focus` | On / off | On |
| Scrolling layout | Wrap when reordering | `wrap_swapcol` | On / off | Off |
| Scrolling layout | Snap after swiping · Native swipe mode only | `move_snap_to_grid` | On / off | Off |
| Scrolling layout | Move pointer with columns · Native swipe mode only | `move_snap_cursor` | On / off | Off |
| Scrolling layout | Focus behaviour | `follow_mouse` | 0 = Click to focus, 1 = Follow pointer, 2 = Loose follow, 3 = Strict click | 1 |
| Scrolling layout | Focus apps requesting attention | `misc.focus_on_activate` | On / off | On |
| Scrolling layout | Snap floating windows | `general.snap.enabled` | On / off | Off |
| Space between windows | Inner gaps | `windowGapsIn` | 0 … 40 px · step 1 | 0 |
| Space between windows | Outer gaps | `windowGapsOut` | 0 … 40 px · step 1 | 0 |
| Space between windows | Single window | `singleWindowGapsOut` | 0 … 40 px · step 1 | 5 |
| Space between windows | Workspace gaps | `workspaceGaps` | 0 … 40 px · step 1 | 8 |
| Window memory | Restore each app’s last window layout · Remembers split widths, maximized windows and floating size and position | `remember` | On / off | On |
| Window memory | Wait before restoring a window | `rememberWait` | 10 … 500 ms · step 5 | 10 |
| Super + drag | Left drag to move | `moveGrab` | On / off | On |
| Super + drag | Right drag to resize | `sizeGrab` | On / off | On |
| Super + drag | Resize from the window border | `resize_on_border` | On / off | Off |

## Scrolling

Three-finger window scrolling and Super + mouse wheel.

| Group | Control | Field | Input | Preset |
|---|---|---|---|---|
| Follow your fingers | Snap strength on release · At 50%, snap within half the usual distance. Set 0% for free movement. | `snapStrength` | 0 … 100% · step 1% | 0.83 |
| Follow your fingers | Swipe sensitivity | `scrollGain` | 0.2 … 4 × · step 0.01 | 1.28 |
| Follow your fingers | Drag smoothing · Lower values follow your fingers more closely | `dragEase` | 0.05 … 1.5 ds · step 0.01 | 0.05 |
| Follow your fingers | Use the same controls on the special workspace · Applies to the overlay opened with Super + S | `specialScroll` | On / off | Off |
| Desktop reveal at either end | Stop at 25% desktop · Snap targets for swipes and wheel steps | `stop25` | On / off | On |
| Desktop reveal at either end | Stop at 50% desktop | `stop50` | On / off | On |
| Desktop reveal at either end | Stop at 100% desktop | `stop100` | On / off | On |
| Mouse wheel | Super + wheel down | `wheelDown` | On / off | On |
| Mouse wheel | Super + wheel up | `wheelUp` | On / off | On |

## Workspaces

Four-finger switching and the Material You overview.

| Group | Control | Field | Input | Preset |
|---|---|---|---|---|
| Workspace swipe | Reverse swipe direction | `gestures.workspace_swipe_invert` | On / off | On |
| Workspace swipe | Swipe distance · Lower values switch desktops sooner | `workspace_swipe_distance` | 100 … 1100 px · step 10 | 1100 |
| Workspace swipe | Cancel threshold | `workspace_swipe_cancel_ratio` | 0 … 90% · step 5% | 0.2 |
| Workspace swipe | Create new workspaces | `workspace_swipe_create_new` | On / off | On |
| Workspace zoom | Zoom out · How much the previews shrink halfway through a swipe | `zoomDepth` | 50 … 72% · step 1% | 0.5 |
| Workspace zoom | Swipe smoothing | `zoomFollow` | 5 … 90 ms · step 1 | 31 |
| Workspace zoom | Release duration · Minimum before the speed adjustment | `zoomBase` | 50 … 300 ms · step 5 | 130 |
| Workspace zoom | Extra time for long transitions | `zoomExtra` | 0 … 400 ms · step 5 | 210 |
| Workspace zoom | Keep zoom between fast swipes | `zoomChain` | 0 … 100% · step 1% | 1 |
| Workspace overview | Visible rows · Limited by the available height | `overviewRows` | 1 … 5  · step 1 | 5 |
| Workspace overview | Wallpaper opacity · When translucent panels are enabled | `overviewWall` | 0 … 100% · step 1% | 0.51 |
| Workspace overview | Extra entry time | `overviewDelay` | 0 … 400 ms · step 5 | 0 |
| Workspace overview | Wheel threshold · For both rows and window cards | `overviewScroll` | 15 … 240  · step 5 | 75 |
| Workspace overview | Drag to next row after | `overviewEdge` | 120 … 1200 ms · step 10 | 380 |

## Touchpad

Independent pointer and scroll speeds.

| Group | Control | Field | Input | Preset |
|---|---|---|---|---|
| Pointing | Pointer sensitivity | `sensitivity` | -1 … 1  · step 0.05 | 0.8 |
| Pointing | Acceleration | `accel_profile` | adaptive, flat | adaptive |
| Pointing | Two-finger scroll speed | `touchpadScrollFactor` | 0.1 … 2.5 × · step 0.05 | 1.57 |
| Pointing | Natural scrolling | `natural_scroll` | On / off | On |
| Pointing | Disable while typing · Helps prevent accidental palm input | `touchpadDisableTyping` | On / off | On |
| Taps and clicks | Tap to click | `tap_to_click` | On / off | On |
| Taps and clicks | Tap and drag | `input.touchpad.tap_and_drag` | On / off | On |
| Taps and clicks | Click with two fingers for right click | `input.touchpad.clickfinger_behavior` | On / off | On |
| Taps and clicks | Emulate middle button | `input.touchpad.middle_button_emulation` | On / off | Off |

## Gestures

Assign actions to three- and four-finger swipes.

| Group | Control | Field | Input | Preset |
|---|---|---|---|---|
| 3 fingers | Swipe sideways | `gesture3horizontal` | Follow fingers, Disabled, Scroll windows, Switch workspaces, All panels, Dashboard, App launcher, Notifications, Quick controls, Settings, Special workspace, Fullscreen, Open overview, Close overview | Follow fingers |
| 3 fingers | Swipe up | `gesture3up` | All panels, Dashboard, App launcher, Notifications, Quick controls, Settings, Special workspace, Fullscreen, Open overview, Close overview, Disabled | Open overview |
| 3 fingers | Swipe down | `gesture3down` | All panels, Dashboard, App launcher, Notifications, Quick controls, Settings, Special workspace, Fullscreen, Open overview, Close overview, Disabled | Close overview |
| 4 fingers | Swipe sideways | `gesture4horizontal` | Workspace zoom, Disabled, Scroll windows, Switch workspaces, All panels, Dashboard, App launcher, Notifications, Quick controls, Settings, Special workspace, Fullscreen, Open overview, Close overview | Workspace zoom |
| 4 fingers | Swipe up | `gesture4up` | All panels, Dashboard, App launcher, Notifications, Quick controls, Settings, Special workspace, Fullscreen, Open overview, Close overview, Disabled | Notifications |
| 4 fingers | Swipe down | `gesture4down` | All panels, Dashboard, App launcher, Notifications, Quick controls, Settings, Special workspace, Fullscreen, Open overview, Close overview, Disabled | Notifications |
| Workspace swipe | Flick speed threshold · Native swipe mode only | `workspace_swipe_min_speed_to_force` | 0 … 40  · step 1 | 10 |
| Workspace swipe | Lock direction · Native swipe mode only | `workspace_swipe_direction_lock` | On / off | Off |

## Mouse & keys

External pointer and typing behaviour.

| Group | Control | Field | Input | Preset |
|---|---|---|---|---|
| Mouse | Pointer sensitivity · The touchpad keeps its device override | `input.sensitivity` | -1 … 1  · step 0.05 | 0 |
| Mouse | Acceleration | `input.accel_profile` | adaptive, flat | adaptive |
| Mouse | Wheel speed | `input.scroll_factor` | 0.1 … 3 × · step 0.1 | 1 |
| Mouse | Reverse wheel direction | `input.natural_scroll` | On / off | Off |
| Mouse | Swap mouse buttons | `input.left_handed` | On / off | Off |
| Cursor | Cursor size at login | `cursorSize` | 16 … 64 px · step 4 | 24 |
| Cursor | Hide when typing | `cursor.hide_on_key_press` | On / off | Off |
| Cursor | Hide after inactivity · Zero keeps the cursor visible | `cursor.inactive_timeout` | 0 … 30 s · step 1 | 0 |
| Cursor | Prevent automatic cursor jumps | `cursor.no_warps` | On / off | Off |
| Keyboard | Key repeat delay | `input.repeat_delay` | 150 … 900 ms · step 10 | 250 |
| Keyboard | Key repeat rate | `input.repeat_rate` | 5 … 65 /s · step 1 | 35 |
| Keyboard | Num Lock on startup | `input.numlock_by_default` | On / off | Off |

## Shortcuts

Find a shortcut by key or action, or add your own.

| Group | Control | Field | Input | Preset |
|---|---|---|---|---|
| Apps & shell | Terminal | `kbTerminal` | Key combination | SUPER + T |
| Apps & shell | Browser | `kbBrowser` | Key combination | SUPER + W |
| Apps & shell | Editor | `kbEditor` | Key combination | SUPER + C |
| Apps & shell | File manager | `kbFileExplorer` | Key combination | SUPER + E |
| Apps & shell | Audio controls | `kbAudioSettings` | Key combination | CTRL + ALT + V |
| Apps & shell | All panels | `kbShowPanels` | Key combination | SUPER + K |
| Apps & shell | Sidebar | `kbShowSidebar` | Key combination | SUPER + N |
| Apps & shell | Clipboard history | `kbClipboard` | Key combination | SUPER + V |
| Capture & media | Freeze screenshot | `kbScreenshotFreeze` | Key combination | SUPER + SHIFT + S |
| Capture & media | Region screenshot | `kbScreenshotRegion` | Key combination | SUPER + SHIFT + ALT + S |
| Capture & media | Screen recording | `kbRecord` | Key combination | CTRL + ALT + R |
| Apps & shell | Emoji picker | `kbEmoji` | Key combination | SUPER + Period |
| Capture & media | Colour picker | `kbColorPicker` | Key combination | SUPER + SHIFT + C |
| Workspaces | System monitor workspace | `kbSystemMonitorWs` | Key combination | CTRL + SHIFT + Escape |
| Workspaces | Special workspace | `kbSpecialWs` | Key combination | SUPER + S |
| Windows & scrolling | Close window | `kbCloseWindow` | Key combination | SUPER + Q |
| Windows & scrolling | Maximize | `kbWindowBorderedFullscreen` | Key combination | SUPER + F |
| Windows & scrolling | Fullscreen | `kbWindowFullscreen` | Key combination | SUPER + ALT + F |
| Windows & scrolling | Toggle floating | `kbToggleWindowFloating` | Key combination | SUPER + ALT + Space |
| Windows & scrolling | First window | `bind.first` | Key combination | SUPER + Home |
| Windows & scrolling | Last window | `bind.last` | Key combination | SUPER + End |
| Windows & scrolling | Restore a 50% split | `bind.split` | Key combination | SUPER + Backslash |
| Apps & shell | GSConnect | `bind.phone` | Key combination | SUPER + G |
| Apps & shell | Android Studio | `bind.studio` | Key combination | SUPER + A |
| Apps & shell | Foot terminal | `bind.foot` | Key combination | SUPER + Return |
| Apps & shell | Caelestia settings | `bind.nexus` | Key combination | SUPER + I |
| Your shortcuts | Custom shortcuts | `customShortcuts` | Shortcut editor | Local choice |
| Apps & shell | App launcher | `kbLauncher` | Key combination | SUPER + SUPER_L |
| Apps & shell | Clear notifications | `kbClearNotifs` | Key combination | CTRL + ALT + C |
| Apps & shell | Delete clipboard entries | `kbClipboardDel` | Key combination | SUPER + ALT + V |
| Apps & shell | Type the latest clipboard entry | `kbClipboardPasteLatest` | Key combination | CTRL + SHIFT + ALT + V |
| Windows & scrolling | Pin window | `kbPinWindow` | Key combination | SUPER + P |
| Windows & scrolling | Picture in picture | `kbWindowPip` | Key combination | SUPER + ALT + Backslash |
| Windows & scrolling | Centre window | `kbCenterWindow` | Key combination | CTRL + SUPER + Backslash |
| Windows & scrolling | Resize and centre window | `kbNormalizeWindow` | Key combination | Unassigned |
| Windows & scrolling | Next window | `kbWindowCycleNext` | Key combination | ALT + TAB |
| Windows & scrolling | Previous window | `kbWindowCyclePrev` | Key combination | SHIFT + ALT + TAB |
| Windows & scrolling | Toggle window group | `kbToggleGroup` | Key combination | SUPER + Comma |
| Windows & scrolling | Remove window from group | `kbUngroup` | Key combination | SUPER + U |
| Windows & scrolling | Lock active group | `kbGroupLockActive` | Key combination | SUPER + SHIFT + Comma |
| Windows & scrolling | Next window in group | `kbWindowGroupCycleNext` | Key combination | CTRL + ALT + TAB |
| Windows & scrolling | Previous window in group | `kbWindowGroupCyclePrev` | Key combination | CTRL + SHIFT + ALT + TAB |
| Workspaces | Switch to workspace | `kbGoToWs` | Key combination | SUPER |
| Workspaces | Move window to workspace | `kbMoveWinToWs` | Key combination | SUPER + ALT |
| Workspaces | Move window without switching | `kbMoveWinToWsSilent` | Key combination | SUPER + SHIFT |
| Workspaces | Switch to workspace group | `kbGoToWsGroup` | Key combination | CTRL + SUPER |
| Workspaces | Move window to workspace group | `kbMoveWinToWsGroup` | Key combination | CTRL + SUPER + ALT |
| Workspaces | Previous workspace | `kbPrevWs` | Key combination | CTRL + SUPER + Left, SUPER + Page_Up |
| Workspaces | Next workspace | `kbNextWs` | Key combination | CTRL + SUPER + Right, SUPER + Page_Down |
| Workspaces | Previous workspace group | `kbPrevWsGroup` | Key combination | CTRL + SUPER + mouse_up |
| Workspaces | Next workspace group | `kbNextWsGroup` | Key combination | CTRL + SUPER + mouse_down |
| Workspaces | Move to next workspace | `kbMoveWinToWsNext` | Key combination | SUPER + ALT + mouse_down, SUPER + ALT + Page_Down, CTRL + SUPER + SHIFT + Right |
| Workspaces | Move to previous workspace | `kbMoveWinToWsPrev` | Key combination | SUPER + ALT + mouse_up, SUPER + ALT + Page_Up, CTRL + SUPER + SHIFT + Left |
| Workspaces | Move into special workspace | `kbMoveWinToWsSpecial` | Key combination | SUPER + ALT + S, CTRL + SUPER + SHIFT + Up |
| Workspaces | Move out of special workspace | `kbMoveWinFromWsSpecial` | Key combination | CTRL + SUPER + SHIFT + Down |
| Workspaces | Music workspace | `kbMusicWs` | Key combination | SUPER + M |
| Workspaces | Communication workspace | `kbCommunicationWs` | Key combination | SUPER + D |
| Workspaces | Tasks workspace | `kbTodoWs` | Key combination | SUPER + R |
| Capture & media | Screenshot | `kbScreenshot` | Key combination | Print |
| Capture & media | Record with audio | `kbRecordSound` | Key combination | SUPER + ALT + R |
| Capture & media | Record a region | `kbRecordRegion` | Key combination | SUPER + SHIFT + ALT + R |
| Capture & media | Play or pause | `kbMediaToggle` | Key combination | CTRL + SUPER + Space |
| Capture & media | Next track | `kbMediaNext` | Key combination | CTRL + SUPER + Equal |
| Capture & media | Previous track | `kbMediaPrev` | Key combination | CTRL + SUPER + Minus |
| Capture & media | Stop playback | `kbMediaStop` | Key combination | CTRL + SUPER + Backspace |
| Capture & media | Mute speakers | `kbVolumeMute` | Key combination | SUPER + SHIFT + M |
| Session | Session menu | `kbSession` | Key combination | CTRL + ALT + Delete |
| Session | Lock screen | `kbLock` | Key combination | SUPER + L |
| Session | Restart shell and lock | `kbRestoreLock` | Key combination | SUPER + ALT + L |
| Session | Sleep | `kbSleep` | Key combination | SUPER + SHIFT + L |

## Motion

Transitions on AC and battery power.

| Group | Control | Field | Input | Preset |
|---|---|---|---|---|
| Transitions | Enable animations | `animations.enabled` | On / off | On |
| Transitions | Window transitions · While plugged in | `duration` | 1 … 10 ds · step 0.5 | 3 |
| Transitions | Window easing | `curve` | standard, emphasizedDecel, emphasizedAccel, specialWorkSwitch, orbitFinger | specialWorkSwitch |
| Transitions | Animate manual resize | `misc.animate_manual_resizes` | On / off | On |
| Transitions | Animate window dragging | `misc.animate_mouse_windowdragging` | On / off | On |
| On battery | Transition duration | `batduration` | 1 … 10 ds · step 0.5 | 2 |
| On battery | Blur radius | `batblur` | 1 … 10 px · step 1 | 3 |
| On battery | Blur passes | `batpasses` | 1 … 3  · step 1 | 1 |
| On battery | Show shadows on battery | `batshadow` | On / off | Off |

## Panels

Bar, workspace indicators and desktop widgets.

| Group | Control | Field | Input | Preset |
|---|---|---|---|---|
| Bar and clock | Always show bar | `j.bar.persistent` | On / off | Off |
| Bar and clock | Reveal on hover | `j.bar.showOnHover` | On / off | On |
| Bar and clock | Compact window title | `j.bar.activeWindow.compact` | On / off | Off |
| Bar and clock | Title on hover | `j.bar.activeWindow.showOnHover` | On / off | On |
| Bar and clock | Show seconds | `j.bar.clock.showSeconds` | On / off | On |
| Bar and clock | Show date | `j.bar.clock.showDate` | On / off | On |
| Bar and clock | Clock background | `j.bar.clock.background` | On / off | On |
| Bar and clock | Compact tray | `j.bar.tray.compact` | On / off | On |
| Bar and clock | Tint tray icons | `j.bar.tray.recolour` | On / off | On |
| Bar and clock | Tray background | `j.bar.tray.background` | On / off | On |
| Workspaces | Highlight occupied workspaces | `j.bar.workspaces.occupiedBg` | On / off | On |
| Workspaces | Show app icons | `j.bar.workspaces.showWindows` | On / off | On |
| Workspaces | Show empty workspaces | `j.bar.workspaces.showUnoccupied` | On / off | On |
| Workspaces | Active indicator trail | `j.bar.workspaces.activeTrail` | On / off | On |
| Workspaces | Workspace count | `j.bar.workspaces.shown` | 1 … 12  · step 1 | 5 |
| Status icons | Network | `icon.network` | On / off | On |
| Status icons | Bluetooth | `icon.bluetooth` | On / off | On |
| Status icons | Lock status | `icon.lockStatus` | On / off | On |
| Status icons | Audio | `icon.audio` | On / off | On |
| Status icons | Microphone | `icon.microphone` | On / off | On |
| Status icons | Battery | `icon.battery` | On / off | On |
| Frame | Desktop frame width | `j.border.thickness` | 0 … 30 px · step 1 | 0 |
| Frame | Desktop frame radius | `j.border.rounding` | 0 … 60 px · step 1 | 25 |
| Dashboard | Show wallpaper | `j.background.wallpaperEnabled` | On / off | On |
| Dashboard | Desktop visualiser | `j.background.visualiser.enabled` | On / off | On |
| Edges | Left taskbar hover delay · Wait before revealing the side bar | `barDelay` | 0 … 1500 ms · step 10 | 350 |
| Edges | Scroll on the bar to switch workspaces | `j.bar.scrollActions.workspaces` | On / off | On |
| Edges | Taskbar drag threshold | `j.bar.dragThreshold` | 0 … 250 px · step 1 | 0 |
| Edges | Sidebar drag threshold | `j.sidebar.dragThreshold` | 0 … 250 px · step 1 | 200 |

## Dashboard

Cards, details and layout for each dashboard tab.

| Group | Control | Field | Input | Preset |
|---|---|---|---|---|
| Tabs and weather | Dashboard | `j.dashboard.enabled` | On / off | On |
| Tabs and weather | Open on hover | `j.dashboard.showOnHover` | On / off | On |
| Tabs and weather | Media tab | `j.dashboard.showMedia` | On / off | On |
| Tabs and weather | Performance tab | `j.dashboard.showPerformance` | On / off | On |
| Tabs and weather | Weather tab | `j.dashboard.showWeather` | On / off | On |
| Tabs and weather | Clock seconds | `j.dashboard.showClockSeconds` | On / off | On |
| Tabs and weather | Weather location · City name or blank for automatic | `j.services.weatherLocation` | Text | Local choice |
| Tabs and weather | Dashboard drag threshold | `j.dashboard.dragThreshold` | 0 … 250 px · step 1 | 20 |
| Dashboard cards | Profile | `card.profile` | On / off | On |
| Dashboard cards | Weather summary | `card.weatherTile` | On / off | On |
| Dashboard cards | Clock | `card.clock` | On / off | On |
| Dashboard cards | Calendar | `card.calendar` | On / off | On |
| Dashboard cards | Resource rings | `card.resources` | On / off | On |
| Dashboard cards | Mini player | `card.mini` | On / off | On |
| Dashboard cards | Mirror the card layout | `card.flipDash` | On / off | Off |
| Media | Cover art | `card.art` | On / off | On |
| Media | Audio visualiser | `card.spectrum` | On / off | On |
| Media | Animated background | `card.shapes` | On / off | On |
| Media | Artist name | `card.artist` | On / off | On |
| Media | Album title | `card.album` | On / off | On |
| Media | Lyrics and player selector | `card.lyrics` | On / off | On |
| Media | Cover on the right | `card.flipMedia` | On / off | Off |
| Performance details | Processor and GPU names | `card.modelName` | On / off | On |
| Performance details | Temperature and gauge | `card.thermal` | On / off | On |
| Performance details | Network graph | `card.graph` | On / off | On |
| Performance details | Network session totals | `card.totals` | On / off | On |
| Performance details | Battery time and status | `card.estimate` | On / off | On |
| Performance details | Battery on the left | `card.leftBattery` | On / off | Off |
| Performance details | Reverse storage, network and memory | `card.reverseCards` | On / off | Off |
| Weather | Sunrise and sunset | `card.sun` | On / off | On |
| Weather | Current conditions | `card.current` | On / off | On |
| Weather | Humidity | `card.humidity` | On / off | On |
| Weather | Feels like | `card.feels` | On / off | On |
| Weather | Wind speed | `card.wind` | On / off | On |
| Weather | Daily forecast | `card.forecast` | On / off | On |

## Widgets

Desktop Widget Control • layout, motion and power use.

| Group | Control | Field | Input | Preset |
|---|---|---|---|---|
| Cascade after workspace zoom | Delay after landing | `cascadeWait` | 0 … 500 ms · step 5 | 50 |
| Cascade after workspace zoom | Animation duration · Set both times to zero for instant entry | `cascadeLength` | 0 … 1600 ms · step 10 | 600 |
| Cascade after workspace zoom | Row stagger · In a 600 ms animation. Scales with duration. | `cascadeSpacing` | 0 … 110  · step 1 | 55 |
| Cascade after workspace zoom | Rise distance | `cascadeRise` | 0 … 100 px · step 1 | 46 |
| Cascade after workspace zoom | Scale change | `cascadeScale` | 0 … 35% · step 1% | 0.1 |
| Cascade after workspace zoom | Spring bounce | `cascadeBounce` | 0 … 4 × · step 0.01 | 2.18 |
| Battery saver and refresh | Sleep when covered after · Widgets wake immediately when uncovered | `widgetSleep` | 50 … 3000 ms · step 10 | 400 |
| Battery saver and refresh | Wait for windows to settle | `widgetBounds` | 50 … 1200 ms · step 10 | 280 |
| Battery saver and refresh | Battery and wattage refresh · Only while visible and unlocked | `watts` | 1000 … 60000 ms · step 1000 | 4000 |
| Battery saver and refresh | Low battery warning colour | `batteryLow` | 0 … 50% · step 1% | 0.15 |
| Battery saver and refresh | Codex usage refresh · The widget’s refresh button still works immediately | `usageTime` | 30000 … 900000 ms · step 1000 | 60000 |
| Battery saver and refresh | CPU minimum refresh interval | `limit.cpu` | 500 … 15000 ms · step 100 | 500 |
| Battery saver and refresh | Memory minimum refresh interval | `limit.mem` | 500 … 15000 ms · step 100 | 500 |
| Battery saver and refresh | Network minimum refresh interval | `limit.net` | 500 … 15000 ms · step 100 | 500 |

## Phone

GSConnect and scrcpy.

| Group | Control | Field | Input | Preset |
|---|---|---|---|---|
| Start at login | Start GSConnect | `phone` | On / off | Local choice |
| Dashboard | Show Phone tab | `card.phoneTab` | On / off | On |
| Dashboard | Show quick controls on dashboard | `card.phoneStrip` | On / off | On |
| Dashboard | Phone tab position · Counts all tabs, including hidden ones | `phonePosition` | 1 … 5  · step 1 | 3 |
| Next screen mirror | Quality | `mirror.quality` | 0 = Native, 1 = 1280 px · 45 fps, 2 = 960 px · 30 fps | 0 |
| Next screen mirror | Forward phone audio | `mirror.audio` | On / off | Off |
| Next screen mirror | Turn off phone screen | `mirror.dark` | On / off | Off |

## Launcher

Search, notifications and on-screen controls.

| Group | Control | Field | Input | Preset |
|---|---|---|---|---|
| Launcher | Open on hover | `j.launcher.showOnHover` | On / off | Off |
| Launcher | Vim navigation | `j.launcher.vimKeybinds` | On / off | Off |
| Launcher | Fuzzy app search | `j.launcher.useFuzzy.apps` | On / off | On |
| Launcher | Fuzzy wallpaper search | `j.launcher.useFuzzy.wallpapers` | On / off | On |
| Launcher | Fuzzy action search | `j.launcher.useFuzzy.actions` | On / off | On |
| Launcher | Visible results | `j.launcher.maxShown` | 3 … 14  · step 1 | 7 |
| Notifications and quick controls | Notification timeout | `j.notifs.defaultExpireTimeout` | 1000 … 30000 ms · step 500 | 5000 |
| Notifications and quick controls | Indicator timeout | `j.osd.hideDelay` | 500 … 6000 ms · step 100 | 2000 |
| Notifications and quick controls | Visible toasts | `j.utilities.maxToasts` | 1 … 8  · step 1 | 6 |
| Notifications and quick controls | Spectrum bars | `j.services.visualiserBars` | 10 … 100  · step 1 | 62 |
| Notifications and quick controls | Notification sidebar | `j.sidebar.enabled` | On / off | On |
| Notifications and quick controls | Reveal on hover | `j.sidebar.showOnHover` | On / off | Off |
| Notifications and quick controls | Dismiss automatically | `j.notifs.expire` | On / off | On |
| Notifications and quick controls | Open expanded | `j.notifs.openExpanded` | On / off | Off |
| Notifications and quick controls | Activate on click | `j.notifs.actionOnClick` | On / off | Off |
| Notifications and quick controls | On-screen indicators | `j.osd.enabled` | On / off | On |
| Notifications and quick controls | Brightness indicator | `j.osd.enableBrightness` | On / off | On |
| Notifications and quick controls | Microphone indicator | `j.osd.enableMicrophone` | On / off | Off |
| Notifications and quick controls | Volume step | `j.services.audioIncrement` | 1 … 20% · step 1% | 0.1 |
| Notifications and quick controls | Brightness step | `j.services.brightnessIncrement` | 1 … 20% · step 1% | 0.1 |

## Display & power

Built-in display, TLP and idle behaviour.

| Group | Control | Field | Input | Preset |
|---|---|---|---|---|
| Display | Variable frame scheduling · Avoid unnecessary frames while idle | `debug.vfr` | On / off | On |
| Display | Match colours to wallpaper | `j.services.smartScheme` | On / off | On |
| Automatic lock | Lock after | `idle.lock` | 60 … 3600 min · step 60 | 300 |
| Automatic lock | Turn screen off after | `idle.dpms off` | 60 … 3600 min · step 60 | 420 |
| Automatic lock | Lock before sleep | `j.general.idle.lockBeforeSleep` | On / off | On |
| Automatic lock | Pause timers during media | `j.general.idle.inhibitWhenAudio` | On / off | Off |
| Automatic lock | Pause timers while plugged in | `j.general.idle.inhibitWhenCharging` | On / off | Off |
| Lock screen | Hide notifications | `j.lock.hideNotifs` | On / off | Off |
| Lock screen | Show wallpaper | `j.lock.useWallpaper` | On / off | On |
| Lock screen | Gaze face recognition | `j.lock.enableHowdy` | On / off | Local choice |
| Lock screen | Try face recognition on wake | `j.lock.triggerHowdyOnWake` | On / off | Local choice |
| Lock screen | Gaze attempts · Your lock screen supports up to two attempts | `j.lock.maxHowdyTries` | 1 … 2  · step 1 | Local choice |

## Apps & startup

Preferred apps and Hyprland login actions.

| Group | Control | Field | Input | Preset |
|---|---|---|---|---|
| Preferred apps | Terminal | `terminal` | Installed apps | ptyxis |
| Preferred apps | Editor | `editor` | Installed apps | code |
| Preferred apps | Browser | `browser` | Installed apps | zen |
| Preferred apps | File manager | `fileExplorer` | Installed apps | nautilus |
| Preferred apps | Audio settings | `audioSettings` | Installed apps | pavucontrol |
| Start at next login | VS Code | `start.VS Code` | On / off | Local choice |
| Start at next login | Android Studio | `start.Android Studio` | On / off | Local choice |
| Start at next login | Zen Browser | `start.Zen Browser` | On / off | Local choice |
| Start at next login | Terminal | `start.Terminal` | On / off | Local choice |
| Start at next login | File manager | `start.File manager` | On / off | Local choice |

## Backups

Restore points and desktop tools.

See [restore procedure](USAGE.md#backups-and-recovery).
