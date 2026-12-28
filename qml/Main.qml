pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ApplicationWindow {
    id: root
    // var catalog pochodzi z main.cpp i jest jsonem pobranym z cms
    required property var catalog
    readonly property var activePage: stack.currentItem
    readonly property string currentTitle: activePage ? activePage.title : ""
    readonly property int depth: stack.depth
    readonly property bool preview: catalog.preview === true
    readonly property string publication: depth === 1 ? (catalog.homePublication ?? "")
                                                    : (activePage?.node?.publication ?? "")
    readonly property int reviewCount: catalog.nodes["_drafts"]?.children?.length ?? 0
    visible: true
    // Ustaw inną nazwę dla wersji ze szkicami by uniknąć przypadkowej publikacji
    title: preview ? "Niezbędnik Harcerski · Podgląd szkiców" : "Niezbędnik Harcerski"
    // TODO: Wywalić domyślne wymiary okna lub dostosować dla desktopu
    width: 430
    height: 800
    color: Theme.canvas

    function openNode(key: string) {
        const node = catalog.nodes[key]
        if (stack.busy || !node)
            return
        if (node.kind === "article")
            stack.push(article, { node: node })
        else
            stack.push(folder, { node: node })
    }
    function back() {
        if (stack.depth > 1 && !stack.busy)
            stack.pop()
    }
    onClosing: function(event) {
        if (Qt.platform.os === "android" && stack.depth > 1) {
            event.accepted = false
            back()
        }
    }
    Shortcut {
        sequences: ["Escape", "Alt+Left", "Back"]
        enabled: stack.depth > 1
        onActivated: root.back()
    }

    // ApplicationWindow applies the system safe area to contentItem, including this bar.
    ColumnLayout {
        anchors.fill: parent
        spacing: 0
        Rectangle {
            objectName: "previewBar"
            Layout.fillWidth: true
            visible: root.preview
            implicitHeight: Math.max(reviewButton.visible ? 44 : 30, previewText.implicitHeight + 10)
            color: Theme.draftSurface
            Text {
                id: previewText
                objectName: "previewText"
                anchors.verticalCenter: parent.verticalCenter
                x: Theme.gutter
                width: parent.width - 2 * x - (reviewButton.visible ? reviewButton.width : 0)
                text: root.publication === "draft" ? "PODGLĄD  ·  SZKIC"
                      : root.publication === "modified" ? "PODGLĄD  ·  NIEOPUBLIKOWANE ZMIANY"
                      : "PODGLĄD REDAKCYJNY"
                font.pixelSize: 12
                font.weight: Font.DemiBold
                color: Theme.draft
                wrapMode: Text.Wrap
            }
            Button {
                id: reviewButton
                objectName: "openDrafts"
                visible: root.depth === 1 && root.reviewCount > 0
                anchors.right: parent.right
                anchors.verticalCenter: parent.verticalCenter
                height: 44
                horizontalPadding: Theme.gutter
                text: "Szkice (" + root.reviewCount + ")  ›"
                Accessible.name: "Otwórz szkice i zmiany"
                onClicked: root.openNode("_drafts")
                background: Rectangle {
                    color: reviewButton.down || reviewButton.visualFocus ? Theme.hover : "transparent"
                }
                contentItem: Text {
                    text: reviewButton.text
                    font.pixelSize: 14
                    color: Theme.draft
                    font.weight: Font.DemiBold
                    verticalAlignment: Text.AlignVCenter
                }
            }
        }
        RowLayout {
            Layout.alignment: Qt.AlignHCenter
            Layout.fillWidth: true
            Layout.maximumWidth: Theme.maxWidth
            Layout.margins: Theme.gutter
            Layout.topMargin: 10
            Layout.bottomMargin: 10
            spacing: 12
            NavButton {
                objectName: "back"
                visible: stack.depth > 1
                text: "←"
                Accessible.name: "Wstecz"
                onClicked: root.back()
            }
            Text {
                Layout.fillWidth: true
                Layout.minimumHeight: 42
                text: root.currentTitle
                textFormat: Text.PlainText
                color: Theme.text
                font.pixelSize: stack.depth === 1 ? 23 : 17
                font.weight: Font.DemiBold
                verticalAlignment: Text.AlignVCenter
                wrapMode: Text.Wrap
                maximumLineCount: 3
                elide: Text.ElideRight
            }
            NavButton {
                objectName: "home"
                visible: stack.depth > 2
                text: "Start"
                onClicked: if (!stack.busy) stack.pop(null)
            }
        }
        Rectangle {
            Layout.fillWidth: true
            implicitHeight: 1
            color: Theme.line
        }
        StackView {
            id: stack
            objectName: "stack"
            Layout.fillWidth: true
            Layout.fillHeight: true
            clip: true
            initialItem: Home {
                catalog: root.catalog
                onChosen: key => root.openNode(key)
            }
        }
    }
    Component {
        id: folder
        Folder {
            catalog: root.catalog
            onChosen: key => root.openNode(key)
        }
    }
    Component {
        id: article
        Article {}
    }
}
