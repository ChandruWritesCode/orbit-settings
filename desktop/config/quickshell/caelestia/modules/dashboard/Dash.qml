import "dash"
import QtQuick
import QtQuick.Layouts
import Caelestia.Config
import qs.components
import qs.components.filedialog
import qs.services

GridLayout {
    id: root
    required property var focusLink
    layoutDirection: OrbitDashboard.cards.flipDash ? Qt.RightToLeft : Qt.LeftToRight
    readonly property bool anyCard: OrbitDashboard.cards.profile || OrbitDashboard.cards.weatherTile ||
        OrbitDashboard.cards.clock || OrbitDashboard.cards.calendar || OrbitDashboard.cards.resources || OrbitDashboard.cards.mini


    required property ScreenState screenState
    required property FileDialog facePicker

    rowSpacing: Tokens.spacing.medium
    columnSpacing: Tokens.spacing.medium

    Rect {
        visible: OrbitDashboard.cards.profile
        Layout.row: 0
        Layout.preferredHeight: weather.implicitHeight
        Layout.column: 2
        Layout.columnSpan: 3
        Layout.preferredWidth: Tokens.sizes.dashboard.userWidth
        Layout.fillHeight: true

        radius: Tokens.rounding.extraLarge

        User {
            id: user

            screenState: root.screenState
            facePicker: root.facePicker
        }
    }

    Rect {
        visible: OrbitDashboard.cards.weatherTile
        Layout.column: 0
        Layout.row: 0
        Layout.columnSpan: 2
        Layout.preferredWidth: Tokens.sizes.dashboard.weatherWidth
        Layout.preferredHeight: weather.implicitHeight

        radius: Tokens.rounding.extraLarge * 1.5

        SmallWeather {
            id: weather
        }
    }

    Rect {
        visible: OrbitDashboard.cards.clock
        Layout.column: 0
        Layout.preferredHeight: calendar.implicitHeight
        Layout.row: 1
        Layout.preferredWidth: dateTime.implicitWidth
        Layout.fillHeight: true

        radius: Tokens.rounding.large

        DateTime {
            id: dateTime
        }
    }

    Rect {
        visible: OrbitDashboard.cards.calendar
        Layout.minimumWidth: Math.max(350, Tokens.sizes.dashboard.weatherWidth)
        Layout.row: 1
        Layout.column: 1
        Layout.columnSpan: 3
        Layout.fillWidth: true
        Layout.preferredHeight: calendar.implicitHeight

        radius: Tokens.rounding.extraLarge

        Calendar {
            id: calendar

            screenState: root.screenState
        }
    }

    Rect {
        visible: OrbitDashboard.cards.resources
        Layout.preferredHeight: calendar.implicitHeight
        Layout.row: 1
        Layout.column: 4
        Layout.preferredWidth: resources.implicitWidth
        Layout.fillHeight: true

        radius: Tokens.rounding.large

        Resources {
            id: resources
        }
    }

    Rect {
        visible: OrbitDashboard.cards.mini
        Layout.preferredHeight: weather.implicitHeight + calendar.implicitHeight + root.rowSpacing
        Layout.row: 0
        Layout.column: 5
        Layout.rowSpan: 2
        Layout.preferredWidth: media.implicitWidth
        Layout.fillHeight: true

        radius: Tokens.rounding.extraLarge * 2

        Media {
            id: media
            focusLink: root.focusLink
        }
    }

    StyledText {
        visible: !root.anyCard
        Layout.row: 0
        Layout.column: 0
        Layout.columnSpan: 6
        Layout.preferredWidth: 560
        Layout.preferredHeight: 100
        horizontalAlignment: Text.AlignHCenter
        verticalAlignment: Text.AlignVCenter
        text: "Right-click a tab to choose dashboard cards"
    }

    component Rect: StyledRect {
        color: Qt.tint(Colours.tPalette.m3surfaceContainer, Qt.alpha(Colours.palette.m3primary, 0.065))
    }
}
