#pragma once
#include <QQuickImageProvider>

// All images come from :/offline/media. The provider has no URL or file-system fallback.
class Pictures final : public QQuickImageProvider
{
public:
    Pictures() : QQuickImageProvider(QQuickImageProvider::Image) {}
    QImage requestImage(const QString &id, QSize *size, const QSize &requestedSize) override;
};
