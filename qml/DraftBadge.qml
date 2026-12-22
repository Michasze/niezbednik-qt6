pragma ComponentBehavior: Bound
import QtQuick

Rectangle {
    id: badge
    property string publication: ""
    property bool hasDrafts: false
    readonly property string label: Theme.publicationLabel(publication, hasDrafts)
    visible: label.length > 0
    implicitHeight: 22
    implicitWidth: caption.implicitWidth + 16
    radius: 6
    color: publication ? Theme.draft : Theme.draftSurface
    Accessible.role: Accessible.StaticText
    Accessible.name: label
    Text {
        id: caption
        anchors.centerIn: parent
        text: badge.label
        color: badge.publication ? Theme.canvas : Theme.draft
        font.pixelSize: 12
        font.weight: Font.DemiBold
    }
}
