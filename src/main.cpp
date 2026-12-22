#include "Pictures.h"

#include <QFile>
#include <QGuiApplication>
#include <QJsonDocument>
#include <QJsonObject>
#include <QQmlApplicationEngine>
#include <QQuickStyle>

#ifdef HPS_TESTS
int testEdition(QObject *root, const QJsonObject &catalog);
#endif

int main(int argc, char **argv)
{
    QGuiApplication app(argc, argv);
#ifdef HPS_PREVIEW_DRAFTS
    constexpr bool draftPreview = true;
#else
    constexpr bool draftPreview = false;
#endif
    app.setApplicationName(draftPreview ? "Niezbędnik – szkice" : "Niezbędnik Harcerski");
    app.setOrganizationDomain("hpsgrupa.pl");
    QQuickStyle::setStyle("Basic");

    QFile file(":/offline/catalog.json");
    if (!file.open(QIODevice::ReadOnly)) {
        qCritical() << file.errorString();
        return 1;
    }
    const auto catalog = QJsonDocument::fromJson(file.readAll()).object();
    if (catalog.value("preview").toBool() != draftPreview) {
        qCritical() << "Katalog Strapi nie odpowiada trybowi kompilacji.";
        return 1;
    }
    if (catalog.value("version").toInt() != 1 || catalog.value("nodes").toObject().isEmpty()) {
        qCritical() << "Niepoprawny katalog treści";
        return 1;
    }

    QQmlApplicationEngine engine;
    engine.addImageProvider("edition", new Pictures);
    engine.setInitialProperties({{"catalog", catalog.toVariantMap()}});
    engine.loadFromModule("HPS", "Main");
    if (engine.rootObjects().isEmpty())
        return 1;
#ifdef HPS_TESTS
    if (app.arguments().contains("--test-edition"))
        return testEdition(engine.rootObjects().first(), catalog);
#endif
    return app.exec();
}
