void DocumentSurface::finishPublication(const char *reason, bool repaint)
{
    if (!pendingId) return;
    fallback.stop();
    if (trace) trace(reason, pendingId);
    pendingId = 0;
    if (repaint) tracedUpdate("flush");
}

void DocumentSurface::stopMotion()
{
    coveredEpoch = motionRequest = 0;
    finishPublication("stop", true);
}

bool DocumentSurface::validReader(QQuickItem *reader) const
{
    return reader && view && view->selectionViewport() == reader &&
        window() && reader->window() == window() && window()->isVisible() && isVisible() &&
        reader->isVisible() && reader->isAncestorOf(this);
}

void DocumentSurface::publishUpdate()
{
    const auto reader = motionReader.data();
    const auto hz = window() && window()->screen() ? window()->screen()->refreshRate() : 0.;
    const int delay = hz >= 1 && qIsFinite(hz) ? qCeil(1000. / hz) : 0;
    const bool valid = validReader(reader);
    const bool geometry = valid && visibleRect.isValid() && width() == lastWidth &&
        scale == window()->effectiveDevicePixelRatio() &&
        mapRectFromItem(reader, reader->boundingRect()) == visibleRect && frame->top == visibleRect.top();
    const int flags = valid | (geometry << 1) | (exact() << 2) | (frame->tilesExact << 3) |
        (frame->viewportExact << 4) | (frame->prefetch << 5);
    const auto current = epoch.load();
    const bool eligible = (flags & 31) == 31 && delay && motionRequest == serial &&
        current == coveredEpoch + 1 && composed.load() == serial - 1 &&
        paintedGeneration == serial - 1;
    if (trace) {
        trace("pubId", publication);
        trace("pubEpoch", current);
        trace("pubFlags", flags);
        trace("delayMs", delay);
        trace("opportunity", eligible);
    }
    if (coalesced && eligible) {
        if (trace) trace(pendingId ? "replace" : "defer", publication);
        if (!pendingId) fallback.start(delay);
        pendingId = publication;
    } else {
        finishPublication("superseded", false);
        tracedUpdate("publication");
    }
}
