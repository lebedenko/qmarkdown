pragma ComponentBehavior: Bound
import QtQuick

Flickable {
    id: reader
    property alias view: markdownView
    clip: true
    contentWidth: width
    contentHeight: markdownView.contentHeight
    flickableDirection: Flickable.VerticalFlick

    function scrollTo(y: real) {
        contentY = Math.max(0, Math.min(Math.max(0, contentHeight - height), y))
    }

    MarkdownView {
        id: markdownView
        width: reader.width
        height: Math.max(reader.height, contentHeight)
        viewport: reader
        codeBlockViewportHeight: reader.height
        onScrollAdjustmentRequested: function(deltaY) { reader.scrollTo(reader.contentY + deltaY) }
        onNavigationRequested: function(target) {
            const mapped = markdownView.mapToItem(reader.contentItem, target.x, target.y)
            reader.scrollTo(mapped.y)
        }
        onSelectionScrollRequested: function(deltaY) {
            reader.scrollTo(reader.contentY + deltaY)
        }
    }
}
