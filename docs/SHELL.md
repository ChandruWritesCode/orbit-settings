# Caelestia 2.5 property inventory

306 paths in the Fedora 2.5.0 QML tooling description, including 68 direct Orbit fields, two partially supported lists and 236 candidates. A metadata match indicates an exposed field, not proof that a value works with every installation.

The scanner starts at ConfigRoot and follows nested objects to writable properties and list nodes. Computed read-only values, individual entries inside a list, CLI options, Hyprland settings and external plugins are outside this count. Numeric limits, enum choices, safety and serialization still need review before exposing a candidate. A few examples are missing or disabled on some builds. Do not copy this inventory into shell.json.

The checked-in JSON stores paths and types only. Rebuild with `python3 tools/catalogue.py` on a matching Fedora installation, inspect the diff, then run `python3 tools/reference.py`.

## enabled

| Configuration path | QML type | Orbit coverage |
|---|---|---|
| `enabled` | bool | Candidate |

## appearance

| Configuration path | QML type | Orbit coverage |
|---|---|---|
| `appearance.deformScale` | double | Candidate |
| `appearance.rounding.scale` | double | Appearance |
| `appearance.spacing.scale` | double | Candidate |
| `appearance.padding.scale` | double | Candidate |
| `appearance.font.scale` | double | Appearance |
| `appearance.font.headline.family` | QString | Candidate |
| `appearance.font.headline.large.family` | QString | Candidate |
| `appearance.font.headline.large.size` | int | Candidate |
| `appearance.font.headline.large.weight` | int | Candidate |
| `appearance.font.headline.large.italic` | bool | Candidate |
| `appearance.font.headline.large.vaxes` | QVariantMap | Candidate |
| `appearance.font.headline.medium.family` | QString | Candidate |
| `appearance.font.headline.medium.size` | int | Candidate |
| `appearance.font.headline.medium.weight` | int | Candidate |
| `appearance.font.headline.medium.italic` | bool | Candidate |
| `appearance.font.headline.medium.vaxes` | QVariantMap | Candidate |
| `appearance.font.headline.small.family` | QString | Candidate |
| `appearance.font.headline.small.size` | int | Candidate |
| `appearance.font.headline.small.weight` | int | Candidate |
| `appearance.font.headline.small.italic` | bool | Candidate |
| `appearance.font.headline.small.vaxes` | QVariantMap | Candidate |
| `appearance.font.title.family` | QString | Candidate |
| `appearance.font.title.large.family` | QString | Candidate |
| `appearance.font.title.large.size` | int | Candidate |
| `appearance.font.title.large.weight` | int | Candidate |
| `appearance.font.title.large.italic` | bool | Candidate |
| `appearance.font.title.large.vaxes` | QVariantMap | Candidate |
| `appearance.font.title.medium.family` | QString | Candidate |
| `appearance.font.title.medium.size` | int | Candidate |
| `appearance.font.title.medium.weight` | int | Candidate |
| `appearance.font.title.medium.italic` | bool | Candidate |
| `appearance.font.title.medium.vaxes` | QVariantMap | Candidate |
| `appearance.font.title.small.family` | QString | Candidate |
| `appearance.font.title.small.size` | int | Candidate |
| `appearance.font.title.small.weight` | int | Candidate |
| `appearance.font.title.small.italic` | bool | Candidate |
| `appearance.font.title.small.vaxes` | QVariantMap | Candidate |
| `appearance.font.body.family` | QString | Candidate |
| `appearance.font.body.large.family` | QString | Candidate |
| `appearance.font.body.large.size` | int | Candidate |
| `appearance.font.body.large.weight` | int | Candidate |
| `appearance.font.body.large.italic` | bool | Candidate |
| `appearance.font.body.large.vaxes` | QVariantMap | Candidate |
| `appearance.font.body.medium.family` | QString | Candidate |
| `appearance.font.body.medium.size` | int | Candidate |
| `appearance.font.body.medium.weight` | int | Candidate |
| `appearance.font.body.medium.italic` | bool | Candidate |
| `appearance.font.body.medium.vaxes` | QVariantMap | Candidate |
| `appearance.font.body.small.family` | QString | Candidate |
| `appearance.font.body.small.size` | int | Candidate |
| `appearance.font.body.small.weight` | int | Candidate |
| `appearance.font.body.small.italic` | bool | Candidate |
| `appearance.font.body.small.vaxes` | QVariantMap | Candidate |
| `appearance.font.label.family` | QString | Candidate |
| `appearance.font.label.large.family` | QString | Candidate |
| `appearance.font.label.large.size` | int | Candidate |
| `appearance.font.label.large.weight` | int | Candidate |
| `appearance.font.label.large.italic` | bool | Candidate |
| `appearance.font.label.large.vaxes` | QVariantMap | Candidate |
| `appearance.font.label.medium.family` | QString | Candidate |
| `appearance.font.label.medium.size` | int | Candidate |
| `appearance.font.label.medium.weight` | int | Candidate |
| `appearance.font.label.medium.italic` | bool | Candidate |
| `appearance.font.label.medium.vaxes` | QVariantMap | Candidate |
| `appearance.font.label.small.family` | QString | Candidate |
| `appearance.font.label.small.size` | int | Candidate |
| `appearance.font.label.small.weight` | int | Candidate |
| `appearance.font.label.small.italic` | bool | Candidate |
| `appearance.font.label.small.vaxes` | QVariantMap | Candidate |
| `appearance.font.mono.family` | QString | Candidate |
| `appearance.font.mono.large.family` | QString | Candidate |
| `appearance.font.mono.large.size` | int | Candidate |
| `appearance.font.mono.large.weight` | int | Candidate |
| `appearance.font.mono.large.italic` | bool | Candidate |
| `appearance.font.mono.large.vaxes` | QVariantMap | Candidate |
| `appearance.font.mono.medium.family` | QString | Candidate |
| `appearance.font.mono.medium.size` | int | Candidate |
| `appearance.font.mono.medium.weight` | int | Candidate |
| `appearance.font.mono.medium.italic` | bool | Candidate |
| `appearance.font.mono.medium.vaxes` | QVariantMap | Candidate |
| `appearance.font.mono.small.family` | QString | Candidate |
| `appearance.font.mono.small.size` | int | Candidate |
| `appearance.font.mono.small.weight` | int | Candidate |
| `appearance.font.mono.small.italic` | bool | Candidate |
| `appearance.font.mono.small.vaxes` | QVariantMap | Candidate |
| `appearance.font.icon.family` | QString | Candidate |
| `appearance.font.icon.extraLarge.family` | QString | Candidate |
| `appearance.font.icon.extraLarge.size` | int | Candidate |
| `appearance.font.icon.extraLarge.weight` | int | Candidate |
| `appearance.font.icon.extraLarge.italic` | bool | Candidate |
| `appearance.font.icon.extraLarge.vaxes` | QVariantMap | Candidate |
| `appearance.font.icon.large.family` | QString | Candidate |
| `appearance.font.icon.large.size` | int | Candidate |
| `appearance.font.icon.large.weight` | int | Candidate |
| `appearance.font.icon.large.italic` | bool | Candidate |
| `appearance.font.icon.large.vaxes` | QVariantMap | Candidate |
| `appearance.font.icon.medium.family` | QString | Candidate |
| `appearance.font.icon.medium.size` | int | Candidate |
| `appearance.font.icon.medium.weight` | int | Candidate |
| `appearance.font.icon.medium.italic` | bool | Candidate |
| `appearance.font.icon.medium.vaxes` | QVariantMap | Candidate |
| `appearance.font.icon.small.family` | QString | Candidate |
| `appearance.font.icon.small.size` | int | Candidate |
| `appearance.font.icon.small.weight` | int | Candidate |
| `appearance.font.icon.small.italic` | bool | Candidate |
| `appearance.font.icon.small.vaxes` | QVariantMap | Candidate |
| `appearance.font.clock` | QString | Candidate |
| `appearance.font.workspaces` | QString | Candidate |
| `appearance.anim.durations.scale` | double | Candidate |
| `appearance.transparency.enabled` | bool | Appearance |
| `appearance.transparency.base` | double | Appearance |
| `appearance.transparency.layers` | double | Appearance |

## general

| Configuration path | QML type | Orbit coverage |
|---|---|---|
| `general.logo` | QString | Candidate |
| `general.language` | QString | Candidate |
| `general.showOverFullscreen` | bool | Candidate |
| `general.mediaGifSpeedAdjustment` | double | Candidate |
| `general.sessionGifSpeed` | double | Candidate |
| `general.apps.terminal` | QStringList | Candidate |
| `general.apps.audio` | QStringList | Candidate |
| `general.apps.playback` | QStringList | Candidate |
| `general.apps.explorer` | QStringList | Candidate |
| `general.idle.lockBeforeSleep` | bool | Display & power |
| `general.idle.inhibitWhenAudio` | bool | Display & power |
| `general.idle.inhibitWhenCharging` | bool | Display & power |
| `general.idle.timeouts` | GeneralIdleTimeoutList | Partial list editor |
| `general.battery.warnLevels` | GeneralBatteryWarnList | Candidate |
| `general.battery.criticalLevel` | int | Candidate |

## background

| Configuration path | QML type | Orbit coverage |
|---|---|---|
| `background.enabled` | bool | Candidate |
| `background.wallpaperEnabled` | bool | Panels |
| `background.desktopClock.enabled` | bool | Candidate |
| `background.desktopClock.scale` | double | Candidate |
| `background.desktopClock.position` | QString | Candidate |
| `background.desktopClock.invertColors` | bool | Candidate |
| `background.desktopClock.background.enabled` | bool | Candidate |
| `background.desktopClock.background.opacity` | double | Candidate |
| `background.desktopClock.background.blur` | bool | Candidate |
| `background.desktopClock.shadow.enabled` | bool | Candidate |
| `background.desktopClock.shadow.opacity` | double | Candidate |
| `background.desktopClock.shadow.blur` | double | Candidate |
| `background.visualiser.enabled` | bool | Panels |
| `background.visualiser.autoHide` | bool | Candidate |
| `background.visualiser.blur` | bool | Candidate |
| `background.visualiser.rounding` | double | Candidate |
| `background.visualiser.spacing` | double | Candidate |

## bar

| Configuration path | QML type | Orbit coverage |
|---|---|---|
| `bar.persistent` | bool | Panels |
| `bar.showOnHover` | bool | Panels |
| `bar.dragThreshold` | int | Panels |
| `bar.scrollActions.workspaces` | bool | Panels |
| `bar.scrollActions.volume` | bool | Candidate |
| `bar.scrollActions.brightness` | bool | Candidate |
| `bar.popouts.activeWindow` | bool | Candidate |
| `bar.popouts.tray` | bool | Candidate |
| `bar.popouts.statusIcons` | bool | Candidate |
| `bar.workspaces.shown` | int | Panels |
| `bar.workspaces.activeIndicator` | bool | Candidate |
| `bar.workspaces.occupiedBg` | bool | Panels |
| `bar.workspaces.showUnoccupied` | bool | Panels |
| `bar.workspaces.perMonitor` | bool | Candidate |
| `bar.workspaces.showWindows` | bool | Panels |
| `bar.workspaces.showWindowsOnSpecialWorkspaces` | bool | Candidate |
| `bar.workspaces.maxWindowIcons` | int | Candidate |
| `bar.workspaces.activeTrail` | bool | Panels |
| `bar.workspaces.displayType` | Enum | Candidate |
| `bar.workspaces.specialDisplayType` | Enum | Candidate |
| `bar.workspaces.label` | QString | Candidate |
| `bar.workspaces.occupiedLabel` | QString | Candidate |
| `bar.workspaces.activeLabel` | QString | Candidate |
| `bar.workspaces.capitalisation` | Enum | Candidate |
| `bar.workspaces.workspaceIcons` | IconRuleList | Candidate |
| `bar.workspaces.specialWorkspaceIcons` | IconRuleList | Candidate |
| `bar.workspaces.ignoredTags` | QStringList | Candidate |
| `bar.workspaces.windowIcons` | IconRuleList | Candidate |
| `bar.activeWindow.compact` | bool | Panels |
| `bar.activeWindow.inverted` | bool | Candidate |
| `bar.activeWindow.showOnHover` | bool | Panels |
| `bar.tray.background` | bool | Panels |
| `bar.tray.recolour` | bool | Panels |
| `bar.tray.compact` | bool | Panels |
| `bar.tray.iconSubs` | BarTrayIconSubList | Candidate |
| `bar.tray.hiddenIcons` | QStringList | Candidate |
| `bar.clock.background` | bool | Panels |
| `bar.clock.showDate` | bool | Panels |
| `bar.clock.showIcon` | bool | Candidate |
| `bar.clock.showSeconds` | bool | Panels |
| `bar.statusIcons` | EntryList | Partial list editor |
| `bar.entries` | EntryList | Candidate |
| `bar.excludedScreens` | QStringList | Candidate |

## border

| Configuration path | QML type | Orbit coverage |
|---|---|---|
| `border.thickness` | int | Panels |
| `border.rounding` | int | Panels |
| `border.smoothing` | int | Candidate |

## dashboard

| Configuration path | QML type | Orbit coverage |
|---|---|---|
| `dashboard.enabled` | bool | Dashboard |
| `dashboard.showOnHover` | bool | Dashboard |
| `dashboard.showDashboard` | bool | Candidate |
| `dashboard.showMedia` | bool | Dashboard |
| `dashboard.showPerformance` | bool | Dashboard |
| `dashboard.showWeather` | bool | Dashboard |
| `dashboard.showClockSeconds` | bool | Dashboard |
| `dashboard.mediaUpdateInterval` | int | Candidate |
| `dashboard.resourceUpdateInterval` | int | Candidate |
| `dashboard.dragThreshold` | int | Dashboard |
| `dashboard.performance.showBattery` | bool | Candidate |
| `dashboard.performance.showGpu` | bool | Candidate |
| `dashboard.performance.showCpu` | bool | Candidate |
| `dashboard.performance.showMemory` | bool | Candidate |
| `dashboard.performance.showStorage` | bool | Candidate |
| `dashboard.performance.showNetwork` | bool | Candidate |

## launcher

| Configuration path | QML type | Orbit coverage |
|---|---|---|
| `launcher.enabled` | bool | Candidate |
| `launcher.showOnHover` | bool | Launcher |
| `launcher.maxShown` | int | Launcher |
| `launcher.maxWallpapers` | int | Candidate |
| `launcher.specialPrefix` | QString | Candidate |
| `launcher.actionPrefix` | QString | Candidate |
| `launcher.enableDangerousActions` | bool | Candidate |
| `launcher.dragThreshold` | int | Candidate |
| `launcher.vimKeybinds` | bool | Launcher |
| `launcher.favouriteApps` | QStringList | Candidate |
| `launcher.hiddenApps` | QStringList | Candidate |
| `launcher.useFuzzy.apps` | bool | Launcher |
| `launcher.useFuzzy.actions` | bool | Launcher |
| `launcher.useFuzzy.schemes` | bool | Candidate |
| `launcher.useFuzzy.variants` | bool | Candidate |
| `launcher.useFuzzy.wallpapers` | bool | Launcher |
| `launcher.actions` | LauncherActionList | Candidate |

## lock

| Configuration path | QML type | Orbit coverage |
|---|---|---|
| `lock.enabled` | bool | Candidate |
| `lock.useWallpaper` | bool | Display & power |
| `lock.recolourLogo` | bool | Candidate |
| `lock.enableFprint` | bool | Candidate |
| `lock.maxFprintTries` | int | Candidate |
| `lock.enableHowdy` | bool | Display & power |
| `lock.maxHowdyTries` | int | Display & power |
| `lock.triggerHowdyOnWake` | bool | Display & power |
| `lock.hideNotifs` | bool | Display & power |

## nexus

| Configuration path | QML type | Orbit coverage |
|---|---|---|
| `nexus.wallpapersPerRow` | int | Candidate |
| `nexus.maxNetworksShown` | int | Candidate |
| `nexus.networkRescanInterval` | int | Candidate |

## notifs

| Configuration path | QML type | Orbit coverage |
|---|---|---|
| `notifs.expire` | bool | Launcher |
| `notifs.fullscreen` | Enum | Candidate |
| `notifs.defaultExpireTimeout` | int | Launcher |
| `notifs.fullscreenExpireTimeout` | int | Candidate |
| `notifs.clearThreshold` | double | Candidate |
| `notifs.expandThreshold` | int | Candidate |
| `notifs.actionOnClick` | bool | Launcher |
| `notifs.groupPreviewNum` | int | Candidate |
| `notifs.openExpanded` | bool | Launcher |

## osd

| Configuration path | QML type | Orbit coverage |
|---|---|---|
| `osd.enabled` | bool | Launcher |
| `osd.hideDelay` | int | Launcher |
| `osd.enableBrightness` | bool | Launcher |
| `osd.enableMicrophone` | bool | Launcher |

## services

| Configuration path | QML type | Orbit coverage |
|---|---|---|
| `services.weatherLocation` | QString | Dashboard |
| `services.weatherUnits` | Enum | Candidate |
| `services.sensorUnits` | Enum | Candidate |
| `services.dataUnits` | Enum | Candidate |
| `services.clockFormat` | Enum | Candidate |
| `services.gpuType` | Enum | Candidate |
| `services.visualiserBars` | int | Launcher |
| `services.audioIncrement` | double | Launcher |
| `services.brightnessIncrement` | double | Launcher |
| `services.maxVolume` | double | Candidate |
| `services.smartScheme` | bool | Display & power |
| `services.defaultPlayer` | QString | Candidate |
| `services.playerAliases` | PlayerAliasList | Candidate |
| `services.lyricsBackend` | Enum | Candidate |

## session

| Configuration path | QML type | Orbit coverage |
|---|---|---|
| `session.enabled` | bool | Candidate |
| `session.dragThreshold` | int | Candidate |
| `session.vimKeybinds` | bool | Candidate |
| `session.icons.logout` | QString | Candidate |
| `session.icons.shutdown` | QString | Candidate |
| `session.icons.hibernate` | QString | Candidate |
| `session.icons.reboot` | QString | Candidate |
| `session.commands.logout` | QStringList | Candidate |
| `session.commands.shutdown` | QStringList | Candidate |
| `session.commands.hibernate` | QStringList | Candidate |
| `session.commands.reboot` | QStringList | Candidate |

## sidebar

| Configuration path | QML type | Orbit coverage |
|---|---|---|
| `sidebar.enabled` | bool | Launcher |
| `sidebar.showOnHover` | bool | Launcher |
| `sidebar.minHoverThreshold` | int | Candidate |
| `sidebar.dragThreshold` | int | Panels |

## utilities

| Configuration path | QML type | Orbit coverage |
|---|---|---|
| `utilities.enabled` | bool | Candidate |
| `utilities.maxToasts` | int | Launcher |
| `utilities.cards.keepAwake` | bool | Candidate |
| `utilities.cards.recorder` | bool | Candidate |
| `utilities.cards.quickToggles` | bool | Candidate |
| `utilities.toasts.fullscreen` | QString | Candidate |
| `utilities.toasts.configLoaded` | bool | Candidate |
| `utilities.toasts.chargingChanged` | bool | Candidate |
| `utilities.toasts.gameModeChanged` | bool | Candidate |
| `utilities.toasts.dndChanged` | bool | Candidate |
| `utilities.toasts.audioOutputChanged` | bool | Candidate |
| `utilities.toasts.audioInputChanged` | bool | Candidate |
| `utilities.toasts.capsLockChanged` | bool | Candidate |
| `utilities.toasts.numLockChanged` | bool | Candidate |
| `utilities.toasts.kbLayoutChanged` | bool | Candidate |
| `utilities.toasts.kbLimit` | bool | Candidate |
| `utilities.toasts.vpnChanged` | bool | Candidate |
| `utilities.toasts.nowPlaying` | bool | Candidate |
| `utilities.vpn.enabled` | bool | Candidate |
| `utilities.vpn.provider` | UtilitiesVpnProviderList | Candidate |
| `utilities.vpn.selectedProvider` | QString | Candidate |
| `utilities.quickToggles` | EntryList | Candidate |

## paths

| Configuration path | QML type | Orbit coverage |
|---|---|---|
| `paths.wallpaperDir` | QString | Candidate |
| `paths.lyricsDir` | QString | Candidate |
| `paths.sessionGif` | QString | Images & GIFs |
| `paths.mediaGif` | QString | Images & GIFs |
| `paths.noNotifsPic` | QString | Images & GIFs |
| `paths.lockNoNotifsPic` | QString | Images & GIFs |
