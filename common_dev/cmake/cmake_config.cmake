cmake_minimum_required(VERSION 3.10)

set(CMAKE_C_STANDARD 99)
set(CMAKE_C_STANDARD_REQUIRED ON)
set(CMAKE_C_EXTENSIONS OFF)

if(NOT WIN32)
    string(ASCII 27 Esc)
    set(ColorReset  "${Esc}[m")
    set(ColorBold   "${Esc}[1m")
    set(Red         "${Esc}[31m")
    set(Green       "${Esc}[32m")
    set(Yellow      "${Esc}[33m")
    set(BoldRed     "${Esc}[1;31m")
    set(BoldGreen   "${Esc}[1;32m")
    set(BoldYellow  "${Esc}[1;33m")
endif()
# ---------------------------------------------------------------------------------------------------------------------


# Compiler configuration
# ---------------------------------------------------------------------------------------------------------------------
function(EnsureValidOptions)

    if (NOT (CMAKE_BUILD_TYPE STREQUAL Debug) AND CODE_COVERAGE)
        message(FATAL_ERROR "${BoldRed}Code coverage can be generated onyl with CMAKE_BUILD_TYPE=Debug${ColorReset}")
    endif()

    if (NOT (CMAKE_BUILD_TYPE STREQUAL Debug) AND (ADDRESS_SANITIZER OR
                                                   THREAD_SANITIZER OR
                                                   LEAK_SANITIZER OR
                                                   UNDEFINED_BEHAVIOR_SANITIZER)
        )
        message(FATAL_ERROR "${BoldRed}Sanitizers can be used only with CMAKE_BUILD_TYPE=Debug${ColorReset}")
    endif()

endfunction()

function(SetOptions)
    option(BUILD_TESTS "Build tests" ON)
    option(CODE_COVERAGE "Test coverage" OFF)
    option(ADDRESS_SANITIZER "Address sanitizer" OFF)
    option(THREAD_SANITIZER "Thread sanitizer" OFF)
    option(LEAK_SANITIZER "Leak sanitizer" OFF)
    option(UNDEFINED_BEHAVIOR_SANITIZER "Undefined behavior sanitizer" OFF)

    EnsureValidOptions()
endfunction(SetOptions)

# CMake automatically appends one of the CMAKE_C_FLAGS_? to every target,
# depending on the chosen CMAKE_BUILD_TYPE, the flags are:
#CMAKE_C_FLAGS_DEBUG: -g -O0 -fprofile-arcs -ftest-coverage
#CMAKE_C_FLAGS_RELEASE: -O2 -DNDEBUG
macro(SetGlobalCompilerFlags)
    set(CMAKE_C_STANDARD 99)
    set(CMAKE_C_STANDARD_REQUIRED ON)
    set(CMAKE_LINK_WHAT_YOU_USE ON)

    add_link_options(
        -fuse-ld=gold
        $<$<BOOL:${CODE_COVERAGE}>:--coverage>
        $<$<BOOL:${CODE_COVERAGE}>:-fprofile-arcs>
        $<$<BOOL:${CODE_COVERAGE}>:-ftest-coverage>
        $<$<BOOL:${ADDRESS_SANITIZER}>:-fno-omit-frame-pointer>
        $<$<BOOL:${ADDRESS_SANITIZER}>:-fsanitize=address>
        $<$<BOOL:${THREAD_SANITIZER}>:-fsanitize=thread>
        $<$<BOOL:${UNDEFINED_BEHAVIOR_SANITIZER}>:-fsanitize=undefined>
        $<$<BOOL:${LEAK_SANITIZER}>:-fsanitize=leak>
    )

    add_compile_options(
        -Wall
        -Wcast-align
        -Wconversion            # warn on type conversions that may lose data
        -Werror
        -Wextra
        -Wfloat-equal
        -Wmissing-declarations
        -Wmissing-include-dirs
        -Wnon-virtual-dtor
        -Wold-style-cast        # c-style casts are against the guidelines
        -Woverloaded-virtual    # warn if you overload (not override) a virtual function
        -Wredundant-decls
        -Wshadow
        -Wsign-conversion       # warn on sign conversions
        -Wswitch-default
        -Wswitch-enum
        -Wunused-result
        -pedantic
        -fPIC
        $<$<CONFIG:Debug>:-O0>
        $<$<BOOL:${CODE_COVERAGE}>:-ftest-coverage>
        $<$<BOOL:${CODE_COVERAGE}>:-fprofile-arcs>
        $<$<BOOL:${ADDRESS_SANITIZER}>:-fno-omit-frame-pointer>
        $<$<BOOL:${ADDRESS_SANITIZER}>:-fsanitize=address>
        $<$<BOOL:${THREAD_SANITIZER}>:-fsanitize=thread>
        $<$<BOOL:${UNDEFINED_BEHAVIOR_SANITIZER}>:-fsanitize=undefined>
        $<$<BOOL:${LEAK_SANITIZER}>:-fsanitize=leak>
    )
endmacro()


macro(DeclareInstallDirs)
    set(project_install_includedir include)
    set(project_install_libdir lib/${CMAKE_PROJECT_NAME})
    set(project_install_bindir bin/)
    set(project_export_targets ${CMAKE_PROJECT_NAME}-targets)
endmacro()