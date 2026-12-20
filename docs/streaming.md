# Streaming Markdown

Streaming is opt-in. All views publish parsed content asynchronously, including
views that receive a complete source string. A standalone `MarkdownView`
owns a local `MarkdownDocument` until a host attaches one. An attached document
owns the source, streaming settings, dialect options, `baseUrl` and
`resourcePolicy`. Write those properties directly on the document. Conflicting
writes through a view produce a warning. Detaching restores the local document.
Selection, style, Find, syntax highlighting and native extensions belong to
each view.

```qml
import QMarkdown 1.18
MarkdownView {
    id: response
    streamingEnabled: true
}
// For each received chunk:
// response.appendMarkdown(chunk)
// Request processing without waiting for the batch timer.
// response.flushMarkdown()
```

Alternatively, bind `markdown` to a host-owned growing string and append to
that string. Calling `appendMarkdown()` writes the view’s source, which an
existing binding can overwrite. Empty appends and identical assignments do nothing.

Accepted source and `markdownChanged` are immediate. Derived blocks, selection,
Find results, headings and links reflect the most recently published snapshot.
During streaming, the first change starts a 16 ms timer. Later chunks leave
the timer running. Turning streaming off or calling `flushMarkdown()` requests
processing immediately. Neither operation waits for the parser.

Wait for `document.publicationPending` to clear and check `document.revision`
before reading derived content. Replacements and option changes supersede
obsolete work. URL and policy changes cancel unauthorized resource requests.
Geometry can continue changing after publication. Observe `layoutPending`
and `contentHeightExact` before positioning content. A `MarkdownReader`
exposes these through `view` and corrects its reading position as geometry
settles. Embedded hosts supply a viewport and handle `scrollAdjustmentRequested`.

Every published snapshot uses a complete static parse of the accepted source. Unfinished emphasis, links, fences and tables behave exactly as static partial source does. Later definitions may change earlier blocks. Streaming does not freeze completed paragraphs or add special syntax recovery.

Views reuse unchanged layout and tile data across compatible publications. Retained images and requests keep their original deadlines and failure outcomes while resource settings remain unchanged. Replacement or resource-setting changes cancel the previous resource generation. Selections survive only across unchanged semantic ranges; surviving focused links and Find occurrences are retained without requesting automatic navigation.

Hosts decide whether to follow the stream. Built-in height-limited fenced-code viewports follow appended code when within one logical pixel of their old bottom, including the first overflow. Scrolling up pauses internal following; returning to bottom resumes it. Initially long blocks start at the top. `flushMarkdown()` uses the same rules and does not signal end-of-stream. Closing the fence or appending outside it preserves its final position. Full parsing still scales with complete document size at each publication; batching and retained layout and resources reduce repeated work but do not provide incremental parsing or guaranteed throughput.

The playground's Start stream, Stop / flush and Reset stream controls use deterministic chunks of the selected sample. The source editor owns the growing source binding.
