#pragma once
#include "private/syntaxhighlighter.h"
#include <QQuickItem>

// Dynamically hosted components can have different visual and QObject parents.
inline QList<QMarkdownPrivate::SyntaxRequest *> syntaxRequests(QQuickItem *root)
{
    auto result = root->findChildren<QMarkdownPrivate::SyntaxRequest *>(Qt::FindDirectChildrenOnly);
    for (auto child : root->childItems()) result.append(syntaxRequests(child));
    return result;
}

inline QVariantList syntaxColors(QQuickItem *root)
{
    QVariantList result;
    for (auto request : syntaxRequests(root))
        if (request->enabled()) result.append(request->ranges());
    return result;
}
