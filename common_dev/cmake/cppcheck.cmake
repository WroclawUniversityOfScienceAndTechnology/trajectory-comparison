# #
# Copyright (C) 2019 ZF Friedrichshafen AG. All rights reserved.
# #

include(${CMAKE_CURRENT_LIST_DIR}/utility.cmake)

get_filename_component(ProjectCommonDevDir ${CMAKE_CURRENT_LIST_DIR} DIRECTORY)

function(DeclareCppcheckTarget)
    set(options)
    set(args SUPPRESSIONS_FILE MISRA_CONFIG)
    set(list_args INPUTS EXCLUDE_PATTERNS)
    cmake_parse_arguments(arg "${options}" "${args}" "${list_args}" ${ARGN})

    foreach(unparsed_arg IN LISTS arg_UNPARSED_ARGUMENTS)
        message(WARNING "${BoldYellow}Cppcheck -- Unparsed argument: ${unparsed_arg}${ColorReset}")
    endforeach()

    if (NOT arg_SUPPRESSIONS_FILE)
        get_filename_component(arg_SUPPRESSIONS_FILE cppcheck_suppressions.txt.in ABSOLUTE BASE_DIR ${ProjectCommonDevDir}/config)
        message(STATUS
            "Cppcheck -- No suppressions file given using default: ${arg_SUPPRESSIONS_FILE}")
    else()
        get_filename_component(arg_SUPPRESSIONS_FILE ${arg_SUPPRESSIONS_FILE} ABSOLUTE BASE_DIR ${CMAKE_CURRENT_LIST_DIR})
        message(STATUS "Cppcheck - Suppressions file = ${arg_SUPPRESSIONS_FILE}")
    endif()
    if (NOT arg_MISRA_CONFIG)
        get_filename_component(arg_MISRA_CONFIG misra.json.in ABSOLUTE BASE_DIR ${ProjectCommonDevDir}/config)
        message(STATUS
            "Cppcheck -- No MISRA config given using default: ${arg_MISRA_CONFIG}")
    else()
        get_filename_component(arg_MISRA_CONFIG ${arg_MISRA_CONFIG} ABSOLUTE BASE_DIR ${CMAKE_CURRENT_LIST_DIR})
        message(STATUS "Cppcheck - MISRA config file = ${arg_SUPPRESSIONS_FILE}")
    endif()

    AssertExists(${arg_SUPPRESSIONS_FILE})
    AssertExists(${arg_MISRA_CONFIG})
    ConfigureIfTemplate(${arg_SUPPRESSIONS_FILE} suppressionsFile)
    ConfigureIfTemplate(${arg_MISRA_CONFIG} misraConfig)

    find_program(Cppcheck NAMES cppcheck)
    if (NOT Cppcheck)
        message(WARNING "${Red}cppcheck not found${ColorReset}")
    else()
        message(STATUS "cppcheck found: ${Cppcheck}")
        set(CppcheckCommand
            ${Cppcheck}
                --suppressions-list=${suppressionsFile}
                --error-exitcode=1
                --inline-suppr
                --enable=all
                --std=c++$<IF:$<BOOL:${CMAKE_CXX_STANDARD}>,${CMAKE_CXX_STANDARD},14>
                --force
                --max-ctu-depth=8
                --project=${CMAKE_BINARY_DIR}/compile_commands.json
                -i ${CMAKE_BINARY_DIR}/
                -i ${CMAKE_SOURCE_DIR}/src/bsp/
        )

        add_custom_target(
            cppcheck
            COMMAND
                ${CppcheckCommand}
            VERBATIM
            USES_TERMINAL
            )
        file(MAKE_DIRECTORY "${CMAKE_BINARY_DIR}/static-analysis")
        add_custom_target(
            cppcheck-report
            COMMAND
                ${CppcheckCommand}
                    --report-progress
                    --verbose
                    --xml --output-file=${CMAKE_BINARY_DIR}/static-analysis/cppcheck-report.xml
            VERBATIM
        )

        set(CppcheckMisraCommand
            ${Cppcheck}
                --addon=${misraConfig}
                --error-exitcode=1
                --project=${CMAKE_BINARY_DIR}/compile_commands.json
                -i ${CMAKE_BINARY_DIR}/
        )
        add_custom_target(
            cppcheck-misra
            COMMAND
                ${CppcheckMisraCommand}
            VERBATIM
            USES_TERMINAL
        )
        add_custom_target(
            cppcheck-misra-report
            COMMAND
                ${CppcheckMisraCommand}
                --report-progress
                --verbose
                --xml --output-file=${CMAKE_BINARY_DIR}/static-analysis/cppcheck-misra-report.xml
            VERBATIM
            USES_TERMINAL
        )

        set(CppcheckBugHuntingCommand ${CppcheckCommand})
        list(INSERT CppcheckBugHuntingCommand 2 "--bug-hunting")
        add_custom_target(
            cppcheck-bughunting
            COMMAND
                ${CppcheckBugHuntingCommand}
            VERBATIM
            USES_TERMINAL
        )

        #add_dependencies(check cppcheck)
        #add_dependencies(check-full cppcheck)
    endif()
endfunction()
