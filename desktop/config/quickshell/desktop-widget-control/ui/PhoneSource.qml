pragma Singleton
import QtQuick
import "."

PhoneLink {
    active: DwcData.active("phone") && !DwcStore.orbitLocked
}
