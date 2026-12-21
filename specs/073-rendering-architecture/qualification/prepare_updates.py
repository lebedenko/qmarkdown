"""Build the M5.5 Release copy without replacing prior qualification builds."""

import subprocess

from prepare import HERE, ROOT, instrument

BASE = ROOT / "build/m55"
SDK = "6.12.0"


def probes(hook):
    header = "documentsurface.h"
    source = "documentsurface.cpp"
    hook(
        header,
        "    DocumentSurface();",
        """    DocumentSurface();
    std::function<void(const char *, quint64)> trace;
    quint64 requestedGeneration() const { return serial; }
    quint64 paintedGeneration = 0, publication = 0, paintedPublication = 0;
    bool publishing = false;
    void tracedUpdate(const char *reason) {
        if (trace) trace(reason, serial);
        update();
        if (trace) trace("surfaceReturn", serial);
    }""",
    )
    hook(
        source, "delete old;", "paintedGeneration = paintedPublication = 0; delete old;"
    )
    hook(
        source,
        "if (frame->tilesExact) composed",
        "paintedGeneration = frame->generation; paintedPublication = publication; if (frame->tilesExact) composed",
    )
    hook(
        source,
        "frame = result;",
        'frame = result; ++publication; if (trace) trace("published", serial);',
    )
    hook(
        source,
        "layout.request(std::move(r));",
        'if (trace) trace("layout", serial); layout.request(std::move(r));',
    )
    hook(
        source,
        "layout.request({});",
        'if (trace) trace("reset", serial); layout.request({});',
    )
    hook(
        source,
        "refreshHighlights();",
        "publishing = true; refreshHighlights(); publishing = false;",
    )
    hook(
        source,
        "highlights.clear();\n    update();",
        'highlights.clear();\n    tracedUpdate(publishing ? "publication" : "highlights");',
    )
    for prefix, reason in [
        ("if (hovering) unsetCursor();\n    ", "invalidate"),
        ("pendingLink = -1;\n            ", "focus"),
        ("selectionColor = s->selectionBackgroundColor();\n        ", "selection"),
        ("snap = delta;\n        ", "alignment"),
        ("emit controlsChanged();\n        ", "clear"),
    ]:
        hook(source, prefix + "update();", prefix + f'tracedUpdate("{reason}");')
    for signal in ("DocumentSurface::colorsChanged", "LinkController::colorChanged"):
        hook(
            source,
            f"&{signal}, this, &QQuickItem::update",
            f'&{signal}, this, [this] {{ tracedUpdate("color"); }}',
        )


def build(base=BASE, hooks=probes, *viewer_flags, sdk=SDK):
    source = base / "source"
    instrument(source, hooks)
    dest = base / sdk
    for src, path, target in (
        (source, dest, "QMarkdownPlugin"),
        (HERE, dest / "pacing-driver", "viewer"),
    ):
        subprocess.run(
            [
                "cmake",
                "-G",
                "Ninja",
                "-S",
                src,
                "-B",
                path,
                "-DCMAKE_BUILD_TYPE=Release",
                *(viewer_flags if src == HERE else ()),
                f"-DCMAKE_PREFIX_PATH={ROOT}/build/qt-{sdk}",
                "-DM55_UPDATES=ON" if src == HERE else "-DBUILD_TESTING=ON",
            ],
            check=True,
        )
        subprocess.run(
            ["cmake", "--build", path, "-j12", "--target", target], check=True
        )


if __name__ == "__main__":
    build()
