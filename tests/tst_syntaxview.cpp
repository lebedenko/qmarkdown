#include "syntaxfixture.h"
#include "private/documentsurface.h"
#include "markdownstyle.h"
#include "syntaxhighlightingprovider.h"
#include <QQmlProperty>
#include <QQmlComponent>
#include <QQmlEngine>
#include <QQuickItem>
#include <QQuickWindow>
#include <QSignalSpy>
#include <QElapsedTimer>
#include <QtTest/QTest>
#include <QtQml/QQmlExtensionPlugin>
#include <memory>
#ifdef QMARKDOWN_STATIC
Q_IMPORT_QML_PLUGIN(QMarkdownPlugin)
#endif
#ifdef QMARKDOWN_VIEWER_SOURCE
void qml_register_types_QMarkdownViewer_Tools();
#endif
class SyntaxViewTest : public QObject {
    Q_OBJECT
    static std::unique_ptr<QQuickItem> create(QQmlEngine &engine);
    static QQuickItem *named(QQuickItem *root, const QString &name) {
        for (auto *child : root->childItems()) {
            if (child->objectName() == name && child->isVisible()) return child;
            if (auto *found = named(child, name)) return found;
        }
        return nullptr;
    }
    static bool settled(QQuickItem *view)
    {
        auto surface = view->findChild<QMarkdownPrivate::DocumentSurface *>();
        if (!surface || !surface->coordinator()) return false;
        return !surface->coordinator()->document()->publicationPending() && surface->exact() && surface->complete();
    }
    static int magentaPixels(QQuickWindow *window)
    {
        const auto image = window->grabWindow();
        int count = 0;
        for (int y = 0; y < image.height(); ++y)
            for (int x = 0; x < image.width(); ++x) {
                const auto pixel = image.pixelColor(x, y);
                if (pixel.red() > 180 && pixel.blue() > 180 && pixel.green() < 120) ++count;
            }
        return count;
    }
private slots:
    void streamedItemIdentity() {
        QQmlEngine engine; auto view = create(engine); QVERIFY(view);
        QQuickWindow window; view->setParentItem(window.contentItem()); window.resize(300, 300); window.show();
        SyntaxHighlightingProvider provider;
        QList<QPointer<SyntaxHighlightingRequest>> pending;
        connect(&provider, &SyntaxHighlightingProvider::highlightRequested, &provider,
            [&](auto *request) { if (request->language() == "host") pending.append(request); });
        view->setProperty("syntaxHighlightingProvider", QVariant::fromValue(&provider));
        view->setProperty("streamingEnabled", true);
        view->setProperty("markdown", "```host\nfirst\n");
        QTRY_COMPARE(syntaxRequests(view.get()).size(), 1);
        QPointer<QMarkdownPrivate::SyntaxRequest> original = syntaxRequests(view.get()).first();
        QTRY_COMPARE(pending.size(), 1);
        pending[0]->complete(engine.evaluate("[{start:0,length:5,role:0}]"));
        QTRY_VERIFY(!syntaxColors(view.get()).isEmpty());
        const auto ranges = syntaxColors(view.get());
        for (int i = 0; i < 3; ++i) {
            QVERIFY(QMetaObject::invokeMethod(view.get(), "appendMarkdown", Q_ARG(QString, QString("next\n"))));
            QVERIFY(QMetaObject::invokeMethod(view.get(), "flushMarkdown"));
            QTRY_COMPARE(pending.size(), i + 2);
            QVERIFY(original);
            QCOMPARE(syntaxRequests(view.get()).value(0), original.data());
            QCOMPARE(syntaxColors(view.get()), ranges);
        }
        pending.last()->complete(engine.evaluate("[]"));
        QTRY_VERIFY(syntaxColors(view.get()).isEmpty());
        QVERIFY(original);
        QCOMPARE(syntaxRequests(view.get()).value(0), original.data());
        QVERIFY(QMetaObject::invokeMethod(view.get(), "appendMarkdown", Q_ARG(QString, QString("last\n"))));
        QVERIFY(QMetaObject::invokeMethod(view.get(), "flushMarkdown"));
        QTRY_COMPARE(pending.size(), 5);
        pending.last()->decline();
        QTest::qWait(30);
        QVERIFY(original);
        QCOMPARE(syntaxRequests(view.get()).value(0), original.data());
    }
#ifdef QMARKDOWN_VIEWER_SOURCE
    void initTestCase() { qml_register_types_QMarkdownViewer_Tools(); }
    void playgroundSyntax()
    {
        QQmlEngine engine;
        QQmlComponent component(&engine, QUrl::fromLocalFile(QStringLiteral(QMARKDOWN_VIEWER_SOURCE)));
        QVERIFY2(component.isReady(), qPrintable(component.errorString()));
        std::unique_ptr<QObject> object(component.create());
        auto *window = qobject_cast<QQuickWindow *>(object.get()); QVERIFY(window);
        auto *preview = window->findChild<QQuickItem *>("preview"); QVERIFY(preview);
        for (const char *option : {"selectionEnabled", "mathEnabled", "gfmEnabled", "taskIndicatorsReplaceBullets",
                                   "codeBlockLineNumbersVisible", "codeBlockHeightLimitEnabled", "syntaxHighlightingEnabled"})
            QVERIFY2(preview->property(option).toBool(), option);
        QVERIFY(preview->property("taskIndicator").value<QQmlComponent *>());
        auto *style = preview->property("style").value<QObject *>(); QVERIFY(style);
        QCOMPARE(style->property("preset").toInt(), int(MarkdownStyle::PolishedDark));
        QVERIFY(style->property("linkUnderline").toBool());
        QVERIFY(QQmlProperty::read(style, "headings.h1.separatorVisible").toBool());
        window->setProperty("sampleKey", "syntax");
        auto *toggle = window->findChild<QObject *>("syntaxToggle"); QVERIFY(toggle);
        auto *dark = window->findChild<QObject *>("syntaxDarkToggle"); QVERIFY(dark);
        const bool available = preview->property("syntaxHighlightingAvailable").toBool();
        QCOMPARE(toggle->property("enabled").toBool(), available);
        QVERIFY(toggle->property("checked").toBool());
        QVERIFY(dark->property("checked").toBool());
        dark->setProperty("checked", false);
        toggle->setProperty("checked", true);
        auto colors = [&] { return syntaxColors(preview); };
        if (available) {
            QTRY_VERIFY(!colors().isEmpty());
            const auto light = colors();
            dark->setProperty("checked", true);
            QTRY_VERIFY(colors() != light);
            QTRY_VERIFY(!window->grabWindow().isNull());
            auto *theme = preview->property("syntaxTheme").value<QObject *>(); QVERIFY(theme);
            theme->setProperty("keywordColor", QColor(Qt::magenta));
            QTRY_VERIFY(magentaPixels(window) > 5);
        } else {
            QVERIFY(colors().isEmpty());
        }
        auto *providerToggle = window->findChild<QObject *>("providerToggle"); QVERIFY(providerToggle);
        providerToggle->setProperty("checked", true);
        toggle->setProperty("checked", true);
        window->setProperty("sampleKey", "providers");
        QTRY_VERIFY(toggle->property("enabled").toBool());
        QTRY_VERIFY(!colors().isEmpty());
        QVERIFY(preview->property("syntaxHighlightingProvider").value<QObject *>());
    }
#endif
    void publicDefaults() {
        QQmlEngine engine; QQmlComponent c(&engine);
        c.setData("import QtQuick; import QMarkdown 1.11; MarkdownView {}", {});
        std::unique_ptr<QObject> view(c.create()); QVERIFY2(view, qPrintable(c.errorString()));
        QCOMPARE(view->property("syntaxHighlightingEnabled").toBool(), false);
        QCOMPARE(view->property("syntaxHighlightingAvailable").toBool(), bool(QMARKDOWN_EXPECT_SYNTAX));
        QVERIFY(view->property("syntaxTheme").value<QObject *>());
    }
    void colorsThemeAndSource() {
        QQmlEngine engine; auto view = create(engine); QVERIFY(view);
        QQuickWindow window; view->setParentItem(window.contentItem()); window.resize(240, 240); window.show();
        const bool available = view->property("syntaxHighlightingAvailable").toBool();
        if (!available) {
            QTRY_VERIFY(!syntaxRequests(view.get()).isEmpty());
            QVERIFY(syntaxColors(view.get()).isEmpty());
            return;
        }
        QTRY_VERIFY(!syntaxColors(view.get()).isEmpty());
        QTRY_VERIFY(settled(view.get()));
        QCOMPARE(syntaxRequests(view.get()).first()->source(), "const int count = 42;\n");
        QTRY_VERIFY(magentaPixels(&window) > 5);
        QVERIFY(QMetaObject::invokeMethod(view.get(), "magentaTheme"));
        QTRY_VERIFY(syntaxColors(view.get()).constLast().toMap().value("color").value<QColor>() == QColor(Qt::magenta));
        QVERIFY(QMetaObject::invokeMethod(view.get(), "resetTheme"));
        QTRY_VERIFY(syntaxColors(view.get()).constFirst().toMap().value("color").value<QColor>() != QColor(Qt::magenta));
        QObject *fallback = view->property("syntaxTheme").value<QObject *>();
        QVERIFY(QMetaObject::invokeMethod(view.get(), "temporaryTheme"));
        QTRY_COMPARE(view->property("syntaxTheme").value<QObject *>(), fallback);
        view->setProperty("selectionEnabled", true); QVERIFY(QMetaObject::invokeMethod(view.get(), "selectAll"));
        QVERIFY(view->property("selectedText").toString().contains("const int count = 42;"));
        view->setProperty("searchActive", true); view->setProperty("searchQuery", "count");
        QTRY_COMPARE(view->property("searchResultCount").toInt(), 1);
        QTRY_VERIFY(settled(view.get()) && !syntaxColors(view.get()).isEmpty());
        view->setProperty("markdown", "```unknown\nconst int other = 7;\n```");
        QTRY_VERIFY(settled(view.get()) && syntaxColors(view.get()).isEmpty());
    }
    void layoutFallbacksAndExactCopy() {
        QQmlEngine engine; auto view = create(engine); QVERIFY(view);
        QQuickWindow window; view->setParentItem(window.contentItem()); window.resize(300, 300); window.show();
        const QString code = "\tconst char *s = \"😀é\";  \n\n";
        view->setProperty("markdown", "> ```cpp extra\n> " + QString(code).replace("\n", "\n> ") + "```\n");
        if (view->property("syntaxHighlightingAvailable").toBool()) {
            QTRY_VERIFY(settled(view.get()) && !syntaxColors(view.get()).isEmpty());
            const auto height = view->property("contentHeight").toReal();
            QVERIFY(height > 0);
            view->setProperty("syntaxHighlightingEnabled", false);
            QTRY_VERIFY(settled(view.get()) && syntaxColors(view.get()).isEmpty());
            QCOMPARE(view->property("contentHeight").toReal(), height);
        }
        QTRY_VERIFY(!syntaxRequests(view.get()).isEmpty());
        view->setProperty("selectionEnabled", true);
        QMetaObject::invokeMethod(view.get(), "selectAll");
        QVERIFY(view->property("selectedText").toString().contains(code));
        QSignalSpy copy(view.get(), SIGNAL(copyRequested(QString)));
        QMetaObject::invokeMethod(view.get(), "requestCopy");
        QCOMPARE(copy.size(), 1); QVERIFY(copy.first().first().toString().contains(code));
        view->setProperty("markdown", "```cpp\n```\n");
        QTRY_VERIFY(view->property("contentHeight").toReal() > 0);
        view->setProperty("markdown", "```\nint n = 42;\n```\n");
        QCoreApplication::processEvents();
        QTRY_VERIFY(settled(view.get()) && syntaxColors(view.get()).isEmpty());
    }
    void advisoryPerformance() {
        QQmlEngine engine; auto view = create(engine); QVERIFY(view);
        QQuickWindow window; view->setParentItem(window.contentItem()); window.resize(300, 300); window.show();
        if (!view->property("syntaxHighlightingAvailable").toBool()) return;
        QString document;
        for (int i = 0; i < 40; ++i) document += QString("```cpp\nconst int value%1 = %1;\n```\n\n").arg(i);
        QElapsedTimer timer; timer.start();
        view->setProperty("markdown", document);
        QTRY_VERIFY(settled(view.get()) && !syntaxColors(view.get()).isEmpty());
        const auto dozens = timer.elapsed();
        timer.restart();
        view->setProperty("markdown", "```cpp\n" + QString("int n = 42;\n").repeated(4000) + "```\n");
        QTRY_VERIFY(settled(view.get()));
        QTRY_VERIFY(view->property("contentHeight").toReal() > 0);
        const auto large = timer.elapsed();
        timer.restart();
        for (int i = 0; i < 100; ++i) view->setProperty("markdown", QString("```js\nconst n = %1;\n```\n").arg(i));
        QTRY_VERIFY(settled(view.get()) && !syntaxColors(view.get()).isEmpty());
        const auto replacements = timer.elapsed();
        timer.restart();
        for (int i = 0; i < 100; ++i) view->property("syntaxTheme").value<QObject *>()->setProperty("preset", i % 2);
        qInfo() << "Advisory milliseconds: 40 blocks first result" << dozens << "large block initial layout" << large
                << "100 replacements" << replacements << "100 palette assignments" << timer.elapsed();
    }
    void customPrecedenceAndFallback() {
        QQmlEngine engine; auto view = create(engine); QVERIFY(view);
        QQuickWindow window; view->setParentItem(window.contentItem()); window.resize(300, 300); window.show();
        QVERIFY(QMetaObject::invokeMethod(view.get(), "useCustom"));
        QTRY_VERIFY(named(view.get(), "customVisual"));
        QTRY_VERIFY(syntaxColors(view.get()).isEmpty());
        view->setProperty("searchActive", true);
        if (view->property("syntaxHighlightingAvailable").toBool()) QTRY_VERIFY(settled(view.get()) && !syntaxColors(view.get()).isEmpty());
        view->setProperty("searchActive", false);
        QTRY_VERIFY(named(view.get(), "customVisual"));
        QVERIFY(QMetaObject::invokeMethod(view.get(), "clearCustom"));
        if (view->property("syntaxHighlightingAvailable").toBool()) QTRY_VERIFY(settled(view.get()) && !syntaxColors(view.get()).isEmpty());
        view->setProperty("markdown", "    const int count = 42;\n");
        QTRY_VERIFY(settled(view.get()) && syntaxColors(view.get()).isEmpty());
    }
};
std::unique_ptr<QQuickItem> SyntaxViewTest::create(QQmlEngine &engine) {
        QQmlComponent component(&engine);
        component.setData(R"(
import QtQuick
import QMarkdown 1.11
MarkdownView {
    id: root
    width: 180
    syntaxHighlightingEnabled: true
    syntaxTheme: SyntaxTheme { keywordColor: "#ff00ff"; typeColor: "#ff00ff" }
    markdown: "```CPP extra fields\nconst int count = 42;\n```"
    property Component custom: Component {
        Item { objectName: "customVisual"; required property string codeText; required property string infoString; required property string language; required property var markdownStyle; implicitHeight: 37 }
    }
    function useCustom() { fencedBlockRenderers = { CPP: custom } }
    function clearCustom() { fencedBlockRenderers = {} }
    function resetTheme() { syntaxTheme = null }
    function darkTheme() { syntaxTheme.preset = SyntaxTheme.Dark }
    function magentaTheme() { syntaxTheme.numberColor = "#ff00ff" }
    function temporaryTheme() { let t = Qt.createQmlObject('import QMarkdown 1.11; SyntaxTheme { preset: SyntaxTheme.Dark }', root); syntaxTheme = t; t.destroy() }
}
)", {});
        auto result = std::unique_ptr<QQuickItem>(qobject_cast<QQuickItem *>(component.create()));
        if (!result) qWarning() << component.errorString();
        return result;
    }

QTEST_MAIN(SyntaxViewTest)
#include "tst_syntaxview.moc"
