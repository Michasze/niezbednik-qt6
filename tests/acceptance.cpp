// The supplied snapshot has a fixed navigation test. Online previews use the live draft index.
#include "../src/Pictures.h"
#include <QDir>
#include <QJsonArray>
#include <QJsonObject>
#include <QQuickItem>
#include <QQuickWindow>
#include <QTest>

namespace {
QQuickItem *findVisible(QQuickItem *item, const QString &name)
{
    if (!item || !item->isVisible())
        return nullptr;
    if (item->objectName() == name)
        return item;
    for (auto *child : item->childItems())
        if (auto *found = findVisible(child, name))
            return found;
    return nullptr;
}
}

#define CHECK(c) do { if (!(c)) { qCritical() << "Failed at" << __LINE__ << #c; return 1; } } while (false)

int testEdition(QObject *root, const QJsonObject &catalog)
{
    auto *window = qobject_cast<QQuickWindow *>(root);
    CHECK(window && QTest::qWaitForWindowExposed(window));
    Pictures provider;
    const auto files = catalog.value("files").toObject();
    CHECK(!files.isEmpty());
    for (const auto &path : files.keys()) {
        const auto image = provider.requestImage("0/" + path.section('/', -1), nullptr, QSize(320, 320));
        if (image.isNull())
            qCritical() << path;
        CHECK(!image.isNull());
    }
    const auto find = [&](const QString &name) { return findVisible(window->contentItem(), name); };
    const auto click = [&](const QString &name) {
        auto *button = find(name);
        if (!button || !button->isEnabled()) {
            qCritical() << "Missing or disabled:" << name;
            return false;
        }
        const auto pt = button->mapToScene(button->boundingRect().center()).toPoint();
        if (!QRect({}, window->size()).contains(pt))
            return false;
        QTest::mouseClick(window, Qt::LeftButton, Qt::NoModifier, pt);
        QTest::qWait(550);
        return true;
    };
    const auto title = [&] { return root->property("currentTitle").toString(); };
    const auto capture = [&](const QString &name) {
        const auto folder = qEnvironmentVariable("HPS_TEST_SHOTS");
        if (!folder.isEmpty())
            window->grabWindow().save(QDir(folder).filePath(name + ".png"));
    };
    window->resize(390, 844);
    QTest::qWait(400);
    capture("home");
    CHECK(title() == "Niezbędnik Harcerski");
    if (catalog.value("preview").toBool()) {
        CHECK(find("previewBar"));
        const auto nodes = catalog.value("nodes").toObject();
        const auto drafts = nodes.value("_drafts").toObject().value("children").toArray();
        if (drafts.isEmpty()) {
            CHECK(!find("openDrafts"));
            qInfo() << "Preview active, no drafts.";
            return 0;
        }
        CHECK(click("openDrafts"));
        CHECK(title() == "Szkice i zmiany");
        capture("preview-list");
        const QString key = drafts.first().toString();
        const auto entry = nodes.value(key).toObject();
        CHECK(find("rowBadge:" + key));
        CHECK(click("open:" + entry.value("title").toString()));
        CHECK(title() == entry.value("title").toString());
        CHECK(find("previewText"));
        const auto label = find("previewText")->property("text").toString();
        if (entry.value("publication") == "draft")
            CHECK(label.contains("SZKIC"));
        if (entry.value("publication") == "modified")
            CHECK(label.contains("ZMIANY"));
        if (entry.value("kind") == "article")
            CHECK(find("reading:0"));
        capture("preview-item");
        window->resize(844, 390);
        QTest::qWait(350);
        CHECK(find("previewBar"));
        capture("preview-landscape");
        CHECK(click("home"));
        CHECK(root->property("depth").toInt() == 1);
        qInfo() << "Preview and draft navigation OK:" << drafts.size() << "entries";
        return 0;
    }
    CHECK(!find("previewBar") && !find("openDrafts"));
    CHECK(!catalog.value("nodes").toObject().contains("_drafts"));
    CHECK(click("open:Historia"));
    capture("history");
    CHECK(title() == "Historia");
    CHECK(click("open:Postacie"));
    CHECK(click("open:Robert Baden-Powell"));
    CHECK(title() == "Robert Baden-Powell");
    capture("biography");
    CHECK(find("reading:0") && find("reading:0")->property("contentHeight").toReal() > 800);
    CHECK(click("back"));
    CHECK(title() == "Postacie");
    QTest::keyClick(window, Qt::Key_Escape);
    QTest::qWait(550);
    CHECK(title() == "Historia");
    CHECK(click("open:Harcerstwo Związku Narodowego Polskiego"));
    CHECK(title() == "Harcerstwo Związku Narodowego Polskiego");
    capture("article");
    CHECK(click("next"));
    CHECK(find("reading:1") && qAbs(find("reading:1")->mapToScene(QPointF()).x()) < 2);
    window->resize(844, 390);
    QTest::qWait(350);
    capture("landscape");
    CHECK(click("next"));
    CHECK(find("reading:2") && qAbs(find("reading:2")->mapToScene(QPointF()).x()) < 2);
    CHECK(click("prev"));
    CHECK(click("tab:0"));
    CHECK(qAbs(find("reading:0")->mapToScene(QPointF()).x()) < 2);
    CHECK(click("home"));
    CHECK(root->property("depth").toInt() == 1);
    window->resize(390, 844);
    QTest::qWait(400);
    CHECK(click("open:Pomysły na zbiórki"));
    CHECK(click("open:Harcerska geoskrytka"));
    capture("blocks");
    CHECK(find("reading:0") && find("reading:0")->property("contentHeight").toReal() > 900);
    CHECK(click("home"));
    CHECK(click("open:Cytaty"));
    capture("quotes");
    CHECK(find("quoteText"));
    const auto before = find("quoteText")->property("text").toString();
    CHECK(click("draw"));
    CHECK(before != find("quoteText")->property("text").toString());
    CHECK(click("open:Robert Baden-Powell"));
    CHECK(title() == "Robert Baden-Powell");
    CHECK(click("home"));
    CHECK(click("open:Szyfry"));
    CHECK(title() == "Szyfry");
    CHECK(click("back"));
    CHECK(root->property("depth").toInt() == 1);
    qInfo() << "Offline navigation and media OK:" << files.size() << "images";
    return 0;
}
