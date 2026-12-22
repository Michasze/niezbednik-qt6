pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Item {
    id: page
    required property var catalog
    required property var node
    readonly property string title: node.title
    readonly property var quotes: node.quotes ?? []
    property int quoteIndex: quotes.length ? Math.floor(Math.random() * quotes.length) : -1
    signal chosen(string key)

    function drawQuote() {
        const offset = 1 + Math.floor(Math.random() * (quotes.length - 1))
        quoteIndex = (quoteIndex + offset) % quotes.length
    }

    ListView {
        id: list
        anchors.horizontalCenter: parent.horizontalCenter
        width: Math.min(Theme.maxWidth, parent.width) - 2 * Theme.gutter
        height: parent.height
        model: page.node.children
        topMargin: Theme.gutter
        bottomMargin: Theme.gutter
        spacing: 12
        boundsBehavior: Flickable.StopAtBounds
        ScrollBar.vertical: ScrollBar {}
        header: Item {
            width: list.width
            height: page.quotes.length ? quote.implicitHeight + 20 : 0
            visible: page.quotes.length > 0
            Rectangle {
                id: quote
                width: parent.width
                implicitHeight: quoteBody.implicitHeight + 36
                color: "#19382e"
                radius: 16
                Column {
                    id: quoteBody
                    x: 18
                    y: 18
                    width: parent.width - 2 * x
                    spacing: 14
                    DraftBadge {
                        publication: page.quotes[page.quoteIndex]?.publication ?? ""
                    }
                    Text {
                        objectName: "quoteText"
                        width: parent.width
                        text: "„" + (page.quotes[page.quoteIndex]?.text ?? "") + "”"
                        textFormat: Text.PlainText
                        font.pixelSize: 20
                        lineHeight: 1.18
                        color: Theme.text
                        wrapMode: Text.Wrap
                    }
                    Text {
                        width: parent.width
                        text: page.quotes[page.quoteIndex]?.author ?? ""
                        textFormat: Text.PlainText
                        font.pixelSize: 15
                        color: Theme.accent
                        wrapMode: Text.Wrap
                    }
                    DraftBadge {
                        publication: page.quotes[page.quoteIndex]?.authorPublication ?? ""
                    }
                    NavButton {
                        objectName: "draw"
                        text: "Losuj cytat"
                        visible: page.quotes.length > 1
                        onClicked: page.drawQuote()
                    }
                }
            }
        }
        delegate: Button {
            id: row
            required property string modelData
            readonly property var entry: page.catalog.nodes[modelData]
            objectName: "open:" + entry.title
            width: list.width
            height: Math.max(100, info.implicitHeight + 32)
            padding: 12
            hoverEnabled: true
            Accessible.name: entry.title + (badge.label ? ", " + badge.label : "")
            onClicked: page.chosen(modelData)
            background: Rectangle {
                radius: 16
                color: row.down || row.hovered ? Theme.hover : Theme.panel
                border.color: row.visualFocus ? Theme.accent : Theme.line
            }
            contentItem: RowLayout {
                spacing: 14
                Photo {
                    Layout.preferredWidth: Math.min(76, row.width * 0.21)
                    Layout.preferredHeight: Layout.preferredWidth
                    visible: asset !== ""
                    asset: row.entry.image
                    corners: 12
                }
                Column {
                    id: info
                    Layout.fillWidth: true
                    Layout.minimumWidth: 0
                    spacing: 6
                    DraftBadge {
                        id: badge
                        objectName: "rowBadge:" + row.modelData
                        publication: row.entry.publication ?? ""
                        hasDrafts: row.entry.hasDrafts === true
                    }
                    Text {
                        width: parent.width
                        text: row.entry.title
                        textFormat: Text.PlainText
                        wrapMode: Text.Wrap
                        font.pixelSize: 17
                        font.weight: Font.DemiBold
                        color: Theme.text
                    }
                    Text {
                        width: parent.width
                        text: row.entry.description
                        textFormat: Text.PlainText
                        visible: text.length > 0
                        wrapMode: Text.Wrap
                        font.pixelSize: 14
                        color: Theme.muted
                    }
                }
                Text {
                    text: "›"
                    color: Theme.accent
                    font.pixelSize: 24
                }
            }
        }
    }
    Text {
        anchors.centerIn: parent
        width: parent.width - 40
        visible: !list.count && !page.quotes.length
        text: "W tej kategorii nie ma jeszcze treści."
        horizontalAlignment: Text.AlignHCenter
        wrapMode: Text.Wrap
        color: Theme.muted
        font.pixelSize: 16
    }
}
