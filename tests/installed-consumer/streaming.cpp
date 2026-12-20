#include <QGuiApplication>
#include <QQmlComponent>
#include <QQmlEngine>
#include <QQuickItem>
#include <QtQml/QQmlExtensionPlugin>
#include <memory>
#include <QtTest/QTest>
#ifdef QMARKDOWN_STATIC
Q_IMPORT_QML_PLUGIN(QMarkdownPlugin)
#endif
int main(int argc, char **argv)
{
    QGuiApplication app(argc, argv); QQmlEngine engine; QQmlComponent component(&engine);
    component.setData(R"(
import QtQuick
import QMarkdown 1.18
MarkdownView {
    width: 240
    selectionEnabled: true
    property int sourceNotifications: 0
    property int navigationRequests: 0
    onMarkdownChanged: ++sourceNotifications
    onNavigationRequested: ++navigationRequests
    property string selected
    function check(step: int): bool {
        switch (step) {
        case 0:
            if (streamingEnabled) return false
            appendMarkdown("# First")
            return markdown === "# First" && sourceNotifications === 1
        case 1:
            if (headings.length !== 1) return false
            markdown = ""
            return true
        case 2:
            streamingEnabled = true
            appendMarkdown("# Stream\n\n")
            if (markdown !== "# Stream\n\n" || headings.length !== 0) return false
            flushMarkdown()
            return true
        case 3:
            if (headings.length !== 1) return false
            selectAll()
            selected = selectedText
            markdown += "growing snapshot"
            flushMarkdown()
            return selected.length > 0
        case 4:
            if (selectedText !== selected) return false
            appendMarkdown(" pending")
            markdown = "# Replacement"
            return true
        case 5:
            if (headings[0].title !== "Replacement") return false
            appendMarkdown(" complete")
            streamingEnabled = false
            return true
        }
        if (headings[0].title !== "Replacement complete") return false
        const notifications = sourceNotifications
        appendMarkdown("")
        markdown = markdown
        return sourceNotifications === notifications && navigationRequests === 0
    }
}
)", {});
    std::unique_ptr<QQuickItem> view(qobject_cast<QQuickItem *>(component.create()));
    if (!view) { qWarning() << component.errorString(); return 1; }
    auto *document = view->property("document").value<QObject *>();
    for (int step = 0; step <= 6; ++step) {
        bool result = false;
        if (!QMetaObject::invokeMethod(view.get(), "check", Q_RETURN_ARG(bool, result), Q_ARG(int, step))
            || !result) return 10 + step;
        if (document && !QTest::qWaitFor([&] { return !document->property("publicationPending").toBool(); }))
            return 20 + step;
    }
    QCoreApplication::processEvents();
    return view->property("navigationRequests").toInt() == 0 ? 0 : 3;
}
