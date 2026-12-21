"""M5.9. Apply private hooks only to the disposable Release source tree."""

import prepare_updates
from prepare import HERE, ROOT, VERSIONS
from prepare_alignment import alignment

BASE = ROOT / "build/m59"


def reader(hook, base=BASE):
    alignment(hook)
    hook(
        "../../../tests/tst_surface.cpp",
        "    void windows()",
        (HERE / "reader_cases.inc").read_text() + "    void windows()",
    )
    h = "documentsurface.h"
    cpp = "documentsurface.cpp"
    hook(
        h,
        "    DocumentSurface();",
        """    DocumentSurface();
    enum Policy { Control, Settled, Every };
    Policy policy = Control;
    std::atomic<quint64> epoch{1};
    quint64 ticket = 0;
    QMetaObject::Connection barrier, lost, shown;
    void scroll(QQuickItem *reader);
    void expire(const char *reason) {
        ++epoch;
        if (trace) trace(reason, epoch.load());
        ticket = 0;
    }""",
    )
    hook(
        h,
        "class DocumentSurface :",
        """class ReaderMotion : public QObject {
    Q_OBJECT
    QML_ATTACHED(ReaderMotion)
public:
    using QObject::QObject;
    static ReaderMotion *qmlAttachedProperties(QObject *reader) { return new ReaderMotion(reader); }
    Q_INVOKABLE void changed(QQuickItem *item);
};

class DocumentSurface :""",
    )
    path = base / "source/src/QMarkdown/private" / h
    with path.open("a") as out:
        out.write(
            "\nQML_DECLARE_TYPEINFO(QMarkdownPrivate::ReaderMotion, QML_HAS_ATTACHED_PROPERTIES)\n"
        )
    hook(
        "viewstate.cpp",
        "qmlRegisterType<QMarkdownPrivate::DocumentSurface>",
        """qmlRegisterUncreatableType<QMarkdownPrivate::ReaderMotion>("QMarkdown.Private", 1, 0, "ReaderMotion", "attached");
    qmlRegisterType<QMarkdownPrivate::DocumentSurface>""",
    )
    hook(
        "../MarkdownReader.qml",
        "import QtQuick",
        "import QtQuick\nimport QMarkdown.Private",
    )
    hook(
        "../MarkdownReader.qml",
        "    id: reader",
        """    id: reader
    onContentYChanged: ReaderMotion.changed(markdownView)""",
    )
    hook(
        cpp,
        "disconnect(tick);",
        """expire("window");
        disconnect(barrier);
        disconnect(lost);
        disconnect(shown);
        if (w) {
            barrier = connect(w, &QQuickWindow::beforeSynchronizing, this,
                              [this] { ++epoch; }, Qt::DirectConnection);
            lost = connect(w, &QQuickWindow::sceneGraphInvalidated, this,
                           [this] { ++epoch; }, Qt::DirectConnection);
            shown = connect(w, &QWindow::visibleChanged, this, [this] { expire("visibility"); });
        }
        disconnect(tick);""",
    )
    hook(
        cpp,
        "connect(this, &DocumentSurface::presentationChanged",
        """connect(this, &QQuickItem::visibleChanged, this, [this] { expire("visibility"); });
    connect(this, &DocumentSurface::coordinatorChanged, this, [this] { expire("coordinator"); });
    connect(this, &DocumentSurface::presentationChanged""",
    )
    hook(
        cpp,
        "connect(view, &ViewState::selectionViewportChanged,",
        """connect(view, &ViewState::selectionViewportChanged, this, [this] { expire("viewport"); });
        connect(view, &ViewState::documentChanged, this, [this] { expire("document"); });
        connect(view, &ViewState::selectionViewportChanged,""",
    )
    hook(
        cpp,
        "void DocumentSurface::sync()",
        """
void ReaderMotion::changed(QQuickItem *item)
{
    if (item)
        if (auto surface = item->findChild<DocumentSurface *>(QString(), Qt::FindDirectChildrenOnly))
            surface->scroll(qobject_cast<QQuickItem *>(parent()));
}

void DocumentSurface::scroll(QQuickItem *reader)
{
    const auto current = epoch.load();
    const bool valid = reader && view && view->selectionViewport() == reader &&
        window() && reader->window() == window() && window()->isVisible() && isVisible() &&
        reader->isVisible() && reader->isAncestorOf(this);
    const bool settled = exact() && frame->tilesExact && composed.load() == serial && !frame->prefetch;
    const bool eligible = valid && (policy == Every || (policy == Settled && settled));
    if (trace) {
        trace("scroll", current);
        trace("requested", serial);
        trace("publishedGeneration", frame ? frame->generation : 0);
        trace("painted", paintedGeneration);
        trace("composed", composed.load());
        trace("flags", valid | (exact() << 1) | ((frame && frame->tilesExact) << 2)
                      | ((frame && frame->prefetch) << 3) | (dirty << 4));
        trace("eligible", eligible);
    }
    if (ticket == current && valid) {
        if (trace) trace("coalesce", current);
    } else if (eligible) {
        if (trace) trace("early", current);
        update();
        ticket = current;
        if (trace) trace("earlyReturn", current);
    } else if (trace) trace(valid ? "ineligible" : "unrelated", current);
}

void DocumentSurface::sync()""",
    )
    hook(
        cpp,
        'if (trace) trace("calculate", revisionSnap);',
        """const auto current = epoch.load();
    suppressAlignment = ticket == current && isVisible() && window()->isVisible();
    if (trace) trace(suppressAlignment ? (snap == delta ? "unchanged" : "consume") :
                     ticket ? "expired" : "ordinary", current);
    ticket = 0;
    if (trace) trace("calculate", revisionSnap);""",
    )


if __name__ == "__main__":
    for sdk in VERSIONS:
        prepare_updates.build(
            BASE,
            reader,
            "-DM56_ALIGNMENT=ON",
            "-DM57_PHASE=ON",
            "-DM59_READER=ON",
            sdk=sdk,
        )
