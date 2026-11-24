cmake_minimum_required(VERSION 3.14)

list(
    APPEND 
    CMAKE_MODULE_PATH
        ${CMAKE_SOURCE_DIR}/common_dev/cmake
)

include(cmake_config)
include(doxygen)
include(cppcheck)

project(${PROJECT_NAME} VERSION 0.1.0 LANGUAGES C)

message(STATUS "CMAKE_PROJECT_NAME = ${CMAKE_PROJECT_NAME}")
message(STATUS "PROJECT_NAME       = ${PROJECT_NAME}")

SetOptions()
DeclareInstallDirs()
DeclareCppcheckTarget()

set(CMAKE_EXPORT_COMPILE_COMMANDS ON)

DeclareDocumentationTarget(
    SPECIFICATION
    TITLE "Project"
    STATUS "Draft"
    INPUTS
        src
        main_page.md
    EXCLUDE_PATTERNS
        "*/bsp/*"
)
add_subdirectory(src)

if(NOT CMAKE_TOOLCHAIN_FILE)
    if(BUILD_TESTS)
        add_subdirectory(tests)
    endif()
endif()

#add executable into binary directory
add_executable(${PROJECT_NAME} 
    src/main.c
)

target_link_libraries(${PROJECT_NAME}
    PRIVATE
        utils
)