#include "Pictures.h"

#include <QImageReader>
#include <QPainter>
#include <QPainterPath>
#include <QRegularExpression>
#include <QSvgRenderer>

namespace {
// Lighten black line drawings without changing coloured badges or photographs.
bool darkMonochrome(const QImage &image)
{
    int dark = 0, light = 0;
    for (int y = 0; y < image.height(); ++y) {
        const auto *pixels = reinterpret_cast<const QRgb *>(image.constScanLine(y));
        for (int x = 0; x < image.width(); ++x) {
            const QRgb p = pixels[x];
            if (qAlpha(p) < 40)
                continue;
            if (qAbs(qRed(p) - qGreen(p)) + qAbs(qGreen(p) - qBlue(p)) > 18)
                return false;
            if (qGray(p) < 128)
                ++dark;
            else
                ++light;
        }
    }
    return dark > light;
}
}

QImage Pictures::requestImage(const QString &id, QSize *size, const QSize &requested)
{
    static const QRegularExpression allowed(R"(^(\d+)/([0-9a-f]{24}\.[a-z0-9]+)$)");
    const auto match = allowed.match(id);
    if (!match.hasMatch())
        return {};
    const int radius = match.captured(1).toInt();
    const QString file = ":/offline/media/" + match.captured(2);
    const int bound = qBound(32, requested.width(), 2400);
    const QSize limit(bound, bound);
    QImage image;
    if (file.endsWith(".svg")) {
        QSvgRenderer svg(file);
        if (!svg.isValid() || svg.defaultSize().isEmpty())
            return {};
        image = QImage(svg.defaultSize().scaled(limit, Qt::KeepAspectRatio), QImage::Format_ARGB32);
        image.fill(Qt::transparent);
        QPainter painter(&image);
        svg.render(&painter);
        painter.end();
        if (darkMonochrome(image)) {
            // Improve the contrast of subpixel strokes on small icons.
            for (int y = 0; y < image.height(); ++y) {
                auto *pixels = reinterpret_cast<QRgb *>(image.scanLine(y));
                for (int x = 0; x < image.width(); ++x) {
                    const auto p = pixels[x];
                    const int value = 255 - qGray(p);
                    pixels[x] = qRgba(value, value, value, qMin(255, qAlpha(p) * 2));
                }
            }
        }
    } else {
        QImageReader reader(file);
        reader.setAutoTransform(true);
        const auto original = reader.size();
        if (original.width() > bound || original.height() > bound)
            reader.setScaledSize(original.scaled(limit, Qt::KeepAspectRatio));
        image = reader.read();
    }
    if (size)
        *size = image.size();
    if (image.isNull() || radius <= 0)
        return image;
    QImage rounded(image.size(), QImage::Format_ARGB32_Premultiplied);
    rounded.fill(Qt::transparent);
    QPainter painter(&rounded);
    painter.setRenderHint(QPainter::Antialiasing);
    QPainterPath clip;
    clip.addRoundedRect(rounded.rect(), radius, radius);
    painter.setClipPath(clip);
    painter.drawImage(0, 0, image);
    return rounded;
}
