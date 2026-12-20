#include "viewfixture.h"
#include <QGuiApplication>
#include <QQmlComponent>
#include <QQmlEngine>
#include <QQuickItem>
#include <QElapsedTimer>
#include <QtTest/QTest>
#include <QtQml/QQmlExtensionPlugin>
#include <memory>
#ifdef QMARKDOWN_STATIC
Q_IMPORT_QML_PLUGIN(QMarkdownPlugin)
#endif
int main(int argc, char **argv)
{
    QGuiApplication app(argc, argv);
    QQmlEngine engine; QQmlComponent component(&engine);
    component.setData(R"(
import QtQuick
import QMarkdown 1.17
MarkdownView {
    width: 300
    markdown: "```cpp\nconst int n = 42;\n```"
    syntaxHighlightingEnabled: true
    syntaxTheme: SyntaxTheme { preset: SyntaxTheme.Dark; keywordColor: "#ff00ff"; typeColor: "#ff00ff"; numberColor: "#ff00ff" }
    selectionEnabled: true
}
)", {});
    std::unique_ptr<QQuickItem> view(qobject_cast<QQuickItem *>(component.create()));
    if (!view) { qCritical() << component.errorString(); return 1; }
    if (!view->property("syntaxHighlightingEnabled").toBool() || !view->property("syntaxTheme").value<QObject *>()) return 2;
#ifdef QMARKDOWN_EXPECT_SYNTAX
    if (view->property("syntaxHighlightingAvailable").toBool() != bool(QMARKDOWN_EXPECT_SYNTAX)) return 5;
#endif
    QQuickWindow window;
    window.resize(400, 500);
    view->setParentItem(window.contentItem());
    window.show();
    if (!QTest::qWaitFor([&] { return ready(view.get()); })) return 90;
    if (view->property("syntaxHighlightingAvailable").toBool()
        && !QTest::qWaitFor([&] { return !colorBounds(window, Qt::magenta).isEmpty(); })) return 3;
    QMetaObject::invokeMethod(view.get(), "selectAll");
    if (!view->property("selectedText").toString().contains("const int n = 42;")) return 4;
    QQmlComponent codeBlocks(&engine);
    codeBlocks.setData(R"(
import QtQuick
import QMarkdown 1.17
MarkdownView {
    width: 160
    codeBlockWrapEnabled: false
    codeBlockLineNumbersVisible: true
    codeBlockHeightLimitEnabled: true
    codeBlockViewportHeight: 100
    codeBlockMinimumLines: 1
    codeBlockMaximumLines: 2
    style: MarkdownStyle { codeBlock.lineNumberColor: "#123456" }
    markdown: "```CPP extra\nconst int value = 42;\nsecond line\nthird line\n```"
    codeBlockActions: Item {
        required property string codeText
        required property var requestCopy
        required property string language
        required property string languageId
        required property string languageName
        required property string infoString
        required property bool fenced
        Component.onCompleted: {
            if (language !== "CPP" || languageId !== "cpp" || languageName !== "C++" || !fenced)
                throw new Error("Invalid installed header metadata")
        }
    }
}
)", {});
    std::unique_ptr<QQuickItem> codeView(qobject_cast<QQuickItem *>(codeBlocks.create()));
    if (!codeView) { qCritical() << codeBlocks.errorString(); return 6; }
    view->setVisible(false);
    codeView->setParentItem(window.contentItem());
    if (!QTest::qWaitFor([&] { return ready(codeView.get())
        && !colorBounds(window, QColor("#123456")).isEmpty(); })) return 7;
    if (!projection(codeView.get()).contains("second line\nthird line")) return 8;
    return 0;
}
