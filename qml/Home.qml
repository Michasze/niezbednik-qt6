pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls

GridView {
    id: grid
    required property var catalog
    readonly property string title: "Niezbędnik Harcerski"
    readonly property int columns: Math.max(2, Math.floor(Math.min(Theme.maxWidth, width - 20) / 176))
    signal chosen(string key)
    leftMargin: Math.max(10, (width - Theme.maxWidth) / 2)
    rightMargin: leftMargin
    topMargin: 10
    bottomMargin: 10
    cellWidth: Math.floor((width - leftMargin - rightMargin) / columns)
    cellHeight: Math.min(196, Math.max(152, cellWidth * 0.93))
    model: catalog.home
    boundsBehavior: Flickable.StopAtBounds
    ScrollBar.vertical: ScrollBar {}
    delegate: Item {
        id: cell
        required property string modelData
        readonly property var node: grid.catalog.nodes[modelData]
        width: grid.cellWidth
        height: grid.cellHeight
        Button {
            id: button
            objectName: "open:" + cell.node.title
            anchors.fill: parent
            anchors.margins: 6
            padding: 10
            hoverEnabled: true
            Accessible.name: cell.node.title + (badge.label ? ", " + badge.label : "")
            onClicked: grid.chosen(cell.modelData)
            background: Rectangle {
                radius: 18
                color: button.down || button.hovered ? Theme.hover : Theme.panel
                border.color: button.visualFocus ? Theme.accent : Theme.line
            }
            contentItem: Item {
                Photo {
                    anchors.horizontalCenter: parent.horizontalCenter
                    anchors.top: parent.top
                    anchors.topMargin: badge.visible ? badge.height + 4 : 6
                    width: Math.min(parent.width, parent.height - 52 - anchors.topMargin)
                    height: width
                    asset: cell.node.image
                }
                DraftBadge {
                    id: badge
                    objectName: "homeBadge:" + cell.modelData
                    anchors.horizontalCenter: parent.horizontalCenter
                    publication: cell.node.publication ?? ""
                    hasDrafts: cell.node.hasDrafts === true
                }
                Text {
                    anchors.bottom: parent.bottom
                    width: parent.width
                    height: 44
                    text: cell.node.title
                    textFormat: Text.PlainText
                    horizontalAlignment: Text.AlignHCenter
                    verticalAlignment: Text.AlignVCenter
                    wrapMode: Text.Wrap
                    maximumLineCount: 2
                    elide: Text.ElideRight
                    font.pixelSize: 16
                    font.weight: Font.Medium
                    color: Theme.text
                }
            }
        }
    }
}
