#include "Pictures.h"

#include <QFile>
#include <QGuiApplication>
#include <QJsonDocument>
#include <QJsonObject>
#include <QQmlApplicationEngine>
#include <QQuickStyle>
#include <QtNetwork>
#include <qrestaccessmanager.h>

// Tylko do testow
#ifdef HPS_TESTS
int testEdition(QObject *root, const QJsonObject &catalog);
#endif

int main(int argc, char **argv)
{
    QGuiApplication app(argc, argv);
//Opcja do podglądu draftów, tylko cele deweloperskie, należy ustawić opcję w CMake
#ifdef HPS_PREVIEW_DRAFTS
    constexpr bool draftPreview = true;
#else
    constexpr bool draftPreview = false;
#endif
    // Osobna nazwa apki do podglądu draftów - by zapobiec przypadkowemu wypuszczeniu niewłaściwego wariantu
    app.setApplicationName(draftPreview ? "Niezbędnik – szkice" : "Niezbędnik Harcerski");
    app.setOrganizationDomain("hpsgrupa.pl");
    QQuickStyle::setStyle("Basic");
    // wewnętrzne url dla offline zrzutu z CMS
    QFile file(":/offline/catalog.json");
    // wyrzuć błąd jeśli odczyt pliku nie wyjdzie
    if (!file.open(QIODevice::ReadOnly)) {
        qCritical() << file.errorString();
        return 1;
    }
    //Odczytaj json i zrzuć do struktury w C++
    const auto catalog = QJsonDocument::fromJson(file.readAll()).object();
    // Zapobieganie przypadkowemu załadowaniu draftowego jsona do wersji produkcyjnej
    if (catalog.value("preview").toBool() != draftPreview) {
        qCritical() << "Katalog Strapi nie odpowiada trybowi kompilacji.";
        return 1;
    }
    // Podstawowe sprawdzenie poprawności zrzutu, nie powinno przyjąć nic innego niż prawidłowy snapshot z cmsa
    if (catalog.value("version").toInt() != 1 || catalog.value("nodes").toObject().isEmpty()) {
        qCritical() << "Niepoprawny katalog treści";
        return 1;
    }

    QQmlApplicationEngine engine;
    // Własna klasa dostarczająca obrazy na potreby lepszej zgodności z motywem i dopasowaniem obrazów (zaokrąglenia itp)
    engine.addImageProvider("edition", new Pictures);
    // Zapodaje zaimportowany json z cmsa jako properties do silnika qml - wygodny dostęp do assetów  poziomu Qt quick
    if (draftPreview)
    {
        auto *qnam = new QNetworkAccessManager(&app);
        auto *reply = qnam->get(
            QNetworkRequest(QUrl("https://hpsgrupa.pl/catalog.json"))
        );
        QObject::connect(reply, &QNetworkReply::finished,
                         &engine, [reply, &engine]() {
                             reply->deleteLater();
                             if (reply->error() != QNetworkReply::NoError) {
                                 qCritical() << reply->errorString();
                                 QCoreApplication::exit(1);
                                 return;
                             }
                             const auto catalog = QJsonDocument::fromJson(reply->readAll());
                             if (!catalog.isObject()) {
                                 qCritical() << "Invalid catalog";
                                 QCoreApplication::exit(1);
                                 return;
                             }
                             engine.setInitialProperties({
                                 {"catalog", catalog.object().toVariantMap()}
                             });
                             engine.loadFromModule("HPS", "Main");
                         });
    }
    else
    {
        engine.setInitialProperties({{"catalog", catalog.toVariantMap()}});
        // Załaduj qml/Main.qml - główne okno
        engine.loadFromModule("HPS", "Main");
        if (engine.rootObjects().isEmpty())
            return 1;
#ifdef HPS_TESTS
        if (app.arguments().contains("--test-edition"))
            return testEdition(engine.rootObjects().first(), catalog);
#endif
    }
    return app.exec();
}
