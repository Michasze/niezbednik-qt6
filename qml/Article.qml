pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ColumnLayout {
    id: article
    required property var node
    readonly property string title: node.title
    readonly property bool compact: width < 550
    spacing: 0

    RowLayout {
        Layout.fillWidth: true
        Layout.maximumWidth: Theme.maxWidth
        Layout.alignment: Qt.AlignHCenter
        Layout.margins: 8
        visible: article.node.tabs.length > 1
        NavButton {
            objectName: "prev"
            text: "‹"
            Accessible.name: "Poprzednia karta"
            enabled: viewer.currentIndex > 0
            onClicked: viewer.decrementCurrentIndex()
        }
        Column {
            Layout.fillWidth: true
            Layout.minimumWidth: 0
            visible: article.compact
            spacing: 3
            Text {
                width: parent.width
                text: article.node.tabs[viewer.currentIndex]?.title ?? ""
                textFormat: Text.PlainText
                font.pixelSize: 16
                font.weight: Font.DemiBold
                color: Theme.accent
                horizontalAlignment: Text.AlignHCenter
                elide: Text.ElideRight
            }
            Text {
                width: parent.width
                text: (viewer.currentIndex + 1) + " / " + viewer.count
                horizontalAlignment: Text.AlignHCenter
                color: Theme.muted
                font.pixelSize: 13
            }
        }
        TabBar {
            id: tabBar
            visible: !article.compact
            implicitWidth: 320
            implicitHeight: 46
            Layout.fillWidth: true
            Layout.minimumWidth: 0
            clip: true
            currentIndex: viewer.currentIndex
            background: Item {}
            Repeater {
                model: article.node.tabs
                TabButton {
                    id: tab
                    required property var modelData
                    required property int index
                    objectName: "tab:" + index
                    width: Math.min(290, Math.max(86, implicitWidth + 18))
                    height: 46
                    text: modelData.title
                    onClicked: viewer.setCurrentIndex(index)
                    contentItem: Text {
                        text: tab.text
                        textFormat: Text.PlainText
                        font.pixelSize: 15
                        font.weight: Font.Medium
                        elide: Text.ElideRight
                        verticalAlignment: Text.AlignVCenter
                        horizontalAlignment: Text.AlignHCenter
                        color: tab.checked ? Theme.accent : Theme.muted
                    }
                    background: Rectangle {
                        radius: 10
                        color: tab.checked ? Theme.hover : "transparent"
                        border.color: tab.visualFocus ? Theme.accent : "transparent"
                    }
                }
            }
        }
        NavButton {
            objectName: "next"
            text: "›"
            Accessible.name: "Następna karta"
            enabled: viewer.currentIndex + 1 < viewer.count
            onClicked: viewer.incrementCurrentIndex()
        }
    }
    SwipeView {
        id: viewer
        Layout.fillWidth: true
        Layout.fillHeight: true
        Layout.minimumHeight: 0
        clip: true
        interactive: Qt.platform.os === "android" && count > 1
        Repeater {
            model: article.node.tabs
            Flickable {
                id: scroll
                required property var modelData
                required property int index
                objectName: "reading:" + index
                contentWidth: width
                contentHeight: body.implicitHeight + 40
                flickableDirection: Flickable.VerticalFlick
                boundsBehavior: Flickable.StopAtBounds
                clip: true
                ScrollBar.vertical: ScrollBar {}
                Column {
                    id: body
                    y: 18
                    width: Math.max(0, Math.min(720, scroll.width - 40))
                    x: (scroll.width - width) / 2
                    spacing: 18
                    Repeater {
                        model: scroll.modelData.blocks
                        BlockView {
                            required property var modelData
                            block: modelData
                            width: body.width
                        }
                    }
                    Text {
                        visible: !scroll.modelData.blocks.length
                        text: "Ten artykuł nie ma jeszcze treści."
                        color: Theme.muted
                        font.pixelSize: 16
                        width: parent.width
                        wrapMode: Text.Wrap
                    }
                }
            }
        }
    }
}
