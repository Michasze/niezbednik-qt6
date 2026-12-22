import QtQuick
import QtQuick.Controls

Button {
    id: control
    implicitWidth: Math.max(46, label.implicitWidth + 24)
    implicitHeight: 46
    hoverEnabled: true
    opacity: enabled ? 1 : 0.4
    background: Rectangle {
        color: control.down ? Theme.line : control.hovered ? Theme.hover : "transparent"
        border.color: control.visualFocus ? Theme.accent : Theme.line
        radius: 12
    }
    contentItem: Text {
        id: label
        text: control.text
        textFormat: Text.PlainText
        color: Theme.accent
        font.pixelSize: control.text.length === 1 ? 23 : 15
        font.weight: Font.DemiBold
        horizontalAlignment: Text.AlignHCenter
        verticalAlignment: Text.AlignVCenter
    }
}
