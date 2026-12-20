qt_add_executable(qmarkdown-formatintervals-test tst_formatintervals.cpp
    ../src/QMarkdown/private/formatintervals.cpp)
target_include_directories(qmarkdown-formatintervals-test PRIVATE ../src/QMarkdown)
target_link_libraries(qmarkdown-formatintervals-test PRIVATE Qt6::Test)
add_test(NAME qmarkdown-formatintervals COMMAND qmarkdown-formatintervals-test)

qt_add_executable(qmarkdown-import-test tst_import.cpp)
target_link_libraries(qmarkdown-import-test PRIVATE QMarkdown::QMarkdown Qt6::Test)
if(NOT BUILD_SHARED_LIBS)
    target_link_libraries(qmarkdown-import-test PRIVATE QMarkdown::QMarkdownPlugin)
    target_compile_definitions(qmarkdown-import-test PRIVATE QMARKDOWN_STATIC)
endif()
add_test(NAME qmarkdown-import COMMAND qmarkdown-import-test)
set_tests_properties(qmarkdown-import PROPERTIES
    ENVIRONMENT "QT_QPA_PLATFORM=offscreen;QML_IMPORT_PATH=${CMAKE_BINARY_DIR}/qml")

qt_add_executable(qmarkdown-parser-test tst_parser.cpp ../src/QMarkdown/private/document.cpp ../src/QMarkdown/private/inline.cpp
    $<TARGET_OBJECTS:qmarkdown_cmark>)
target_include_directories(qmarkdown-parser-test PRIVATE ../third_party/cmark/src)
target_include_directories(qmarkdown-parser-test PRIVATE ../src/QMarkdown)
target_link_libraries(qmarkdown-parser-test PRIVATE Qt6::Test Qt6::Gui)
target_compile_definitions(qmarkdown-parser-test PRIVATE QMARKDOWN_GFM_FIXTURE="${CMAKE_CURRENT_SOURCE_DIR}/gfm/task-lists.json"
    QMARKDOWN_TABLE_FIXTURE="${CMAKE_CURRENT_SOURCE_DIR}/gfm/tables.json"
    QMARKDOWN_TAG_FILTER_FIXTURE="${CMAKE_CURRENT_SOURCE_DIR}/gfm/tag-filter.json"
    QMARKDOWN_AUTOLINK_FIXTURE="${CMAKE_CURRENT_SOURCE_DIR}/gfm/extended-autolinks.json"
    QMARKDOWN_STRIKE_FIXTURE="${CMAKE_CURRENT_SOURCE_DIR}/gfm/strikethrough.json")
add_test(NAME qmarkdown-parser COMMAND qmarkdown-parser-test)

# Test-only evidence for the bundled parser and production model, with offline fixtures.
find_package(Python3 3.9 REQUIRED COMPONENTS Interpreter)
qt_add_executable(qmarkdown-commonmark-probe commonmark/probe.cpp
    ../src/QMarkdown/private/document.cpp ../src/QMarkdown/private/inline.cpp
    $<TARGET_OBJECTS:qmarkdown_cmark>)
target_include_directories(qmarkdown-commonmark-probe PRIVATE ../third_party/cmark/src ../src/QMarkdown)
target_link_libraries(qmarkdown-commonmark-probe PRIVATE Qt6::Core Qt6::Gui)
add_test(NAME qmarkdown-commonmark-oracle
    COMMAND "${Python3_EXECUTABLE}" "${CMAKE_CURRENT_SOURCE_DIR}/commonmark/test_baseline.py"
        --probe "$<TARGET_FILE:qmarkdown-commonmark-probe>")
add_test(NAME qmarkdown-commonmark
    COMMAND "${Python3_EXECUTABLE}" "${PROJECT_SOURCE_DIR}/scripts/verify-commonmark.py"
        --probe "$<TARGET_FILE:qmarkdown-commonmark-probe>"
        --report "${CMAKE_CURRENT_BINARY_DIR}/commonmark-report.json")

qt_add_executable(qmarkdown-view-test tst_view.cpp)
target_compile_definitions(qmarkdown-view-test PRIVATE QMARKDOWN_COMMONMARK_FIXTURE="${CMAKE_CURRENT_SOURCE_DIR}/commonmark/spec.json")
target_include_directories(qmarkdown-view-test PRIVATE ../src/QMarkdown)
if(QMARKDOWN_BUILD_EXAMPLES)
    target_compile_definitions(qmarkdown-view-test PRIVATE QMARKDOWN_VIEWER_SOURCE="${PROJECT_SOURCE_DIR}/examples/viewer/Main.qml")
    target_link_libraries(qmarkdown-view-test PRIVATE Qt6::QuickControls2 qmarkdown-font-editor)
endif()
target_link_libraries(qmarkdown-view-test PRIVATE QMarkdown::QMarkdown Qt6::Test)
if(NOT BUILD_SHARED_LIBS)
    target_link_libraries(qmarkdown-view-test PRIVATE QMarkdown::QMarkdownPlugin)
    target_compile_definitions(qmarkdown-view-test PRIVATE QMARKDOWN_STATIC)
endif()
add_test(NAME qmarkdown-view COMMAND qmarkdown-view-test)
set_tests_properties(qmarkdown-view PROPERTIES
    ENVIRONMENT "QT_QPA_PLATFORM=offscreen;QML_IMPORT_PATH=${CMAKE_BINARY_DIR}/qml")

qt_add_executable(qmarkdown-resource-test tst_resources.cpp)
target_include_directories(qmarkdown-resource-test PRIVATE ../src/QMarkdown)
target_link_libraries(qmarkdown-resource-test PRIVATE QMarkdown::QMarkdown Qt6::Test)
add_test(NAME qmarkdown-resources COMMAND qmarkdown-resource-test)

if(QMARKDOWN_BUILD_EXAMPLES)
    qt_add_resources(qmarkdown-view-test "sample_images"
        PREFIX "/qmarkdown-samples" BASE "${PROJECT_SOURCE_DIR}/examples/viewer/images"
        FILES "${PROJECT_SOURCE_DIR}/examples/viewer/images/shapes.png" "${PROJECT_SOURCE_DIR}/examples/viewer/images/shapes.jpg")
endif()

if(QMARKDOWN_BUILD_BENCHMARKS)
    qt_add_executable(qmarkdown-inline-benchmark inlinebenchmark.cpp
        ../src/QMarkdown/private/formatintervals.cpp)
    target_include_directories(qmarkdown-inline-benchmark PRIVATE ../src/QMarkdown)
    target_link_libraries(qmarkdown-inline-benchmark PRIVATE Qt6::Core)
    target_compile_definitions(qmarkdown-inline-benchmark PRIVATE
        QMARKDOWN_BUILD_TYPE="$<IF:$<BOOL:$<CONFIG>>,$<CONFIG>,unspecified>"
        QMARKDOWN_COMPILER="${CMAKE_CXX_COMPILER_ID} ${CMAKE_CXX_COMPILER_VERSION}")
    qt_add_executable(qmarkdown-search-benchmark searchbenchmark.cpp)
    target_link_libraries(qmarkdown-search-benchmark PRIVATE QMarkdown::QMarkdown)
    qt_add_executable(qmarkdown-benchmark benchmark.cpp)
    target_include_directories(qmarkdown-benchmark PRIVATE ../src/QMarkdown)
    target_link_libraries(qmarkdown-benchmark PRIVATE QMarkdown::QMarkdown Qt6::Test)
    target_compile_definitions(qmarkdown-benchmark PRIVATE
        QMARKDOWN_BUILD_TYPE="$<IF:$<BOOL:$<CONFIG>>,$<CONFIG>,unspecified>"
        QMARKDOWN_COMPILER="${CMAKE_CXX_COMPILER_ID} ${CMAKE_CXX_COMPILER_VERSION}")
    if(NOT BUILD_SHARED_LIBS)
        target_link_libraries(qmarkdown-search-benchmark PRIVATE QMarkdown::QMarkdownPlugin)
        target_compile_definitions(qmarkdown-search-benchmark PRIVATE QMARKDOWN_STATIC)
        target_link_libraries(qmarkdown-benchmark PRIVATE QMarkdown::QMarkdownPlugin)
        target_compile_definitions(qmarkdown-benchmark PRIVATE QMARKDOWN_STATIC)
    endif()
endif()

qt_add_executable(qmarkdown-styling-test tst_styling.cpp)
target_include_directories(qmarkdown-styling-test PRIVATE ../src/QMarkdown)
target_link_libraries(qmarkdown-styling-test PRIVATE QMarkdown::QMarkdown Qt6::Test)
target_compile_definitions(qmarkdown-styling-test PRIVATE
    QMARKDOWN_PRESENTATION_DIR="${CMAKE_CURRENT_BINARY_DIR}/presentation")
if(NOT BUILD_SHARED_LIBS)
    target_link_libraries(qmarkdown-styling-test PRIVATE QMarkdown::QMarkdownPlugin)
    target_compile_definitions(qmarkdown-styling-test PRIVATE QMARKDOWN_STATIC)
endif()
add_test(NAME qmarkdown-styling COMMAND qmarkdown-styling-test)
add_test(NAME qmarkdown-styling-fractional COMMAND qmarkdown-styling-test)
set_tests_properties(qmarkdown-styling PROPERTIES
    ENVIRONMENT "QT_QPA_PLATFORM=offscreen;QML_IMPORT_PATH=${CMAKE_BINARY_DIR}/qml")
set_tests_properties(qmarkdown-styling-fractional PROPERTIES
    ENVIRONMENT "QT_QPA_PLATFORM=offscreen;QT_SCALE_FACTOR=1.25;QML_IMPORT_PATH=${CMAKE_BINARY_DIR}/qml")

qt_add_executable(qmarkdown-selection-test tst_selection.cpp)
target_include_directories(qmarkdown-selection-test PRIVATE ../src/QMarkdown)
target_link_libraries(qmarkdown-selection-test PRIVATE QMarkdown::QMarkdown Qt6::Test)
if(NOT BUILD_SHARED_LIBS)
    target_link_libraries(qmarkdown-selection-test PRIVATE QMarkdown::QMarkdownPlugin)
    target_compile_definitions(qmarkdown-selection-test PRIVATE QMARKDOWN_STATIC)
endif()
add_test(NAME qmarkdown-selection COMMAND qmarkdown-selection-test)
add_test(NAME qmarkdown-selection-fractional COMMAND qmarkdown-selection-test)
set_tests_properties(qmarkdown-selection PROPERTIES
    ENVIRONMENT "QT_QPA_PLATFORM=offscreen;QML_IMPORT_PATH=${CMAKE_BINARY_DIR}/qml")
set_tests_properties(qmarkdown-selection-fractional PROPERTIES
    ENVIRONMENT "QT_QPA_PLATFORM=offscreen;QT_SCALE_FACTOR=1.25;QML_IMPORT_PATH=${CMAKE_BINARY_DIR}/qml")

qt_add_executable(qmarkdown-renderers-test tst_renderers.cpp)
target_include_directories(qmarkdown-renderers-test PRIVATE ../src/QMarkdown)
target_link_libraries(qmarkdown-renderers-test PRIVATE QMarkdown::QMarkdown Qt6::Test)
if(NOT BUILD_SHARED_LIBS)
    target_link_libraries(qmarkdown-renderers-test PRIVATE QMarkdown::QMarkdownPlugin)
    target_compile_definitions(qmarkdown-renderers-test PRIVATE QMARKDOWN_STATIC)
endif()
add_test(NAME qmarkdown-renderers COMMAND qmarkdown-renderers-test)
set_tests_properties(qmarkdown-renderers PROPERTIES
    ENVIRONMENT "QT_QPA_PLATFORM=offscreen;QML_IMPORT_PATH=${CMAKE_BINARY_DIR}/qml")

qt_add_executable(qmarkdown-reading-test tst_reading.cpp)
target_include_directories(qmarkdown-reading-test PRIVATE ../src/QMarkdown)
target_link_libraries(qmarkdown-reading-test PRIVATE QMarkdown::QMarkdown Qt6::Test)
if(NOT BUILD_SHARED_LIBS)
    target_link_libraries(qmarkdown-reading-test PRIVATE QMarkdown::QMarkdownPlugin)
    target_compile_definitions(qmarkdown-reading-test PRIVATE QMARKDOWN_STATIC)
endif()
add_test(NAME qmarkdown-reading COMMAND qmarkdown-reading-test)
set_tests_properties(qmarkdown-reading PROPERTIES
    ENVIRONMENT "QT_QPA_PLATFORM=offscreen;QML_IMPORT_PATH=${CMAKE_BINARY_DIR}/qml")

if(QMARKDOWN_BUILD_EXAMPLES)
    qt_add_executable(qmarkdown-task-presentation-test tst_taskpresentation.cpp)
    target_link_libraries(qmarkdown-task-presentation-test PRIVATE QMarkdown::QMarkdown Qt6::Test Qt6::QuickControls2)
    target_compile_definitions(qmarkdown-task-presentation-test PRIVATE
        QMARKDOWN_TASK_FIXTURE="${CMAKE_CURRENT_SOURCE_DIR}/qml/TaskIndicators.qml"
        QMARKDOWN_TASK_CAPTURES="${CMAKE_CURRENT_BINARY_DIR}/task-presentation")
    if(NOT BUILD_SHARED_LIBS)
        target_link_libraries(qmarkdown-task-presentation-test PRIVATE QMarkdown::QMarkdownPlugin)
        target_compile_definitions(qmarkdown-task-presentation-test PRIVATE QMARKDOWN_STATIC)
    endif()
    foreach(style Fusion Basic Material)
        foreach(scale 1 1.25 2)
            add_test(NAME qmarkdown-tasks-${style}-${scale} COMMAND qmarkdown-task-presentation-test)
            set_tests_properties(qmarkdown-tasks-${style}-${scale} PROPERTIES
                ENVIRONMENT "QT_QPA_PLATFORM=offscreen;QML_IMPORT_PATH=${CMAKE_BINARY_DIR}/qml;QT_QUICK_CONTROLS_STYLE=${style};QT_SCALE_FACTOR=${scale}")
        endforeach()
    endforeach()
endif()

qt_add_executable(qmarkdown-lines-test tst_lines.cpp)
target_link_libraries(qmarkdown-lines-test PRIVATE QMarkdown::QMarkdown Qt6::Test)
if(NOT BUILD_SHARED_LIBS)
    target_link_libraries(qmarkdown-lines-test PRIVATE QMarkdown::QMarkdownPlugin)
    target_compile_definitions(qmarkdown-lines-test PRIVATE QMARKDOWN_STATIC)
endif()
foreach(scale 1 1.25 1.5 2)
    add_test(NAME qmarkdown-lines-${scale} COMMAND qmarkdown-lines-test)
    set_tests_properties(qmarkdown-lines-${scale} PROPERTIES
        ENVIRONMENT "QT_QPA_PLATFORM=offscreen;QT_QUICK_BACKEND=software;QML_IMPORT_PATH=${CMAKE_BINARY_DIR}/qml;QT_SCALE_FACTOR=${scale}")
endforeach()

qt_add_executable(qmarkdown-keyboard-test tst_keyboard.cpp)
target_include_directories(qmarkdown-keyboard-test PRIVATE ../src/QMarkdown)
target_compile_definitions(qmarkdown-keyboard-test PRIVATE
    QMARKDOWN_KEYBOARD_CAPTURE="${CMAKE_CURRENT_BINARY_DIR}/keyboard-focus.png")
target_link_libraries(qmarkdown-keyboard-test PRIVATE QMarkdown::QMarkdown Qt6::Test)
if(NOT BUILD_SHARED_LIBS)
    target_link_libraries(qmarkdown-keyboard-test PRIVATE QMarkdown::QMarkdownPlugin)
    target_compile_definitions(qmarkdown-keyboard-test PRIVATE QMARKDOWN_STATIC)
endif()
add_test(NAME qmarkdown-keyboard COMMAND qmarkdown-keyboard-test)
set_tests_properties(qmarkdown-keyboard PROPERTIES
    ENVIRONMENT "QT_QPA_PLATFORM=offscreen;QML_IMPORT_PATH=${CMAKE_BINARY_DIR}/qml")

qt_add_executable(qmarkdown-syntax-test tst_syntax.cpp
    ../src/QMarkdown/syntaxhighlightingprovider.h ../src/QMarkdown/syntaxhighlightingprovider.cpp
    ../src/QMarkdown/private/syntaxbackend.cpp
    ../src/QMarkdown/private/syntaxhighlighter.cpp ../src/QMarkdown/syntaxtheme.cpp)
target_include_directories(qmarkdown-syntax-test PRIVATE ../src/QMarkdown)
target_compile_definitions(qmarkdown-syntax-test PRIVATE QMARKDOWN_SYNTAX_TESTING)
target_link_libraries(qmarkdown-syntax-test PRIVATE Qt6::Test Qt6::Gui Qt6::Qml)
if(QMARKDOWN_WITH_KSYNTAXHIGHLIGHTING)
    target_link_libraries(qmarkdown-syntax-test PRIVATE KF6::SyntaxHighlighting)
    target_compile_definitions(qmarkdown-syntax-test PRIVATE QMARKDOWN_WITH_KSYNTAXHIGHLIGHTING)
endif()
# This unit target compiles the backend itself, without the QMarkdown plugin.
# Scanning adjacent QML fixtures would import the static library a second time.
set_target_properties(qmarkdown-syntax-test PROPERTIES QT_QML_MODULE_NO_IMPORT_SCAN TRUE)
add_test(NAME qmarkdown-syntax COMMAND qmarkdown-syntax-test)
set_tests_properties(qmarkdown-syntax PROPERTIES ENVIRONMENT "QT_QPA_PLATFORM=offscreen")

qt_add_executable(qmarkdown-syntax-view-test tst_syntaxview.cpp)
if(QMARKDOWN_BUILD_EXAMPLES)
    target_compile_definitions(qmarkdown-syntax-view-test PRIVATE QMARKDOWN_VIEWER_SOURCE="${PROJECT_SOURCE_DIR}/examples/viewer/Main.qml")
    target_link_libraries(qmarkdown-syntax-view-test PRIVATE Qt6::QuickControls2 qmarkdown-font-editor)
endif()
target_include_directories(qmarkdown-syntax-view-test PRIVATE ../src/QMarkdown)
target_compile_definitions(qmarkdown-syntax-view-test PRIVATE
    QMARKDOWN_EXPECT_SYNTAX=$<BOOL:${QMARKDOWN_WITH_KSYNTAXHIGHLIGHTING}>)
target_link_libraries(qmarkdown-syntax-view-test PRIVATE QMarkdown::QMarkdown Qt6::Test)
if(NOT BUILD_SHARED_LIBS)
    target_link_libraries(qmarkdown-syntax-view-test PRIVATE QMarkdown::QMarkdownPlugin)
    target_compile_definitions(qmarkdown-syntax-view-test PRIVATE QMARKDOWN_STATIC)
endif()
add_test(NAME qmarkdown-syntax-view COMMAND qmarkdown-syntax-view-test)
set_tests_properties(qmarkdown-syntax-view PROPERTIES
    ENVIRONMENT "QT_QPA_PLATFORM=offscreen;QML_IMPORT_PATH=${CMAKE_BINARY_DIR}/qml")

qt_add_executable(qmarkdown-codeblocks-test tst_codeblocks.cpp)
target_include_directories(qmarkdown-codeblocks-test PRIVATE ../src/QMarkdown)
target_link_libraries(qmarkdown-codeblocks-test PRIVATE QMarkdown::QMarkdown Qt6::Test)
if(NOT BUILD_SHARED_LIBS)
    target_link_libraries(qmarkdown-codeblocks-test PRIVATE QMarkdown::QMarkdownPlugin)
    target_compile_definitions(qmarkdown-codeblocks-test PRIVATE QMARKDOWN_STATIC)
endif()
add_test(NAME qmarkdown-codeblocks COMMAND qmarkdown-codeblocks-test)
add_test(NAME qmarkdown-tiled-codeblocks COMMAND qmarkdown-codeblocks-test streamedViewport wheelBoundaryHandoff)
set_tests_properties(qmarkdown-tiled-codeblocks PROPERTIES
    ENVIRONMENT "QT_QPA_PLATFORM=offscreen;QMARKDOWN_EXPERIMENTAL_TILES=1;QML_IMPORT_PATH=${CMAKE_BINARY_DIR}/qml")
set_tests_properties(qmarkdown-codeblocks PROPERTIES
    ENVIRONMENT "QT_QPA_PLATFORM=offscreen;QML_IMPORT_PATH=${CMAKE_BINARY_DIR}/qml")

qt_add_executable(qmarkdown-math-test tst_math.cpp)
target_include_directories(qmarkdown-math-test PRIVATE ../src/QMarkdown)
target_link_libraries(qmarkdown-math-test PRIVATE QMarkdown::QMarkdown Qt6::Test)
if(NOT BUILD_SHARED_LIBS)
    target_link_libraries(qmarkdown-math-test PRIVATE QMarkdown::QMarkdownPlugin)
    target_compile_definitions(qmarkdown-math-test PRIVATE QMARKDOWN_STATIC)
endif()
add_test(NAME qmarkdown-math COMMAND qmarkdown-math-test)
set_tests_properties(qmarkdown-math PROPERTIES ENVIRONMENT "QT_QPA_PLATFORM=offscreen;QML_IMPORT_PATH=${CMAKE_BINARY_DIR}/qml")
if(QMARKDOWN_WITH_MATH)
    target_compile_definitions(qmarkdown-math-test PRIVATE QMARKDOWN_MATH_TEST_BACKEND)
endif()

qt_add_executable(qmarkdown-footnotes-test tst_footnotes.cpp)
target_include_directories(qmarkdown-footnotes-test PRIVATE ../src/QMarkdown)
target_link_libraries(qmarkdown-footnotes-test PRIVATE QMarkdown::QMarkdown Qt6::Test)
if(NOT BUILD_SHARED_LIBS)
    target_link_libraries(qmarkdown-footnotes-test PRIVATE QMarkdown::QMarkdownPlugin)
    target_compile_definitions(qmarkdown-footnotes-test PRIVATE QMARKDOWN_STATIC)
endif()
add_test(NAME qmarkdown-footnotes COMMAND qmarkdown-footnotes-test)
set_tests_properties(qmarkdown-footnotes PROPERTIES ENVIRONMENT "QT_QPA_PLATFORM=offscreen;QML_IMPORT_PATH=${CMAKE_BINARY_DIR}/qml")

qt_add_executable(qmarkdown-providers-test tst_providers.cpp)
target_include_directories(qmarkdown-providers-test PRIVATE ../src/QMarkdown)
target_link_libraries(qmarkdown-providers-test PRIVATE QMarkdown::QMarkdown Qt6::Test)
if(NOT BUILD_SHARED_LIBS)
    target_link_libraries(qmarkdown-providers-test PRIVATE QMarkdown::QMarkdownPlugin)
    target_compile_definitions(qmarkdown-providers-test PRIVATE QMARKDOWN_STATIC)
endif()
add_test(NAME qmarkdown-providers COMMAND qmarkdown-providers-test)
set_tests_properties(qmarkdown-providers PROPERTIES ENVIRONMENT "QT_QPA_PLATFORM=offscreen;QML_IMPORT_PATH=${CMAKE_BINARY_DIR}/qml")

qt_add_executable(qmarkdown-document-test tst_document.cpp)
target_include_directories(qmarkdown-document-test PRIVATE ../src/QMarkdown)
target_link_libraries(qmarkdown-document-test PRIVATE QMarkdown::QMarkdown Qt6::Test)
if(NOT BUILD_SHARED_LIBS)
    target_link_libraries(qmarkdown-document-test PRIVATE QMarkdown::QMarkdownPlugin)
    target_compile_definitions(qmarkdown-document-test PRIVATE QMARKDOWN_STATIC)
endif()
add_test(NAME qmarkdown-document COMMAND qmarkdown-document-test)
set_tests_properties(qmarkdown-document PROPERTIES
    ENVIRONMENT "QT_QPA_PLATFORM=offscreen;QML_IMPORT_PATH=${CMAKE_BINARY_DIR}/qml")

function(qmarkdown_layout_target target source)
    qt_add_executable(${target} ${source})
    target_include_directories(${target} PRIVATE ../src/QMarkdown)
    target_link_libraries(${target} PRIVATE QMarkdown::QMarkdown Qt6::Test)
    if(NOT BUILD_SHARED_LIBS)
        target_link_libraries(${target} PRIVATE QMarkdown::QMarkdownPlugin)
        target_compile_definitions(${target} PRIVATE QMARKDOWN_STATIC)
    endif()
endfunction()
qmarkdown_layout_target(qmarkdown-layout-test tst_layout.cpp)
add_test(NAME qmarkdown-layout COMMAND qmarkdown-layout-test)
set_tests_properties(qmarkdown-layout PROPERTIES ENVIRONMENT "QT_QPA_PLATFORM=offscreen")
if(QMARKDOWN_BUILD_BENCHMARKS)
    qmarkdown_layout_target(qmarkdown-layout-benchmark layoutbenchmark.cpp)
endif()

foreach(suite IN ITEMS raster tilecache surface)
    qmarkdown_layout_target(qmarkdown-${suite}-test tst_${suite}.cpp)
    add_test(NAME qmarkdown-${suite} COMMAND qmarkdown-${suite}-test)
    set_tests_properties(qmarkdown-${suite} PROPERTIES ENVIRONMENT
        "QT_QPA_PLATFORM=offscreen;QML_IMPORT_PATH=${CMAKE_BINARY_DIR}/qml")
endforeach()
if(QMARKDOWN_BUILD_BENCHMARKS)
    qmarkdown_layout_target(qmarkdown-render-benchmark renderbenchmark.cpp)
endif()
