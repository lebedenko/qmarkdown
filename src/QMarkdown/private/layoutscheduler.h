#pragma once
#include <QtGlobal>
#include <functional>

namespace QMarkdownPrivate
{
struct LayoutScheduler {
    static quint64 nextDocument();
    static void submit(quint64 document, std::function<void()> job, bool background = false);
    static int peakQueue();
    static constexpr int workers = 2;
};
} // namespace QMarkdownPrivate
