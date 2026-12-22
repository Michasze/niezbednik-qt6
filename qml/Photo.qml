import QtQuick

Image {
    id: photo
    required property string asset
    property int corners: 0
    property int resolution: Math.ceil(Math.max(32, width) * Screen.devicePixelRatio)
    source: asset ? "image://edition/" + Math.round(corners * Screen.devicePixelRatio)
                    + "/" + asset.split("/").pop() : ""
    sourceSize.width: resolution
    fillMode: Image.PreserveAspectFit
    smooth: true
    asynchronous: true
    mipmap: true
    Text {
        visible: photo.status === Image.Error
        anchors.centerIn: parent
        color: Theme.muted
        text: "Brak obrazu"
        font.pixelSize: 13
    }
}
