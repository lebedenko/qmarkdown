# QMarkdown 2.0 — Document rendering architecture

## 1. Objectives and architectural direction

Redesign QMarkdown as a high-performance, reusable document rendering library suitable for:

- Standalone Markdown viewers.
- File manager previews.
- Live editor previews.
- AI chat applications with streaming responses.
- Applications displaying many independent Markdown documents.

The architecture should follow established document-rendering principles, including reusable prepared geometry, viewport-aware rendering, cached surfaces and asynchronous preparation.

### Accepted decisions

| Area | QMarkdown 2.0 |
|---|---|
| Rendering | Qt QPainter raster tiles |
| GPU composition | Native Qt Quick scene graph |
| Graphics APIs | OpenGL and Vulkan |
| Minimum Qt | 6.8 |
| New rendering dependencies | None |
| Document zoom | Responsive, with text reflow |
| Scrolling | Embedded and standalone integrations |
| Existing capabilities | Full feature parity |
| API compatibility | Breaking changes permitted |
| Release version | 2.0.0 |

The existing ten rendering configurations have received owner visual acceptance for their application-rendered frames. Their research remains available as historical evidence.

The new architecture will prioritize end-to-end document rendering performance and desktop presentation quality.

## 2. Target architecture

```mermaid
flowchart TD
    A[Markdown source] --> B[MarkdownDocument]
    B --> C[Private parser]
    C --> D[Semantic document model]
    D --> E[Document layout engine]
    E --> F[Prepared drawing commands]
    E --> G[Interaction geometry]
    F --> H[Viewport-aware tile renderer]
    H --> I[Raster tile cache]
    I --> J[Qt Quick scene graph]
    G --> J
    J --> K[MarkdownView]
    K --> L[Host-owned viewport]
    K --> M[MarkdownReader]
```

### Document model

- Retain the existing CommonMark/GFM parser and semantic representation.
- Assign stable identities to retained document blocks across streaming updates.
- Preserve source mappings, plain-text projections, links, headings, footnotes and resource references independently of visual items.
- Parse each document once per published revision, allowing multiple views to consume it.
- Perform parsing and expensive preparation asynchronously using immutable snapshots and generation-checked results.

Initially retain complete snapshot parsing for semantic correctness, including references that can affect earlier document content. Optimize incremental parsing later if profiling demonstrates a material need.

### Layout engine

Replace the current QML-driven document layout with a private C++ layout engine.

The engine will:

- Calculate paragraph wrapping, shaping, spacing, indentation, table geometry and inline-object placement.
- Produce authoritative geometry for drawing, selection, hit testing and navigation.
- Reuse prepared layouts for unchanged content.
- Maintain an indexed sequence of block positions and heights for efficient viewport lookup.
- Refine estimated block heights asynchronously, prioritizing visible content and preserving the reading anchor.

Reuse the existing `QTextLayout`-based shaping and padded-inline geometry where correct. Extract this logic from visual items, retain positioned glyph runs, and eliminate repeated range and glyph scans where profiling identifies expensive operations.

### Tile-based rendering

Render standard document content into cached QImage tiles using QPainter.

- Use 512 × 512 physical-pixel tiles with a small guard area for antialiasing and clipped edges.
- Render only visible regions and nearby prefetched content.
- Retain separate background and foreground layers so selection, search highlights and keyboard focus can update independently.
- Upload completed tiles to native scene-graph textures through public Qt APIs.
- Reuse textures during scrolling and avoid rerasterizing content because its viewport position changed.
- Rasterize newly exposed regions at their actual device resolution.
- Keep tile composition aligned to physical pixels to prevent unnecessary fractional texture sampling.

Layout and rasterization will run on a bounded, shared two-worker scheduler. Thread-affine font resources and glyph runs stay on their owning worker, while immutable geometry and completed images cross thread boundaries. [Qt glyph-run threading requirements](https://doc.qt.io/qt-6.8/qglyphrun.html)

Qt Quick will own final GPU composition and graphics-device lifecycle.

### Invalidation strategy

| Operation | Required work |
|---|---|
| Scroll over cached content | Compose cached textures |
| Expose new content | Render newly required tiles |
| Selection or search change | Update interaction overlays |
| Color change | Repaint affected tiles |
| Window scaling change | Regenerate scale-dependent tiles |
| Document zoom or viewport resize | Relayout affected content |
| Append streaming content | Update affected document blocks |
| Image or math completion | Update affected geometry and tiles |
| Graphics-device recreation | Recreate GPU resources from valid cached content |

### Memory management

- Shared CPU raster cache with a default 128 MiB budget.
- GPU texture cache with a default 128 MiB budget per window.
- Shared prepared-layout cache with a default 128 MiB budget.
- Least-recently-used eviction, with visible resources prioritized.
- Permit the minimum storage required for an oversized visible viewport, while limiting prefetch and background caching.
- Bound queued work and cancel obsolete generations before publication.

Rendering memory and visual item counts must scale primarily with viewport size and active views. Semantic document storage may grow with document size.

## 3. Public API redesign

Introduce three primary QML types.

| Type | Responsibility |
|---|---|
| `MarkdownDocument` | Source, parsing options, streaming, semantic state and resource policy |
| `MarkdownView` | Embeddable document rendering surface, styling and interaction |
| `MarkdownReader` | Scrollable document viewer built on MarkdownView |

### Embedded integration

Suitable for chat feeds, file previews and host-owned scrollable layouts.

```qml
MarkdownDocument {
    id: document
    markdown: messageText
    gfmEnabled: true
}

MarkdownView {
    document: document
    viewport: chatViewport
    width: parent.width
    style: applicationMarkdownStyle
}
```

### Standalone integration

```qml
MarkdownReader {
    anchors.fill: parent

    view.document: MarkdownDocument {
        markdown: fileContent
        gfmEnabled: true
    }

    view.style: applicationMarkdownStyle
    view.zoom: 1.25
}
```

`MarkdownReader` will provide scrolling, clipping, navigation and reading-anchor restoration through a Flickable-based integration.

### API contracts

- Move source, streaming, dialect switches, base URL and resource authorization into `MarkdownDocument`.
- Keep typography, selection, search, navigation, highlighting configuration and custom presentation in `MarkdownView`.
- Expose document revision and publication state so hosts can observe asynchronous updates.
- Make `flushMarkdown()` request immediate publication of pending input asynchronously.
- Expose `contentHeight`, `contentHeightExact` and `layoutPending` on views.
- Support responsive document zoom from 50% to 400%, independent of desktop scaling.
- Provide scroll-adjustment notifications for embedded hosts when refined layout changes the reading anchor.
- Use the viewport for rendering visibility, clipping and selection autoscrolling.

The existing `MarkdownStyle`, resource policy and highlighting provider contracts will serve as foundations for the new API.

### Native QML extensions

Preserve custom fenced-block renderers, code-block actions and task indicator components as native QML Items.

Instantiate them only within or near the visible viewport. Retain measured dimensions while they are offscreen, expose stable block identities to hosts, and document their virtualized lifecycle.

Links, clipboard actions, visual identity and resource permissions remain host-controlled.

## 4. Implementation milestones

Deliver the architecture through reviewable milestones within Feature 073, recording the revised requirements, design, tasks, approval and verification.

| Milestone | Deliverable |
|---|---|
| M1 | Establish production performance baseline and 2.0 contracts |
| M2 | Implement document model and independent layout engine |
| M3 | Implement cached tile renderer and viewport composition |
| M4 | Restore complete feature parity and migrate interactions |
| M5 | Qualify production behavior |
| M6 | Deliver QMarkdown 2.0 |

### M1 — Baseline and specification

- Benchmark the released 1.18.0 implementation on the current workstation.
- Measure parsing, layout, first visible frame, scrolling, rasterization, texture uploads, item counts and memory separately.
- Preserve historical Feature 073 findings and document the new architecture decision.

### M2 — Document and layout foundations

- Introduce `MarkdownDocument` and asynchronous publication.
- Extract prepared text layout and interaction geometry from existing visual items.
- Implement stable block identities, progressive height estimation, viewport lookup and invalidation.

### M3 — Rendering and viewport integration

- Implement worker-based tile rasterization, bounded caching and scene-graph composition.
- Implement embedded `MarkdownView` and standalone `MarkdownReader`.
- Verify scrolling, zoom, fractional scaling and resource reuse through the actual library entry points.

### M4 — Feature parity

Integrate every documented 1.18 capability, including nested containers, tables, streaming, code-block scrolling, syntax highlighting, math, footnotes, images, selection, search, navigation, accessibility and custom QML components.

Replace the old native block-item rendering pipeline once the new implementation passes equivalent behavioral coverage.

### M5 — Qualification

Execute the acceptance gates below, resolve implementation defects and obtain owner visual review of actual desktop presentation.

Changes to the selected rendering architecture or support requirements require an updated owner-approved design.

### M6 — Release

- Set package version to `2.0.0`, QML module version to `2.0` and library `SOVERSION` to `2`.
- Migrate the bundled examples, playground and installed-consumer tests.
- Provide a 1.x → 2.0 migration guide.
- Complete the repository's full shared/static, minimum/development Qt packaging matrix.
- Prepare the stable release through the existing release workflow.

## 5. Verification and acceptance

The [approved M5.1 amendment](m5.1.md) qualifies 2.0 independently on the reference workstation with fixed fonts, fixtures and viewport dimensions. Historical 1.18.0 measurements are supplementary.

### Performance targets

| Metric | Initial 2.0 acceptance target |
|---|---|
| First visible frame, 100 KiB document | ≤ 200 ms |
| First visible frame, 1 MiB document | ≤ 500 ms |
| Complete layout, 100 KiB | ≤ 500 ms |
| Complete layout, 1 MiB | ≤ 2.5 s |
| Complete layout, dense 10 KiB formatted paragraph | ≤ 1 s |
| Warm scroll relayouts | Zero |
| Warm scroll raster repaints | Zero |
| Warm scroll texture uploads | Zero |
| Presentation intervals | 95% within 1.1 refresh periods |
| Presentation intervals | 99% within two refresh periods |
| Sustained scrolling stalls | No gap exceeding 100 ms |

Use p95 for latency targets and measure warm-scroll reuse when the required tiles are resident.

These are release qualification targets on the reference environment. Record actual measurements and identify any unmet gate before release.

### Visual quality and scaling

Test Qt 6.8.0 and 6.12.0 with both OpenGL and Vulkan at 100%, 125%, 150% and 200% desktop scaling.

Capture corresponding application frames and compositor output at physical resolution. Review text sharpness during both stationary presentation and movement, including responsive zoom, scale transitions and fractional-pixel scrolling.

Measure actual presentation timing through a test-only Wayland presentation observer. Keep screenshot capture, protocol logging and diagnostic instrumentation outside timed benchmark windows.

### Functional and stress coverage

- Complete CommonMark and supported GFM semantic regression suite.
- Mixed formatting, padded code, ligatures, bidi text, emoji and source mappings.
- Cross-block selection, accessibility, keyboard and pointer navigation.
- Large documents and long code blocks.
- A virtualized chat feed containing 200 independent documents.
- Streaming while scrolling, resizing, searching and selecting.
- Asynchronous resource completion, policy revocation and cancelled generations.
- Repeated window creation, destruction and graphics-resource recreation.
- Stable memory usage during prolonged scrolling and document replacement.

### Release condition

QMarkdown 2.0 is ready when the complete feature set, performance targets, desktop visual quality, supported graphics APIs and installed-consumer checks pass.

The owner reviews the actual viewing experience before release, with particular attention to scrolling smoothness and text quality.
