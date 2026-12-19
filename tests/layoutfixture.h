#pragma once
#include <QString>

inline QString workload(int bytes, bool dense) {
    // ASCII makes source bytes and UTF-16 character counts reproducible. Mixed
    // documents contain all four categories without enormous formatted paragraphs.
    const QString unit = dense ? "**a** *b* `c` " :
        "Plain text with several words to wrap at the fixed viewport width.\n\n"
        "A **strong** and *emphasized* paragraph with `code`.\n\n"
        "``` cpp\nint value = 42;\n```\n\n"
        "> - Outer\n>   - Inner **value**\n\n";
    QString result;
    while (result.size() + unit.size() <= bytes - 2) result += unit;
    result += QString(bytes - 2 - result.size(), u'x');
    result += "\n\n";
    if (result.toUtf8().size() != bytes) qFatal("Workload size mismatch");
    return result;
}
