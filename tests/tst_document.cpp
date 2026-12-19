#include "markdowndocument.h"
#include <QtTest>
#include <QQmlComponent>
#include <QQmlEngine>
#include <QQuickItem>
#include <QQuickWindow>
#ifdef QMARKDOWN_STATIC
#include <QtQml/QQmlExtensionPlugin>
Q_IMPORT_QML_PLUGIN(QMarkdownPlugin)
#endif

class DocumentTest : public QObject {
    Q_OBJECT
private slots:
    void publication()
    {
        MarkdownDocument document;
        document.setMarkdown("# Heading\n\nParagraph");
        QVERIFY(document.publicationPending());
        QCOMPARE(document.revision(), 0u);
        QTRY_VERIFY(!document.publicationPending());
        auto snapshot = document.snapshot();
        QCOMPARE(snapshot->blocks.size(), 2);
        QCOMPARE(snapshot->presentation.text, QString("Heading\n\nParagraph"));
        QVERIFY(snapshot->blocks.first().identity != 0);
        document.setStreamingEnabled(true);
        document.appendMarkdown(" continued");
        document.flushMarkdown();
        QTRY_VERIFY(!document.publicationPending());
        QCOMPARE(document.snapshot()->blocks.first().identity, snapshot->blocks.first().identity);
        QCOMPARE(document.snapshot()->blocks.last().identity, snapshot->blocks.last().identity);
        QCOMPARE(snapshot->blocks.last().text, QString("Paragraph"));
        QCOMPARE(document.snapshot()->blocks.last().text, QString("Paragraph continued"));
    }
    void streamingReferences()
    {
        MarkdownDocument document;
        document.setStreamingEnabled(true);
        document.setMarkdown("[label][reference]\n\n");
        document.flushMarkdown();
        QTRY_VERIFY(!document.publicationPending());
        const auto original = document.snapshot();
        QVERIFY(original->blocks.first().links.isEmpty());
        document.appendMarkdown("[reference]: https://example.com\n");
        document.flushMarkdown();
        QTRY_VERIFY(!document.publicationPending());
        const auto updated = document.snapshot();
        QCOMPARE(updated->blocks.first().identity, original->blocks.first().identity);
        QCOMPARE(updated->blocks.first().links.first().destination, QString("https://example.com"));
        QCOMPARE(updated->presentation.blocks.first().identity, original->blocks.first().identity);
    }
    void obsoleteGeneration()
    {
        MarkdownDocument document;
        document.setMarkdown(QString(100000, u'x'));
        document.setMarkdown("~~latest~~");
        document.setGfmEnabled(true);
        QTRY_VERIFY(!document.publicationPending());
        QCOMPARE(document.snapshot()->source, QString("~~latest~~"));
        QCOMPARE(document.snapshot()->blocks.first().text, QString("latest"));
        QCOMPARE(document.revision(), 3u);
    }
    void sharedViews()
    {
        QQmlEngine engine;
        QQmlComponent component(&engine);
        component.setData("import QtQuick\nimport QMarkdown\n"
            "Item { MarkdownDocument { id: shared; markdown: '# Shared' } "
            "MarkdownView { objectName: 'first'; width: 200; document: shared; selectionEnabled: true } "
            "MarkdownView { objectName: 'second'; width: 400; document: shared; selectionEnabled: true } }", {});
        QVERIFY2(component.isReady(), qPrintable(component.errorString()));
        std::unique_ptr<QObject> root(component.create());
        QVERIFY(root);
        auto *first = root->findChild<QObject *>("first");
        auto *second = root->findChild<QObject *>("second");
        QVERIFY(first && second);
        auto *document = root->findChild<MarkdownDocument *>();
        QVERIFY(document);
        QTRY_VERIFY(!document->publicationPending());
        for (auto *view : {first, second}) {
            QVERIFY(QMetaObject::invokeMethod(view, "selectAll"));
            QCOMPARE(view->property("selectedText").toString(), QString("Shared"));
        }
        document->setMarkdown("Replacement");
        QTRY_VERIFY(!document->publicationPending());
        for (auto *view : {first, second}) {
            QVERIFY(QMetaObject::invokeMethod(view, "selectAll"));
            QCOMPARE(view->property("selectedText").toString(), QString("Replacement"));
        }
    }
    void reader()
    {
        QQmlEngine engine;
        QQmlComponent component(&engine);
        component.setData("import QMarkdown\nMarkdownReader { width: 200; height: 100; "
            "view.document: MarkdownDocument { markdown: 'hello' } }", {});
        QVERIFY2(component.isReady(), qPrintable(component.errorString()));
        std::unique_ptr<QObject> object(component.create());
        QVERIFY(object);
        auto *item = qobject_cast<QQuickItem *>(object.get());
        QVERIFY(item);
        QQuickWindow window;
        window.resize(200, 100);
        item->setParentItem(window.contentItem());
        window.show();
        QTRY_VERIFY(object->property("contentHeight").toDouble() > 0);
        item->setParentItem(nullptr);
    }
    void qmlImport()
    {
        QQmlEngine engine;
        QQmlComponent component(&engine);
        component.setData("import QMarkdown\nMarkdownDocument { markdown: 'hello' }", {});
        QVERIFY2(component.isReady(), qPrintable(component.errorString()));
        std::unique_ptr<QObject> object(component.create());
        QVERIFY(object);
        QTRY_VERIFY(!object->property("publicationPending").toBool());
        QCOMPARE(object->property("revision").toULongLong(), 1u);
    }
};
QTEST_MAIN(DocumentTest)
#include "tst_document.moc"
