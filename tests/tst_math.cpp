#include "private/document.h"
#include "private/documentsurface.h"
#include "private/mathitem.h"
#include <QPainter>
#include <QQuickPaintedItem>
#include "markdownstyle.h"
#include "private/viewstate.h"
#include <QQmlComponent>
#include <QQmlEngine>
#include <QQuickWindow>
#include <QSignalSpy>
#include <QProcess>
#include <QWheelEvent>
#include <QPointingDevice>
#include <QtTest/QTest>
#include <QtQml/QQmlExtensionPlugin>
#include <memory>
#include <limits>
#ifdef QMARKDOWN_STATIC
Q_IMPORT_QML_PLUGIN(QMarkdownPlugin)
#endif
#ifdef QMARKDOWN_MATH_TEST_BACKEND
static void removeMathResources() { Q_CLEANUP_RESOURCE(math_resources); }
#endif
using namespace QMarkdownPrivate;
class InlineText : public QObject, public PreparedTextLayout {
public:
    void setFormulaSpans(const QVariantList &spans) { formulas = spans; restart(); }
    void setMathRenderingEnabled(bool value) { enabled = value; restart(); }
    void setMathScale(qreal value) { scale = value; restart(); }
private:
    void restart()
    {
        ++generation;
        for (auto &request : m_mathRequests)
            if (request.cancellation) request.cancellation->store(true);
        m_mathRequests.clear();
        if (!enabled) return;
        for (const auto &span : formulas) {
            auto fields = span.toMap();
            const int start = fields.value("start").toInt();
            const int length = fields.value("length").toInt();
            const auto index = m_mathRequests.size();
            auto handle = requestMath(this, m_text.mid(start, length), QFontInfo(m_layoutFont).pixelSize() * scale,
                                      Qt::black, MathMode::Text, [this, index, id = generation](auto recording) {
                if (id == generation) m_mathRequests[index].recording = recording;
            });
            m_mathRequests.append({start, length, handle, {}});
        }
    }
    QVariantList formulas;
    bool enabled = false;
    int generation = 0;
    qreal scale = 1;
};
class MathTest : public QObject {
    Q_OBJECT
    static DocumentSurface *tiles(QQuickItem *view)
    {
        auto surface = view->findChild<DocumentSurface *>();
        return surface && surface->coordinator() ? surface : nullptr;
    }
    static int displayCount(DocumentSurface *surface)
    {
        if (!surface->complete() || !surface->exact() || surface->coordinator()->document()->publicationPending())
            return -1;
        int count = 0;
        for (const auto &block : surface->snapshot()->blocks)
            if (block.kind == PresentationKind::CodeBlock && !block.custom && block.lines.isEmpty()
                && !block.natural.isEmpty()) ++count;
        return count;
    }
    static QQuickItem *viewportFor(QQuickItem *view)
    {
        for (auto item : view->childItems()) {
            if (item->objectName() == "codeViewport" && item->isVisible()) return item;
            if (auto viewport = viewportFor(item)) return viewport;
        }
        return nullptr;
    }
private slots:
    void hybridBackendTransitions() {
        InlineText item;
        item.m_layoutWidth = 400;
        const QString source = R"(\frac{793}{577})";
        item.m_text = source;
        item.setFormulaSpans({QVariantMap{{"start", 0}, {"length", source.size()}}});
        const auto raster = [&] { return !item.m_paintedAtoms.isEmpty(); };
        item.setMathRenderingEnabled(true); item.prepare();
        // This uncached request cannot deliver its queued result until events run.
        QCOMPARE(item.m_layout->text(), source); QVERIFY(!raster());
        if (!mathAvailable()) return;
        QTRY_VERIFY((item.prepare(), raster()));
        const auto origin = item.m_paintedAtoms.first().origin;
        for (int cycle = 0; cycle < 4; ++cycle) {
            item.setMathRenderingEnabled(false); item.prepare();
            QVERIFY(!raster()); QCOMPARE(item.m_layout->text(), source);
            item.setMathRenderingEnabled(true);
            QTRY_VERIFY((item.prepare(), raster()));
            QCOMPARE(item.m_paintedAtoms.first().origin, origin);
        }
        item.m_layoutWidth = 1; item.prepare(); QVERIFY(!raster());
        item.m_layoutWidth = 400; item.prepare(); QVERIFY(raster());
        const QString invalid = R"(\unknown{invalid})";
        item.m_text = invalid;
        item.setFormulaSpans({QVariantMap{{"start", 0}, {"length", invalid.size()}}});
        item.prepare(); QTest::qWait(100); item.prepare();
        QVERIFY(!raster()); QCOMPARE(item.m_layout->text(), invalid);
    }
    void inlineLayout_data();
    void inlineLayout();
    void inlineBaselineAndWrapping();
    void adjacentInlineAtoms();
    void inlineViewProjectionAndFind();
    void parser_data() {
        QTest::addColumn<QString>("source"); QTest::addColumn<QString>("body");
        QTest::newRow("simple") << "$$\nx^2\n$$\n" << "x^2\n";
        QTest::newRow("whitespace") << "   $$  \n\\frac{a}{b}\n  $$\t\n" << "\\frac{a}{b}\n";
        QTest::newRow("blank") << "$$\na\n\nb\n$$" << "a\n\nb\n";
        QTest::newRow("quote") << "> $$\n> x^2\n> $$\n" << "x^2\n";
        QTest::newRow("list") << "- $$\n  x^2\n  $$\n" << "x^2\n";
        QTest::newRow("list-blank-lines") << "- $$\n  a\n\n\n  b\n  $$\n" << "a\n\n\nb\n";
        QTest::newRow("nested") << "> - $$\n>   x^2\n>   $$\n" << "x^2\n";
    }
    void parser() {
        QFETCH(QString, source); QFETCH(QString, body);
        ParseOptions options; options.math = true;
        auto blocks = parse(source, options);
        while (blocks.size() == 1 && !blocks[0].children.isEmpty()) blocks = blocks[0].children;
        QCOMPARE(blocks.size(), 1); QCOMPARE(blocks[0].kind, BlockKind::MathBlock); QCOMPARE(blocks[0].text, body);
        ViewState view; view.setMathEnabled(true); view.setMarkdown(source);
        QTRY_VERIFY(!view.document() || !view.document()->publicationPending());
        view.setSearchActive(true); view.setSearchQuery(body.trimmed());
        QVERIFY(view.searchResultCount() > 0);
    }
    void protectedSyntax() {
        const QStringList ordinary = {"$$\nx", "paragraph\n$$\nx\n$$", "$$x$$", "$x$", "\\[x\\]", "    $$\n    x\n    $$", "```\n$$\nx\n$$\n```", "<pre>\n$$\nx\n$$\n</pre>", "> $$\n> x\n\n$$"};
        ParseOptions options; options.math = true;
        for (const auto &source : ordinary) {
            const auto blocks = parse(source, options);
            const auto contains = [](auto &&self, const QVector<Block> &values) -> bool {
                for (const auto &b : values) if (b.kind == BlockKind::MathBlock || self(self, b.children)) return true;
                return false;
            };
            QVERIFY2(!contains(contains, blocks), qPrintable(source));
        }
        QCOMPARE(parse("$$\nx\n$$")[0].kind, BlockKind::Paragraph);
    }
    void formulas_data() {
        QTest::addColumn<QString>("source");
        for (const auto &s : QStringList{"x^2+y_1", "\\frac{1}{2}", "\\sqrt{x}", "\\alpha+\\Gamma", "\\sum_{i=0}^{n}i", "\\int_0^1 x dx", "\\left(\\frac{a}{b}\\right)", "\\begin{pmatrix}a&b\\\\c&d\\end{pmatrix}", "\\begin{aligned}a&=b\\\\c&=d\\end{aligned}"}) QTest::newRow(qPrintable(s)) << s;
    }
    void formulas() {
        QFETCH(QString, source);
        MathItem item; item.setSource(source); item.setMathEnabled(true);
        if (!mathAvailable()) { QVERIFY(!item.ready()); return; }
        QTRY_VERIFY_WITH_TIMEOUT(item.ready(), 5000);
        QVERIFY(item.implicitWidth() > 0); QVERIFY(item.implicitHeight() > 0);
        item.setColor(Qt::red); QTRY_VERIFY(item.ready());
        const auto width = item.implicitWidth(); item.setTextSize(32); QTRY_VERIFY(item.ready()); QVERIFY(item.implicitWidth() > width);
    }
    void rejectedAndLifetime() {
        for (const auto &source : QStringList{"\\unknown{x}", "\\newcommand{\\a}{x}\\a", "\\includegraphics{a}", "{x", "x}", QString(17000, u'x'), QString(65, u'{') + "x" + QString(65, u'}')}) {
            MathItem item; item.setSource(source); item.setMathEnabled(true); QVERIFY(!item.ready());
        }
        for (int i = 0; i < 100; ++i) { auto item = std::make_unique<MathItem>(); item->setSource("\\frac{x}{y}"); item->setMathEnabled(true); }
        MathItem item; item.setSource("x"); item.setMathEnabled(true); item.setSource("\\unknown");
        QTest::qWait(100); QVERIFY(!item.ready());
        MathItem other; other.setSource("x"); other.setMathEnabled(true);
        if (mathAvailable()) QTRY_VERIFY(other.ready());
    }
    void backendFailures() {
        if (!mathAvailable()) return;
        for (const auto &source : QStringList{"\\frac{1}", "\\left(x", "x^{", "\\begin{matrix}a&b\\end{aligned}"}) {
            MathItem item; item.setSource(source);
            QSignalSpy completed(&item, &MathItem::resultChanged);
            item.setMathEnabled(true);
            // Preflight may reject immediately; backend failures emit again on completion.
            QTRY_VERIFY(!item.pending());
            QVERIFY2(!item.ready(), qPrintable(source));
        }
        MathItem bounded;
        bounded.setSource(QString(6000, u'x')); bounded.setMathEnabled(true);
        QTRY_VERIFY(!bounded.pending()); QVERIFY(!bounded.ready());
    }
    void recursiveAndPaintBudgets() {
        if (!mathAvailable()) return;
        MathItem recursive;
        recursive.setSource(QStringLiteral("\\sqrt").repeated(500) + "x");
        recursive.setMathEnabled(true);
        QTRY_VERIFY(!recursive.pending()); QVERIFY(!recursive.ready());
        MathItem painted;
        painted.setTextSize(512);
        QString matrix = "\\begin{matrix}";
        for (int row = 0; row < 6; ++row) {
            if (row) matrix += "\\\\";
            matrix += QStringLiteral("x&").repeated(5) + "x";
        }
        matrix += "\\end{matrix}";
        painted.setSource(matrix); painted.setMathEnabled(true);
        QTRY_VERIFY(!painted.pending()); QVERIFY(!painted.ready());
        MathItem following; following.setSource("x"); following.setMathEnabled(true);
        QTRY_VERIFY(following.ready());
    }
    void sourceProjectionAndExtensions() {
        for (int mask = 0; mask < 32; ++mask) {
            ParseOptions opts{bool(mask&1), bool(mask&2), bool(mask&4), bool(mask&8), bool(mask&16), true};
            const auto blocks = parse("$$\n*raw* & \\alpha\n$$\n\n- [x] task\n", opts);
            QCOMPARE(blocks[0].kind, BlockKind::MathBlock);
            QCOMPARE(blocks[0].text, "*raw* & \\alpha\n");
            QVERIFY(blocks[0].inlines.isEmpty());
        }
        ViewState state; state.setMathEnabled(true); state.setMarkdown("$$\nx^2\n$$\n\n```math\ny_1\n```\n");
        QTRY_VERIFY(!state.document() || !state.document()->publicationPending());
        state.setSelectionEnabled(true); state.selectAll();
        QCOMPARE(state.selectedText(), "x^2\n\ny_1\n");
        state.setSearchActive(true); state.setSearchQuery("$$"); QCOMPARE(state.searchResultCount(), 0);
        state.setSearchQuery("x^2"); QCOMPARE(state.searchResultCount(), 1);
        state.setMathEnabled(false); state.setSearchQuery("$$"); QTRY_COMPARE(state.searchResultCount(), 2);
    }
    void customPrecedenceAndOverflow() {
        QQmlEngine engine; QQmlComponent component(&engine);
        component.setData(R"(
import QtQuick
import QMarkdown
MarkdownView {
    width: 80; mathEnabled: true
    markdown: "```math\nx+x+x+x+x+x+x+x+x+x+x+x+x+x+x\n```"
    fencedBlockRenderers: ({math: custom})
    property Component custom: Component { Item {
        required property string codeText; required property string infoString
        required property string language; required property var markdownStyle
        implicitHeight: 23
    } }
}
)", QUrl());
        std::unique_ptr<QQuickItem> view(qobject_cast<QQuickItem *>(component.create()));
        QVERIFY2(view, qPrintable(component.errorString()));
        QQuickWindow window; window.resize(240, 320); view->setParentItem(window.contentItem()); window.show();
        auto surface = tiles(view.get());
        auto suppressed = [&] {
            return displayCount(surface) == 0 && !surface->snapshot()->blocks.isEmpty();
        };
        QTRY_VERIFY(suppressed());
        view->setProperty("selectionEnabled", true);
        QTRY_VERIFY(suppressed());
        view->setProperty("searchActive", true);
        QTRY_VERIFY(suppressed());
        view->setProperty("searchActive", false);
        QTRY_VERIFY(suppressed());
        view->setProperty("selectionEnabled", false);
        view->setProperty("fencedBlockRenderers", engine.evaluate("({math: undefined})").toVariant());
        QTRY_VERIFY(suppressed());
        view->setProperty("fencedBlockRenderers", QVariantMap{});
        if (!mathAvailable()) return;
        QTRY_COMPARE(displayCount(surface), 1);
        QTRY_VERIFY(viewportFor(view.get()));
        auto viewport = viewportFor(view.get());
        QTRY_VERIFY(viewport->property("contentWidth").toReal() > viewport->width());
        QVERIFY(viewport->setProperty("contentX", 20)); QCOMPARE(viewport->property("contentX").toReal(), 20);
    }
    void capture() {
        if (!mathAvailable()) return;
        QQmlEngine engine; QQmlComponent component(&engine);
        component.setData(R"(
import QtQuick
import QMarkdown
MarkdownView {
    width: 480; mathEnabled: true
    style: MarkdownStyle { bodyFont: Qt.font({pixelSize: 24}) }
    markdown: "$$\n\\frac{1}{2}+\\sqrt{x^2+y^2}\n$$\n\n$$\n\\sum_{i=0}^{n}i + \\int_0^1 x dx\n$$\n\n$$\n\\begin{pmatrix}a&b\\\\c&d\\end{pmatrix}\n$$\n\n$$\n\\begin{aligned}a&=b+c\\\\d&=e+f\\end{aligned}\n$$"
}
)", QUrl());
        QQuickWindow window; window.setColor(Qt::white); window.resize(500, 500);
        std::unique_ptr<QQuickItem> view(qobject_cast<QQuickItem *>(component.create()));
        QVERIFY2(view, qPrintable(component.errorString())); view->setParentItem(window.contentItem());
        window.show(); QTest::qWait(50);
        {
            auto surface = tiles(view.get());
            QTRY_COMPARE(displayCount(surface), 4);
        }
        QTest::qWait(50);
        const auto image = window.grabWindow(); QVERIFY(!image.isNull());
        int ink = 0;
        for (int y = 0; y < image.height(); ++y) for (int x = 0; x < image.width(); ++x)
            if (image.pixelColor(x,y).lightness() < 180) ++ink;
        // Bundled fonts and a fixed 24 px fixture: the former QPicture text
        // replay lost entire glyphs and produced fewer than 1000 ink pixels at 1x.
        const auto scale = window.devicePixelRatio();
        QVERIFY(ink > 1500 * scale * scale);
        const auto destination = qEnvironmentVariable("QMARKDOWN_MATH_CAPTURE");
        if (!destination.isEmpty()) QVERIFY(image.save(destination));
    }
    void wheelHandoff_data() {
        QTest::addColumn<bool>("pixel");
        QTest::newRow("wheel") << false; QTest::newRow("trackpad") << true;
    }
    void wheelHandoff() {
        QFETCH(bool, pixel);
        if (!mathAvailable()) return;
        QQmlEngine engine; QQmlComponent component(&engine);
        component.setData(R"(
import QtQuick
import QMarkdown
Flickable {
    width: 120; height: 300; contentWidth: width; contentHeight: 1500
    MarkdownView { width: 120; mathEnabled: true; markdown: "```math\n" + "x+".repeat(60) + "y\n```" }
}
)", QUrl());
        std::unique_ptr<QQuickItem> outer(qobject_cast<QQuickItem *>(component.create()));
        QVERIFY2(outer, qPrintable(component.errorString()));
        QQuickWindow window; window.resize(120,300); outer->setParentItem(window.contentItem()); window.show();
        QVERIFY(QTest::qWaitForWindowExposed(&window));
        {
            auto surface = tiles(outer.get());
            QTRY_COMPARE(displayCount(surface), 1);
        }
        QTRY_VERIFY(viewportFor(outer.get()));
        auto viewport = viewportFor(outer.get());
        QTRY_VERIFY(viewport->property("contentWidth").toReal() > viewport->width());
        const auto point = viewport->mapToScene(QPointF(20, viewport->height()/2));
        QPointingDevice trackpad("math touchpad", 42, QInputDevice::DeviceType::TouchPad,
            QPointingDevice::PointerType::Finger, QInputDevice::Capability::Position | QInputDevice::Capability::Scroll, 1, 0);
        ulong timestamp = 100;
        const auto wheel = [&](Qt::KeyboardModifiers modifiers, Qt::ScrollPhase phase) {
            QWheelEvent event(point, window.mapToGlobal(point.toPoint()), pixel ? QPoint(0,-40) : QPoint(), QPoint(0,-120),
                Qt::NoButton, modifiers, phase, false,
                pixel ? Qt::MouseEventSynthesizedBySystem : Qt::MouseEventNotSynthesized,
                pixel ? &trackpad : QPointingDevice::primaryPointingDevice());
            event.setTimestamp(timestamp += 16); QCoreApplication::sendEvent(&window, &event);
        };
        if (pixel) wheel(Qt::ShiftModifier, Qt::ScrollBegin);
        wheel(Qt::ShiftModifier, pixel ? Qt::ScrollUpdate : Qt::NoScrollPhase);
        QTRY_VERIFY(viewport->property("contentX").toReal() > 0);
        QCOMPARE(outer->property("contentY").toReal(), 0.0);
        wheel(Qt::NoModifier, pixel ? Qt::ScrollUpdate : Qt::NoScrollPhase);
        if (pixel) {
            // Exclusive inner scrolling no longer preloads the reader's native
            // drag threshold with consumed source movement.
            wheel(Qt::NoModifier, Qt::ScrollUpdate);
            wheel(Qt::NoModifier, Qt::ScrollUpdate);
        }
        QTRY_VERIFY(outer->property("contentY").toReal() > 0);
    }
    void missingResources() {
#ifdef QMARKDOWN_MATH_TEST_BACKEND
        if (qEnvironmentVariableIsSet("QMARKDOWN_MATH_MISSING_CHILD")) {
            removeMathResources();
            MathItem item; item.setSource("x"); item.setMathEnabled(true);
            QVERIFY(!item.ready()); QVERIFY(!item.pending());
            return;
        }
        QProcess process;
        auto environment = QProcessEnvironment::systemEnvironment();
        environment.insert("QMARKDOWN_MATH_MISSING_CHILD", "1"); process.setProcessEnvironment(environment);
        process.start(QCoreApplication::applicationFilePath(), {"missingResources"});
        QVERIFY(process.waitForFinished(10000));
        QVERIFY2(process.exitCode() == 0, process.readAllStandardOutput().constData());
#endif
    }
    void mathStyle() {
        MarkdownStyle style;
        QCOMPARE(style.math()->scale(), 1.0); QCOMPARE(style.math()->color(), style.bodyColor());
        style.setBodyColor(Qt::red); QCOMPARE(style.math()->color(), QColor(Qt::red));
        style.math()->setColor(Qt::blue); style.setBodyColor(Qt::green); QCOMPARE(style.math()->color(), QColor(Qt::blue));
        style.math()->resetColor(); QCOMPARE(style.math()->color(), QColor(Qt::green));
        style.math()->setScale(2); QCOMPARE(style.math()->scale(), 2.0);
        style.math()->setScale(-1); QCOMPARE(style.math()->scale(), 1.0);
        style.math()->setScale(std::numeric_limits<qreal>::quiet_NaN()); QCOMPARE(style.math()->scale(), 1.0);
        style.math()->setScale(2); style.resetOverrides(); QCOMPARE(style.math()->scale(), 1.0);
    }
    void atomicSelection_data() {
        QTest::addColumn<QString>("markdown");
        QTest::newRow("fenced") << "```math\nx+y\nz+1\n```";
        QTest::newRow("standalone") << "$$\nx+y\nz+1\n$$";
        QTest::newRow("nested") << "> - $$\n>   x+y\n>   z+1\n>   $$";
    }
    void atomicSelection() {
        if (!mathAvailable()) QSKIP("Math backend disabled");
        QFETCH(QString, markdown);
        QQmlEngine engine; QQmlComponent component(&engine);
        component.setData(R"(
import QtQuick
import QMarkdown
MarkdownView { width: 300; mathEnabled: true; selectionEnabled: true; searchActive: true }
)", QUrl());
        QQuickWindow window; window.resize(320, 200);
        std::unique_ptr<QQuickItem> view(qobject_cast<QQuickItem *>(component.create()));
        QVERIFY2(view, qPrintable(component.errorString()));
        view->setParentItem(window.contentItem());
        view->setProperty("markdown", markdown);
        window.show(); QTest::qWait(30);
        auto *state = view->findChild<ViewState *>(); QVERIFY(state);
        QPointF start, end;
        auto surface = tiles(view.get());
        {
            QTRY_VERIFY(displayCount(surface) == 0 && !surface->snapshot()->blocks.isEmpty()
                        && surface->snapshot()->blocks.last().cells.size() >= 4);
            auto cells = surface->snapshot()->blocks.last().cells;
            start = cells[1].rect.topLeft() + QPointF(1, 2);
            end = cells[2].rect.topRight() + QPointF(-1, 2);
        }
        QVERIFY(state->beginSelection(view.get(), start, false));
        state->extendSelection(view.get(), end);
        const int first = state->selectionStart(), last = state->selectionEnd();
        QVERIFY(last > first);
        const auto payload = state->selectedText();
        QCOMPARE(payload, QString("+y"));
        view->setProperty("searchActive", false);
        {
            QTRY_COMPARE(displayCount(surface), 1);
            const auto block = surface->snapshot()->blocks.last();
            QVERIFY(surface->hitTest(view.get(), block.selectable.center()).atomic);
            QCOMPARE(block.selectable.center().x(), block.rect.center().x());
            state->style()->setSelectionBackgroundColor(Qt::magenta);
            const auto overlayPainted = [&] {
                const auto image = window.grabWindow();
                const auto rect = block.selectable.adjusted(2, 2, -2, -2);
                return image.pixelColor((rect.topLeft() * image.devicePixelRatio()).toPoint()) == Qt::magenta
                    && image.pixelColor((rect.bottomRight() * image.devicePixelRatio()).toPoint()) == Qt::magenta;
            };
            QTRY_VERIFY(overlayPainted());
        }
        QCOMPARE(state->selectionStart(), first); QCOMPARE(state->selectionEnd(), last);
        QCOMPARE(state->selectedText(), payload);
        QSignalSpy copied(state, &ViewState::copyRequested);
        state->requestCopy(); QCOMPARE(copied.last().first().toString(), payload);
        QTRY_VERIFY(viewportFor(view.get()));
        auto viewport = viewportFor(view.get());
        const auto destination = qEnvironmentVariable("QMARKDOWN_MATH_SELECTION_CAPTURE");
        if (!destination.isEmpty()) {
            QTest::qWait(50);
            QVERIFY(window.grabWindow().save(destination + "-centered-" + QTest::currentDataTag() + ".png"));
        }
        view->setWidth(80);
        auto *style = qvariant_cast<MarkdownStyle *>(view->property("style")); QVERIFY(style);
        style->math()->setScale(2);
        QTRY_COMPARE(displayCount(surface), 1);
        QCOMPARE(state->selectedText(), payload);
        state->selectAll();
        QCOMPARE(state->selectedText(), markdown.startsWith(">")
            ? QString("• x+y\nz+1\n") : QString("x+y\nz+1\n"));
        QTRY_VERIFY(viewport->property("contentWidth").toReal() > viewport->width());
        QVERIFY(viewport->setProperty("contentX", 10));
        if (!destination.isEmpty()) {
            QTest::qWait(50);
            QVERIFY(window.grabWindow().save(destination + "-" + QTest::currentDataTag() + ".png"));
        }
        state->clearSelection();
        view->setProperty("markdown", "replacement");
        QCOMPARE(state->selectedText(), QString());
    }
    void qmlModes() {
        QQmlEngine engine; QQmlComponent component(&engine);
        component.setData(R"(
import QtQuick
import QMarkdown
MarkdownView { width: 120; markdown: "```math\n\\frac{1}{2}\n```\n\n$$\nx^2\n$$" }
)", QUrl());
        std::unique_ptr<QQuickItem> view(qobject_cast<QQuickItem *>(component.create())); QVERIFY2(view, qPrintable(component.errorString()));
        QCOMPARE(view->property("mathEnabled").toBool(), false); QCOMPARE(view->property("mathAvailable").toBool(), mathAvailable());
        view->setProperty("mathEnabled", true);
        QQuickWindow window; window.resize(240, 400); view->setParentItem(window.contentItem()); window.show();
        {
            auto surface = tiles(view.get());
            const int expected = mathAvailable() ? 2 : 0;
            QTRY_VERIFY(displayCount(surface) == expected && surface->snapshot()->blocks.size() == 2);
            view->setProperty("selectionEnabled", true);
            QTRY_COMPARE(displayCount(surface), expected);
            view->setProperty("selectionEnabled", false);
            QTRY_COMPARE(displayCount(surface), expected);
            view->setProperty("searchActive", true);
            QTRY_COMPARE(displayCount(surface), 0);
            view->setProperty("searchActive", false);
            QTRY_COMPARE(displayCount(surface), expected);
        }
    }
};
void MathTest::inlineLayout_data() {
        QTest::addColumn<QString>("prefix"); QTest::addColumn<QString>("suffix");
        QTest::newRow("ltr") << "before " << " after";
        QTest::newRow("rtl") << QString::fromUtf8("אבג ") << QString::fromUtf8(" דהו");
        QTest::newRow("mixed") << QString::fromUtf8("😀 אב a ") << QString::fromUtf8(" b גד");
    }
void MathTest::inlineLayout() {
        QFETCH(QString, prefix); QFETCH(QString, suffix);
        InlineText item;
        QFont font; font.setPixelSize(20); item.m_layoutFont = font;
        const QString body = R"(\frac{a}{b}+x_2)";
        const QString source = prefix + body + suffix;
        item.m_text = source; item.m_layoutWidth = 400;
        item.setFormulaSpans({QVariantMap{{"start", prefix.size()}, {"length", body.size()}}});
        item.m_links = {QVariantMap{{"start", prefix.size()}, {"length", body.size()}, {"destination", "target"}}};
        item.setMathRenderingEnabled(true); item.prepare();
        const auto rendered = [&] {
            item.prepare();
            return item.m_layout->text().contains(QChar::ObjectReplacementCharacter);
        };
        if (!mathAvailable()) { QVERIFY(!rendered()); QCOMPARE(item.m_layout->text(), source); return; }
        QTRY_VERIFY(rendered());
        QCOMPARE(item.m_text, source);
        QCOMPARE(item.m_layout->text().size(), prefix.size() + 1 + suffix.size());
        const auto rects = item.rangeRectangles(prefix.size() + 1, prefix.size() + 2);
        QCOMPARE(rects.size(), 1); const auto rect = rects[0];
        QVERIFY(rect.width() > 0); QVERIFY(rect.height() >= QFontMetricsF(font).height());
        const auto center = rect.center();
        QCOMPARE(item.m_paintedAtoms.first().start, prefix.size());
        QCOMPARE(item.m_paintedAtoms.first().end, prefix.size() + body.size());
        QCOMPARE(item.linkAt(center.x(), center.y()), 0);
        const auto left = rect.topLeft() + QPointF(.01, rect.height() / 2);
        const auto right = rect.topRight() + QPointF(-.01, rect.height() / 2);
        const auto a = item.cursorAt(left.x(), left.y()), b = item.cursorAt(right.x(), right.y());
        QVERIFY(a == prefix.size() || a == prefix.size() + body.size());
        QVERIFY(b == prefix.size() || b == prefix.size() + body.size()); QVERIFY(a != b);
        const int selection = prefix.size() + 1;
        QCOMPARE(item.rangeRectangles(selection, selection + 1), rects);
        const auto beforeHeight = item.m_logicalHeight;
        QImage image(450, 100, QImage::Format_ARGB32_Premultiplied); image.fill(Qt::white);
        QPainter painter(&image); item.paintForeground(&painter); painter.end();
        int ink = 0;
        for (int y = 0; y < image.height(); ++y) for (int x = 0; x < image.width(); ++x)
            if (image.pixelColor(x, y).lightness() < 200) ++ink;
        QVERIFY(ink > 100);
        // Source mode keeps partial selection offsets and restores the same atom.
        item.setMathRenderingEnabled(false); item.prepare();
        QCOMPARE(item.m_layout->text(), source);
        item.setMathRenderingEnabled(true); QTRY_VERIFY(rendered());
        QCOMPARE(item.m_logicalHeight, beforeHeight);
        // A formula wider than the complete line falls back to wrappable source.
        item.m_layoutWidth = 5; item.prepare();
        QVERIFY(!item.m_layout->text().contains(QChar::ObjectReplacementCharacter));
        QVERIFY(item.m_layout->lineCount() > 1); QCOMPARE(item.m_text, source);
        item.m_layoutWidth = 400; item.prepare(); QVERIFY(rendered());
    }
void MathTest::inlineBaselineAndWrapping() {
        if (!mathAvailable()) QSKIP("math backend disabled");
        InlineText item; QFont font; font.setPixelSize(20); item.m_layoutFont = font;
        const QString body = R"(\frac{1}{2})";
        item.m_text = "Text " + body + " end"; item.m_layoutWidth = 500;
        item.setFormulaSpans({QVariantMap{{"start", 5}, {"length", body.size()}}});
        item.setMathRenderingEnabled(true);
        QTRY_VERIFY((item.prepare(), item.m_layout->text().size() == 10));
        const auto atom = item.rangeRectangles(5, 5 + body.size())[0];
        const qreal width = atom.width();
        item.m_layoutWidth = width + 3; item.prepare();
        QVERIFY(item.m_layout->text().contains(QChar::ObjectReplacementCharacter));
        QCOMPARE(item.rangeRectangles(5, 5 + body.size()).size(), 1);
        QVERIFY(item.m_logicalHeight > font.pixelSize() * 2);
        // Effective size changes must request new metrics, with stale work ignored.
        item.setMathScale(2); item.prepare();
        item.m_text = "new"; item.setFormulaSpans({}); item.prepare();
        QTest::qWait(50); item.prepare(); QCOMPARE(item.m_text, "new"); QCOMPARE(item.m_layout->text(), "new");
    }
void MathTest::adjacentInlineAtoms() {
    if (!mathAvailable()) QSKIP("math backend disabled");
    InlineText item; QFont font; font.setPixelSize(20); item.m_layoutFont = font;
    item.m_text = "x^2x^2x^2"; item.m_layoutWidth = 500;
    item.setFormulaSpans({QVariantMap{{"start", 0}, {"length", 3}},
        QVariantMap{{"start", 3}, {"length", 3}}, QVariantMap{{"start", 6}, {"length", 3}}});
    item.setMathRenderingEnabled(true);
    QTRY_COMPARE((item.prepare(), item.m_layout->text().size()), 3);
    const qreal atomWidth = item.rangeRectangles(0, 3)[0].width();
    item.m_layoutWidth = atomWidth + 1; item.prepare();
    QCOMPARE(item.m_layout->lineCount(), 3);
    for (int start : {0, 3, 6}) {
        const auto rectangles = item.rangeRectangles(start, start + 3);
        QCOMPARE(rectangles.size(), 1); QVERIFY(rectangles[0].right() <= item.m_layoutWidth + .01);
    }
}
void MathTest::inlineViewProjectionAndFind() {
        QQmlEngine engine; QQmlComponent component(&engine);
        component.setData(R"(
import QtQuick
import QMarkdown 1.15
MarkdownView {
    width: 400; inlineMathEnabled: true; selectionEnabled: true; tablesEnabled: true
    markdown: "# 😀 $x^2$\n\n[$a_b$](#target) and `code`\n\n| $c|d$ |\n| - |\n| \\(e\\) |"
}
)", QUrl());
        QQuickWindow window; window.setColor(Qt::white); window.resize(420, 280);
        std::unique_ptr<QQuickItem> view(qobject_cast<QQuickItem *>(component.create()));
        QVERIFY2(view, qPrintable(component.errorString()));
        view->setParentItem(window.contentItem()); window.show();
        const auto atomCount = [&] {
            int count = 0;
            {
                auto surface = tiles(view.get());
                if (!surface->complete() || !surface->exact()) return -1;
                for (const auto &block : surface->snapshot()->blocks) count += block.atoms.size();
                return count;
            }
        };
        if (auto surface = tiles(view.get()))
            QTRY_VERIFY(surface->complete() && surface->exact() && !surface->coordinator()->document()->publicationPending());
        if (mathAvailable()) QTRY_COMPARE(atomCount(), 4);
        const auto capture = qEnvironmentVariable("QMARKDOWN_INLINE_MATH_CAPTURE");
        if (!capture.isEmpty()) { QTest::qWait(30); QVERIFY(window.grabWindow().save(capture)); }
        QVERIFY(!view->property("mathEnabled").toBool());
        QVERIFY(QMetaObject::invokeMethod(view.get(), "selectAll"));
        const auto expected = QString::fromUtf8("😀 x^2\n\na_b and code\n\nc|d\ne");
        QCOMPARE(view->property("selectedText").toString(), expected);
        view->setProperty("searchActive", true); view->setProperty("searchQuery", "a_b");
        QCOMPARE(view->property("searchResultCount").toInt(), 1);
        QTRY_COMPARE(atomCount(), 0);
        const int start = view->property("selectionStart").toInt(), end = view->property("selectionEnd").toInt();
        view->setProperty("searchActive", false);
        if (mathAvailable()) QTRY_COMPARE(atomCount(), 4);
        QCOMPARE(view->property("selectionStart").toInt(), start); QCOMPARE(view->property("selectionEnd").toInt(), end);
        QCOMPARE(view->property("selectedText").toString(), expected);
    }

QTEST_MAIN(MathTest)
#include "tst_math.moc"
