cmake_minimum_required(VERSION 3.22)
project(Qualification LANGUAGES C CXX)
find_package(Qt6 REQUIRED COMPONENTS Quick)
if(Qt6_VERSION VERSION_GREATER_EQUAL 6.10)
    find_package(Qt6 REQUIRED COMPONENTS GuiPrivate)
endif()
set(xml /usr/share/wayland-protocols/stable/presentation-time/presentation-time.xml)
execute_process(COMMAND wayland-scanner client-header ${xml} ${CMAKE_CURRENT_BINARY_DIR}/presentation.h COMMAND_ERROR_IS_FATAL ANY)
execute_process(COMMAND wayland-scanner private-code ${xml} ${CMAKE_CURRENT_BINARY_DIR}/presentation.c COMMAND_ERROR_IS_FATAL ANY)
add_executable(viewer viewer.cpp ${CMAKE_CURRENT_BINARY_DIR}/presentation.c)
target_include_directories(viewer PRIVATE ${CMAKE_CURRENT_BINARY_DIR} ${CMAKE_CURRENT_BINARY_DIR}/../../source/tests ../desktop
    ${CMAKE_CURRENT_BINARY_DIR}/../../source/src/QMarkdown)
target_link_libraries(viewer PRIVATE Qt6::Quick Qt6::GuiPrivate wayland-client
    ${CMAKE_CURRENT_BINARY_DIR}/../src/QMarkdown/libQMarkdown.so)
