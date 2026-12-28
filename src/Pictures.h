#pragma once
#include <QQuickImageProvider>

// Obrazki tylko z :/offline/media. Klasa nie podaje zapasowego url
class Pictures final : public QQuickImageProvider
{
public:
    Pictures() : QQuickImageProvider(QQuickImageProvider::Image) {}
    QImage requestImage(const QString &id, QSize *size, const QSize &requestedSize) override;
};
