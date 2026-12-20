#pragma once

#include <QAccessible>
#include <QQuickItem>
#include <QQuickWindow>
#include <QtTest/QTest>

inline bool published(QObject *view)
{
    auto document = view->property("document").value<QObject *>();
    return document && !document->property("publicationPending").toBool();
}

inline bool ready(QQuickItem *view)
{
    return published(view) && view->property("contentHeightExact").toBool()
        && !view->property("layoutPending").toBool();
}

inline QString projection(QQuickItem *view)
{
    view->setProperty("selectionEnabled", true);
    QMetaObject::invokeMethod(view, "selectAll");
    const auto result = view->property("selectedText").toString();
    QMetaObject::invokeMethod(view, "clearSelection");
    view->setProperty("selectionEnabled", false);
    return result;
}

inline QStringList destinations(QQuickItem *view)
{
    QStringList result;
    for (auto item : view->childItems()) {
        auto root = QAccessible::queryAccessibleInterface(item);
        if (!root || root->role() != QAccessible::Document) continue;
        for (int i = 0; i < root->childCount(); ++i) {
            auto link = root->child(i);
            if (link && link->role() == QAccessible::Link && !link->text(QAccessible::Name).isEmpty())
                result.append(link->text(QAccessible::Value));
        }
    }
    return result;
}

inline QRect colorBounds(QQuickWindow &window, QColor color)
{
    const auto image = window.grabWindow();
    QRect result;
    for (int y = 0; y < image.height(); ++y)
        for (int x = 0; x < image.width(); ++x)
            if (image.pixelColor(x, y) == color) result |= QRect(x, y, 1, 1);
    return result;
}
