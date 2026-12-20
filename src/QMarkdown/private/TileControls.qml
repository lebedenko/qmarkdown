pragma ComponentBehavior: Bound
import QtQuick
import QMarkdown.Private

Item {
    id: surface
    required property var block
    required property ViewState coordinator
    required property DocumentSurface owner
    x: block.rect.x
    y: block.rect.y
    width: block.rect.width
    height: block.rect.height
    readonly property real lineHeight: block.lineHeight
    function readerMoved() {
        owner.pan(block.key, Qt.point(viewport.contentX, viewport.contentY))
    }
    onBlockChanged: {
        if (viewport && !viewport.moving) {
            viewport.contentX = block.offset.x
            viewport.contentY = block.offset.y
        }
    }
    Flickable {
        id: viewport
        objectName: "codeViewport"
        property bool codeSourceViewport: true
        Component.onCompleted: surface.coordinator.registerSourceViewport(viewport)
        x: surface.block.viewport.x
        y: surface.block.viewport.y
        width: surface.block.viewport.width
        height: surface.block.viewport.height
        contentWidth: Math.max(width, surface.block.extent.width)
        contentHeight: Math.max(height, surface.block.extent.height)
        boundsBehavior: Flickable.StopAtBounds
        interactive: false
        DragHandler {
            enabled: viewport.contentHeight > viewport.height || viewport.contentWidth > viewport.width
            acceptedDevices: PointerDevice.TouchScreen
            target: null
            property point previous: Qt.point(0, 0)
            onActiveChanged: previous = Qt.point(0, 0)
            onActiveTranslationChanged: {
                if (!active) return
                const dx = previous.x - activeTranslation.x, dy = previous.y - activeTranslation.y
                previous = activeTranslation
                const oldY = viewport.contentY
                viewport.contentX = Math.max(0, Math.min(viewport.contentX + dx, viewport.contentWidth - viewport.width))
                viewport.contentY = Math.max(0, Math.min(oldY + dy, viewport.contentHeight - viewport.height))
                surface.readerMoved()
                const remaining = dy - (viewport.contentY - oldY)
                if (remaining !== 0) surface.coordinator.selectionScrollRequested(remaining)
            }
        }
        onContentXChanged: if (contentX !== surface.block.offset.x) surface.readerMoved()
        onContentYChanged: if (contentY !== surface.block.offset.y) surface.readerMoved()
        function sourceReaderMoved() { surface.readerMoved() }
        SelectionRegistration { coordinator: surface.coordinator; item: viewport; kind: ViewState.TextSelection }
    }
    SourceWheelArea {
        anchors.fill: parent
        sourceViewport: viewport
        lineHeight: surface.lineHeight
        onSourceMoved: surface.readerMoved()
    }
    SyntaxRequest {
        id: syntaxRequest
        retainPrefix: true
        source: surface.block.source
        language: surface.block.language
        provider: surface.coordinator.syntaxHighlightingProvider
        theme: surface.coordinator.syntaxTheme
        enabled: surface.visible && !surface.block.formula && surface.block.fenced && surface.coordinator.syntaxHighlightingEnabled
        onRangesChanged: if (surface.owner && surface.block) surface.owner.syntax(surface.block.key, syntaxRequest)
    }
    required property Component actions
    signal copyRequested(string text)
    CodeActionHost {
        id: header
        x: surface.block.inset
        y: surface.block.padding
        width: Math.max(1, surface.width - 2 * x)
        language: surface.block.language
        infoString: surface.block.info
        codeText: surface.block.source
        fenced: surface.block.fenced
        actions: surface.block.standalone ? null : surface.actions
        coordinator: surface.coordinator
        sourceIdentity: surface.block.key
        viewportAvailable: surface.visible
        onCopyRequested: function(text) { surface.copyRequested(text) }
        onHeightChanged: if (surface.owner && surface.block && surface.visible)
            surface.owner.measure(surface.block.key, height)
    }
    Item {
        id: gutter
        x: surface.block.inset
        y: viewport.y
        width: surface.block.gutter
        height: viewport.height
        SelectionRegistration { coordinator: surface.coordinator; item: gutter; kind: ViewState.ActionSelection }
    }
    component SourceScrollBar: Item {
        id: bar
        required property int orientation
        readonly property bool vertical: orientation === Qt.Vertical
        readonly property real extent: vertical ? viewport.contentHeight : viewport.contentWidth
        readonly property real span: vertical ? viewport.height : viewport.width
        readonly property real position: extent > 0 ? (vertical ? viewport.contentY : viewport.contentX) / extent : 0
        readonly property real size: extent > 0 ? Math.min(1, span / extent) : 1
        readonly property bool active: viewport.moving || barHover.hovered
        property Item hostItem: null
        property var callbackToken: null
        function requestPosition(value: real) {
            if (!Number.isFinite(value)) return
            const offset = Math.max(0, Math.min(1 - size, value)) * extent
            if (vertical) viewport.contentY = offset
            else viewport.contentX = offset
            surface.readerMoved()
        }
        function rebuild() {
            if (callbackToken) callbackToken.active = false
            const validity = { active: true }
            callbackToken = validity
            if (hostItem) { hostItem.visible = false; hostItem.destroy(); hostItem = null }
            const component = surface.coordinator.codeBlockScrollBar
            if (!visible || !component) return
            const created = surface.coordinator.createHostComponent(component, bar, {
                orientation: orientation, position: position, size: size, active: active,
                requestPosition: function(value) { if (validity.active && bar.visible) bar.requestPosition(value) }
            })
            if (!validity.active) { if (created) created.destroy(); return }
            const item = created as Item
            if (!surface.coordinator.validCodeScrollBar(item)) {
                validity.active = false
                if (created) created.destroy()
                return
            }
            hostItem = item
            item.width = Qt.binding(function() { return bar.width })
            item.height = Qt.binding(function() { return bar.height })
        }
        HoverHandler { id: barHover }
        Binding { target: bar.hostItem; property: "position"; value: bar.position; when: bar.hostItem !== null }
        Binding { target: bar.hostItem; property: "size"; value: bar.size; when: bar.hostItem !== null }
        Binding { target: bar.hostItem; property: "active"; value: bar.active; when: bar.hostItem !== null }
        onVisibleChanged: rebuild()
        Component.onCompleted: rebuild()
        Component.onDestruction: { if (callbackToken) callbackToken.active = false }
        Connections { target: surface.coordinator; function onCodeBlockSettingsChanged() { bar.rebuild() } }
        readonly property string source: surface.block.source
        onSourceChanged: if (callbackToken) rebuild()
        Rectangle {
            visible: !bar.hostItem
            color: surface.coordinator.style.codeBlock.lineNumberColor
            opacity: bar.active ? 0.8 : 0.4
            radius: 3
            x: bar.vertical ? 2 : bar.position * bar.width
            y: bar.vertical ? bar.position * bar.height : 2
            width: bar.vertical ? 6 : Math.max(6, bar.size * bar.width)
            height: bar.vertical ? Math.max(6, bar.size * bar.height) : 6
        }
        MouseArea {
            id: pointer
            anchors.fill: parent
            enabled: !bar.hostItem
            hoverEnabled: true
            function moveTo(mouse) { bar.requestPosition((bar.vertical ? mouse.y / height : mouse.x / width) - bar.size / 2) }
            onPressed: function(mouse) { moveTo(mouse) }
            onPositionChanged: function(mouse) { if (pressed) moveTo(mouse) }
        }
        SelectionRegistration { coordinator: surface.coordinator; item: bar; kind: ViewState.ActionSelection }
    }
    SourceScrollBar {
        orientation: Qt.Vertical
        x: viewport.x + viewport.width
        y: viewport.y
        width: 10; height: viewport.height
        visible: viewport.contentHeight > viewport.height
    }
    SourceScrollBar {
        orientation: Qt.Horizontal
        x: viewport.x; y: viewport.y + viewport.height
        width: viewport.width; height: 10
        visible: viewport.contentWidth > viewport.width
    }
}
