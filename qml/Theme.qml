pragma Singleton
import QtQuick

QtObject {
    readonly property color canvas: "#0d1516"
    readonly property color panel: "#192526"
    readonly property color hover: "#213334"
    readonly property color line: "#314342"
    readonly property color accent: "#9ce5bc"
    readonly property color draft: "#ffd386"
    readonly property color draftSurface: "#473720"
    function publicationLabel(publication: string, hasDrafts: bool): string {
        if (publication === "draft")
            return "Szkic"
        if (publication === "modified")
            return "Zmiany"
        return hasDrafts ? "Zawiera szkice" : ""
    }
    readonly property color text: "#f0f5f2"
    readonly property color muted: "#adc1bb"
    readonly property int gutter: 16
    readonly property int maxWidth: 860
    readonly property int body: 17
}
