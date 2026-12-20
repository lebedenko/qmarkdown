#include "viewfixture.h"
#include <QGuiApplication>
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
    QGuiApplication application(argc, argv);
    QQmlEngine engine; QQmlComponent component(&engine);
    component.setData(R"(
import QtQuick
import QMarkdown 1.17
MarkdownView { width: 100; searchActive: true; mathEnabled: true; inlineMathEnabled: true; selectionEnabled: true; markdown: "A $x^2$ B\n\n$$\n\\frac{1}{2}\n$$" }
)", QUrl());
    QQuickWindow window; window.resize(120, 200);
    std::unique_ptr<QQuickItem> view(qobject_cast<QQuickItem *>(component.create()));
    if (!view) { qWarning() << component.errors(); return 1; }
    view->setParentItem(window.contentItem()); window.show();
    if (!QTest::qWaitFor([&] { return ready(view.get()) && view->property("contentHeight").toReal() > 0; })) return 90;
    QMetaObject::invokeMethod(view.get(), "selectAll");
    if (view->property("selectedText").toString() != QStringLiteral("A x^2 B\n\n\\frac{1}{2}\n")) return 4;
    if (view->property("mathAvailable").toBool() != bool(QMARKDOWN_EXPECT_MATH)) return 2;
    QMetaObject::invokeMethod(view.get(), "clearSelection");
    if (QMARKDOWN_EXPECT_MATH) {
        const auto source = view->property("contentHeight").toReal();
        if (source <= 0) return 5;
        view->setProperty("searchActive", false);
        if (!QTest::qWaitFor([&] { return ready(view.get()) && view->property("contentHeight").toReal() != source; })) return 3;
    }
    return 0;
}
