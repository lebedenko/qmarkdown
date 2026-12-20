#include "viewfixture.h"
#include <QGuiApplication>
#include <QAccessible>
#include <QQmlComponent>
#include <QQmlEngine>
#include <QQuickItem>
#include <QQuickWindow>
#include <QElapsedTimer>
#include <QThread>
#include <QtQml/QQmlExtensionPlugin>
#include <memory>
#ifdef QMARKDOWN_STATIC
Q_IMPORT_QML_PLUGIN(QMarkdownPlugin)
#endif
int main(int argc, char **argv) {
    QGuiApplication app(argc, argv); QAccessible::setActive(true);
    QQmlEngine engine; QQmlComponent component(&engine);
    component.setData(R"QML(
import QtQuick
import QMarkdown 1.17
MarkdownView {
    width: 280; footnotesEnabled: true; selectionEnabled: true
    markdown: "A[^n] B[^n]\n\n[^n]: Note"
}
)QML", {});
    QQuickWindow window; window.resize(300, 180);
    std::unique_ptr<QQuickItem> view(qobject_cast<QQuickItem *>(component.create()));
    if (!view) { qWarning() << component.errors(); return 1; }
    view->setParentItem(window.contentItem()); window.show();
    if (!QTest::qWaitFor([&] { return ready(view.get()); })) return 90;
    QMetaObject::invokeMethod(view.get(), "selectAll");
    if (view->property("selectedText").toString() != QStringLiteral("A[1] B[1]\n\n1. Note")) return 2;
    bool found = false;
    if (!QMetaObject::invokeMethod(view.get(), "navigateToFragment", Q_RETURN_ARG(bool, found), Q_ARG(QString, "#fn-1")) || !found) return 3;
    const auto links = destinations(view.get());
    if (links.size() != 4 || links.count("#fn-1") != 2) return 4;
    for (const auto &destination : links)
        if (!destination.startsWith("#fn")) return 5;
    return 0;
}
