"""Build the shared M5.6 control and treatment Release viewer."""

from prepare import ROOT
from prepare_updates import build, probes

BASE = ROOT / "build/m56"


def alignment(hook):
    probes(hook)
    hook(
        "documentsurface.h",
        "bool publishing = false;",
        """bool publishing = false, suppressAlignment = false, hasMatrix = false;
    quint64 revisionSnap = 0, matrixRevision = 0, matrices = 0;
    QPointF appliedSnap;
    QPointF requestedSnap() const { return snap; }""",
    )
    source = "documentsurface.cpp"
    hook(
        source,
        "if (snap != delta) {",
        """if (trace) trace("calculate", revisionSnap);
    if (snap != delta) {""",
    )
    hook(
        source,
        'tracedUpdate("alignment");',
        """++revisionSnap;
        if (trace) trace("assigned", revisionSnap);
        if (suppressAlignment) {
            if (trace) trace("suppressed", serial);
            if (trace) trace("surfaceReturn", serial);
        } else {
            tracedUpdate("alignment");
        }""",
    )
    hook(source, "delete old;", "hasMatrix = false; delete old;")
    hook(
        source,
        "root->setMatrix(matrix);",
        """root->setMatrix(matrix);
    appliedSnap = QPointF(matrix(0, 3), matrix(1, 3));
    matrixRevision = revisionSnap;
    hasMatrix = true;
    ++matrices;""",
    )


if __name__ == "__main__":
    build(BASE, alignment, "-DM56_ALIGNMENT=ON")
