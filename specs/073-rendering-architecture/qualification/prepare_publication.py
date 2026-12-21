"""M5.11 disposable reader and publication instrumentation."""

from prepare import HERE, ROOT, VERSIONS
from prepare_reader import reader
from prepare_updates import build

BASE = ROOT / "build/m511"


def publication(hook):
    reader(hook, BASE)
    hook(
        "../../../tests/tst_surface.cpp",
        "    void windows()",
        (HERE / "publication_cases.inc").read_text() + "\n    void windows()",
    )
    h = "documentsurface.h"
    c = "documentsurface.cpp"
    hook(h, "#pragma once", "#pragma once\n#include <QTimer>")
    hook(
        h,
        "    Policy policy",
        """    bool coalesced = false;
    QTimer fallback;
    QPointer<QQuickItem> motionReader;
    quint64 pendingId = 0, coveredEpoch = 0, motionRequest = 0;
    void publishUpdate();
    void stopMotion();
    bool validReader(QQuickItem *) const;
    void finishPublication(const char *, bool);
    Policy policy""",
    )
    hook(
        h,
        "        ++epoch;",
        """        coveredEpoch = motionRequest = 0;
        finishPublication(!qstrcmp(reason, "window") || !qstrcmp(reason, "document") ||
                          !qstrcmp(reason, "lost") ? "cancel" : "stop",
                          qstrcmp(reason, "window") && qstrcmp(reason, "document") && qstrcmp(reason, "lost"));
        ++epoch;""",
    )
    hook(
        "surfaceaccessibility.cpp",
        "DocumentSurface::~DocumentSurface()\n{",
        """DocumentSurface::~DocumentSurface()
{
    finishPublication("cancel", false);""",
    )
    hook(
        c,
        "DocumentSurface::DocumentSurface()\n{",
        (HERE / "publication.inc").read_text()
        + """
DocumentSurface::DocumentSurface()
{
    fallback.setSingleShot(true);
    fallback.setTimerType(Qt::PreciseTimer);
    connect(&fallback, &QTimer::timeout, this, [this] { finishPublication("fallback", true); });
    connect(this, &DocumentSurface::correction, this, &DocumentSurface::stopMotion);""",
    )
    hook(
        c,
        "[this] { ++epoch; }, Qt::DirectConnection);\n            shown",
        """[this] {
                               const auto loss = ++epoch;
                               QMetaObject::invokeMethod(this, [this, loss] {
                                   if (coveredEpoch && coveredEpoch < loss) expire("lost");
                               }, Qt::QueuedConnection);
                           }, Qt::DirectConnection);
            shown""",
    )
    hook(
        c,
        'tracedUpdate(publishing ? "publication" : "highlights");',
        'if (publishing) publishUpdate(); else tracedUpdate("highlights");',
    )
    hook(c, "    dirty = true;", "    stopMotion();\n    dirty = true;")
    hook(
        c,
        "    if (ticket == current && valid)",
        """    if (!valid || motionReader != reader) stopMotion();
    motionReader = reader;
    if (ticket == current && valid)""",
    )
    hook(
        c,
        '        if (trace) trace("early", current);',
        """        finishPublication("take", false);
        if (trace) trace("early", current);""",
    )
    hook(
        c,
        "    if (trace) trace(suppressAlignment ?",
        """    const bool continuous = suppressAlignment && coveredEpoch && current == coveredEpoch + 1;
    if (!suppressAlignment) stopMotion();
    coveredEpoch = suppressAlignment ? current : 0;
    motionRequest = 0;
    if (trace) trace(suppressAlignment ?""",
    )
    hook(
        c,
        "    r.generation = ++serial;",
        "    r.generation = ++serial;\n    if (continuous) motionRequest = serial;",
    )
    hook(
        h,
        "    Q_INVOKABLE void changed",
        "    Q_INVOKABLE void stopped(QQuickItem *item);\n    Q_INVOKABLE void changed",
    )
    hook(
        c,
        "void ReaderMotion::changed",
        """void ReaderMotion::stopped(QQuickItem *item)
{
    if (item)
        if (auto s = item->findChild<DocumentSurface *>(QString(), Qt::FindDirectChildrenOnly))
            s->stopMotion();
}

void ReaderMotion::changed""",
    )
    hook(
        "../MarkdownReader.qml",
        "    onContentYChanged:",
        "    onMovementEnded: ReaderMotion.stopped(markdownView)\n    onContentYChanged:",
    )


if __name__ == "__main__":
    for sdk in VERSIONS:
        build(
            BASE,
            publication,
            "-DM56_ALIGNMENT=ON",
            "-DM57_PHASE=ON",
            "-DM59_READER=ON",
            "-DM511_PUBLICATION=ON",
            sdk=sdk,
        )
