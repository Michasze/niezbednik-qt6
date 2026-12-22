pragma ComponentBehavior: Bound
import QtQuick

Loader {
    id: view
    required property var block
    sourceComponent: {
        switch (block.type) {
        case "rich": return paragraph
        case "tile": return tile
        case "picture": return picture
        case "quote": return quote
        default: return null
        }
    }

    Component {
        id: paragraph
        Text {
            textFormat: Text.RichText
            text: view.block.html
            font.pixelSize: Theme.body
            color: Theme.text
            wrapMode: Text.Wrap
        }
    }
    Component {
        id: tile
        Rectangle {
            implicitHeight: tileText.implicitHeight + 28
            radius: 12
            color: view.block.color
            Text {
                id: tileText
                width: parent.width - 24
                anchors.centerIn: parent
                text: view.block.html
                textFormat: Text.RichText
                font.pixelSize: Theme.body
                font.weight: Font.Medium
                horizontalAlignment: Text.AlignHCenter
                wrapMode: Text.Wrap
                color: parent.color.hslLightness > 0.56 ? "#091316" : "white"
            }
        }
    }
    Component {
        id: picture
        Column {
            spacing: 10
            Photo {
                asset: view.block.image
                resolution: Math.min(2200, Math.ceil(Math.max(750, width) * Screen.devicePixelRatio))
                corners: view.block.radius
                width: parent.width
                height: implicitWidth > 0 ? Math.min(750, width * implicitHeight / implicitWidth) : 150
                Accessible.name: view.block.alt
                Accessible.role: Accessible.Graphic
            }
            Text {
                width: parent.width
                text: view.block.caption
                textFormat: Text.PlainText
                color: Theme.muted
                font.pixelSize: 14
                wrapMode: Text.Wrap
                visible: text.length > 0
            }
        }
    }
    Component {
        id: quote
        Rectangle {
            implicitHeight: quoteBody.implicitHeight + 36
            color: Theme.panel
            radius: 14
            Column {
                id: quoteBody
                anchors.centerIn: parent
                width: parent.width - 36
                spacing: 8
                DraftBadge { publication: view.block.publication ?? "" }
                Text {
                    width: parent.width
                    textFormat: Text.PlainText
                    text: "„" + view.block.text + "”"
                    color: Theme.text
                    font.pixelSize: 18
                    lineHeight: 1.2
                    wrapMode: Text.Wrap
                }
            }
        }
    }
}
