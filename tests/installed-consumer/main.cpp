#include "viewfixture.h"
#include <QGuiApplication>
#include <QQmlComponent>
#include <QQmlEngine>
#include <QQuickItem>
#include <QQuickWindow>
#include <QEventLoop>
#include <QTimer>
#include <QFont>
#include <QColor>
#include <QtTest/QTest>
#include <QTemporaryDir>
#include <QImage>
#include <QtQml/QQmlExtensionPlugin>
#include <QDebug>
#include <memory>
#include <functional>

#ifdef QMARKDOWN_STATIC
Q_IMPORT_QML_PLUGIN(QMarkdownPlugin)
#endif

int main(int argc, char *argv[])
{
    QGuiApplication app(argc, argv);
    QQmlEngine engine;
    QQmlComponent component(&engine);
    component.setData(
            "import QtQuick\n"
            "import QMarkdown 1.17\n"
            "MarkdownView {\n"
            "    width: 180\n"
            "    property bool activated: false\n"
            "    property string lastDestination\n"
            "    onLinkActivated: function(destination) { activated = true; lastDestination = destination }\n"
            "    function editCode() { style.inlineCodeFont.pixelSize = 80; style.codeBlockFont.pixelSize = 32; style.codeBlockColor = \"#345678\" }\n"
            "    markdown: \"# *Title*\\n\\n**Body** `code`\\n``` info\\n  literal *code*\\nlonglonglonglonglonglonglonglonglonglonglonglong\\n```\\n~~~\\n\\tspaces\\n~~~\"\n"
            "    style: MarkdownStyle { bodyColor: \"#123456\" }\n"
            "}", {});
    if (!component.isReady()) {
        qCritical().noquote() << component.errorString();
        return 1;
    }
    std::unique_ptr<QObject> object(component.create());
    auto *view = qobject_cast<QQuickItem *>(object.get());
    if (!view) return 1;
    QQuickWindow window;
    window.resize(300, 300);
    view->setParentItem(window.contentItem());
    window.show();
    auto settle = [&](auto predicate) {
        return QTest::qWaitFor([&] { return ready(view) && predicate(); });
    };
    auto height = [&] { return view->property("contentHeight").toDouble(); };
    if (!settle([&] { return height() > 0; })) return 2;
    const auto initial = height();
    auto *style = view->property("style").value<QObject *>();
    if (!style || style->property("bodyColor").value<QColor>() != QColor("#123456")) return 3;
    auto font = style->property("bodyFont").value<QFont>();
    font.setPixelSize(48);
    style->setProperty("bodyFont", font);
    style->setProperty("bodyColor", QColor("#654321"));
    if (!settle([&] { return height() > initial; })) return 4;
    if (!settle([&] { return !colorBounds(window, QColor("#654321")).isEmpty(); })
        || style->property("bodyFont").value<QFont>().pixelSize() != 48) return 5;
    const auto beforeCode = height();
    if (!QMetaObject::invokeMethod(view, "editCode")) return 8;
    if (!settle([&] { return height() > beforeCode; })) return 9;
    if (style->property("inlineCodeFont").value<QFont>().pixelSize() != 80) return 10;
    if (!projection(view).contains("  literal *code*")
        || style->property("codeBlockFont").value<QFont>().pixelSize() != 32
        || style->property("codeBlockColor").value<QColor>() != QColor("#345678")) return 11;
    view->setProperty("markdown", "Setext\n===\n***\n    literal indented\n\nend");
    if (!settle([&] { return projection(view).contains("literal indented"); })) return 12;
    if (view->property("headings").toList().size() != 1) return 13;
    if (style->property("thematicBreakThickness").toReal() != 1) return 14;
    const auto beforeRule = height();
    style->setProperty("thematicBreakColor", QColor("#abcdef"));
    style->setProperty("thematicBreakThickness", 5);
    if (!settle([&] { return height() == beforeRule + 4; })
        || !settle([&] { return colorBounds(window, QColor("#abcdef")).height() == 5; })) return 15;
    view->setProperty("markdown", "9) first\n10) second\n\n> quote\n> - nested");
    if (!settle([&] { return height() > 0; })) return 16;
    const auto list = projection(view);
    if (!list.contains("9)") || !list.contains("10)") || !list.contains("nested")
        || style->property("quoteRuleThickness").toReal() != 2) return 17;
    style->setProperty("quoteRuleColor", QColor("#fedcba"));
    style->setProperty("quoteRuleThickness", 4);
    style->setProperty("quoteIndent", 32);
    style->setProperty("listIndent", 40);
    if (!settle([&] { return colorBounds(window, QColor("#fedcba")).width() == 4; })) return 18;
    view->setProperty("markdown", "same words wrap over several lines here\n\n*same words wrap over several lines here*");
    font.setPointSizeF(13.25);
    style->setProperty("bodyFont", font);
    if (!settle([&] { return height() > 0; })) return 19;
    if (style->property("bodyFont").value<QFont>().pointSizeF() != 13.25) return 20;
    const auto pointHeight = height();
    font.setPointSizeF(30.75); style->setProperty("bodyFont", font);
    if (!settle([&] { return height() > pointHeight; })) return 21;
    font.setPixelSize(12); style->setProperty("bodyFont", font);
    if (!settle([&] { return height() < pointHeight; })) return 22;
    view->setProperty("markdown", "[**linked**](../guide&amp;part)");
    if (!settle([&] { return height() > 0; })) return 23;
    if (projection(view) != "linked"
        || view->metaObject()->indexOfSignal("linkActivated(QString)") < 0
        || style->property("linkColor").value<QColor>() != QColor("#0066cc")
        || !style->property("linkUnderline").toBool()) return 24;
    const QPointF click(5, height() / 2);
    QTest::mouseClick(&window, Qt::LeftButton, Qt::NoModifier, click.toPoint());
    if (!view->property("activated").toBool() || view->property("lastDestination").toString() != "../guide&part") return 26;
    style->setProperty("linkColor", QColor("#abcdef")); style->setProperty("linkUnderline", false);
    if (!settle([&] { return !colorBounds(window, QColor("#abcdef")).isEmpty(); })
        || style->property("linkUnderline").toBool()) return 25;
    view->setProperty("markdown", "replacement");
    if (!settle([&] { return height() > 0; }) || projection(view) != "replacement") return 6;
    view->setProperty("markdown", "");
    if (!settle([&] { return height() == 0; })) return 7;
    QTemporaryDir directory;
    QImage image(80, 40, QImage::Format_RGB32); image.fill(Qt::red);
    if (!image.save(directory.filePath("image.png"))) return 27;
    view->setProperty("baseUrl", QUrl::fromLocalFile(directory.filePath("document.md")));
    view->setProperty("markdown", "![description](image.png)");
    if (!settle([&] { return projection(view) == "description"; })) return 28;
    auto *policy = view->property("resourcePolicy").value<QObject *>();
    if (!policy || policy->property("allowQrc").toBool() || !policy->property("allowedFileRoots").value<QList<QUrl>>().isEmpty()) return 29;
    policy->setProperty("allowedFileRoots", QVariant::fromValue(QList<QUrl>{QUrl::fromLocalFile(directory.path())}));
    if (!settle([&] { return height() == 40 && !colorBounds(window, Qt::red).isEmpty(); })) return 30;
    if (colorBounds(window, Qt::red).width() != 80) return 31;
    policy->setProperty("allowedFileRoots", QVariant::fromValue(QList<QUrl>{}));
    if (!settle([&] { return colorBounds(window, Qt::red).isEmpty() && projection(view) == "description"; })) return 32;
    return 0;
}
