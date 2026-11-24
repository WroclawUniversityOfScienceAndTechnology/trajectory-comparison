add_custom_target(doc-html)
add_custom_target(doc-pdf)
add_custom_target(doc-tests-html)
add_custom_target(doc-tests-pdf)

function(ConfigureDoxyfiles pages_dir version doc_dir build_dir doc_name status inputs excludes autolink)
    set(static_pages_dir "${build_dir}")
    list(APPEND inputs "${static_pages_dir}")

    list(JOIN inputs " " DOXYGEN_INPUTS)
    list(JOIN excludes " " DOXYGEN_EXCLUDE_PATTERNS)
    set(DOXYGEN_BUILD_DIRECTORY ${build_dir})
    set(DOXYGEN_PROJECT_NUMBER ${version})
    set(DOXYGEN_DOCUMENT_NAME "${doc_name}")
    set(DOXYGEN_AUTOLINK_SUPPORT ${autolink})
    set(DOXYGEN_PROJECT_STATUS "${status}")

    message(${CMAKE_SOURCE_DIR})
    ConfigureStaticPages(${pages_dir} "${static_pages_dir}")
    set(doxygen_source_dir "${CMAKE_SOURCE_DIR}/common_dev/doc/doxygen")
    ConfigureHTMLDoxyfile(${doc_dir})
    ConfigurePDFDoxyfile(${build_dir})
    configure_file(
        ${doxygen_source_dir}/header.tex.in
        ${DOXYGEN_BUILD_DIRECTORY}/header.tex
        @ONLY
    )
    configure_file(
        ${doxygen_source_dir}/logo.png
        ${DOXYGEN_BUILD_DIRECTORY}/logo.png
        COPYONLY
    )
endfunction()

function(ConfigureHTMLDoxyfile output_dir)
    set(DOXYGEN_GENERATE_HTML "YES")
    set(DOXYGEN_GENERATE_LATEX "NO")
    set(DOXYGEN_SHOW_FILES "YES")
    set(DOXYGEN_SHOW_NAMESPACES "YES")
    set(DOXYGEN_OUTPUT_DIRECTORY ${output_dir})
    configure_file(
        ${doxygen_source_dir}/Doxyfile.in
        ${DOXYGEN_BUILD_DIRECTORY}/DoxyfileHTML
        @ONLY
    )
endfunction()

function(ConfigurePDFDoxyfile output_dir)
    set(DOXYGEN_GENERATE_HTML "NO")
    set(DOXYGEN_GENERATE_LATEX "YES")
    set(DOXYGEN_SHOW_FILES "NO")
    set(DOXYGEN_SHOW_NAMESPACES "NO")
    set(DOXYGEN_OUTPUT_DIRECTORY ${output_dir})
    configure_file(
        ${doxygen_source_dir}/Doxyfile.in
        ${DOXYGEN_BUILD_DIRECTORY}/DoxyfilePDF
        @ONLY
    )
endfunction()

function(ConfigureStaticPages pages_dir static_pages_dir)
    file(MAKE_DIRECTORY "${static_pages_dir}")
    file(GLOB static_files "${pages_dir}/*")
    foreach(static_file ${static_files})
        get_filename_component(fname ${static_file} NAME)
        configure_file(${static_file} ${static_pages_dir}/${fname} @ONLY)
    endforeach()
endfunction()

function(DeclareDocumentationTarget type)
    set(valid_types SPECIFICATION TEST_SPECIFICATION)
    set(options)
    set(args TITLE VERSION STATUS COMPONENT_NAME)
    set(list_args INPUTS EXCLUDE_PATTERNS)
    cmake_parse_arguments(arg "${options}" "${args}" "${list_args}" ${ARGN})

    foreach(unparsed_arg IN LISTS arg_UNPARSED_ARGUMENTS)
        message(WARNING "${BoldYellow}Unparsed argument: ${unparsed_arg}${ColorReset}")
    endforeach()
    if (NOT type IN_LIST valid_types)
        message(
            FATAL_ERROR
            "${BoldRed}Invalid Documentation Target type. Must be one of [SPECIFICATION, TEST_SPECIFICATION}]${ColorReset}"
        )
    endif()
    string(TOLOWER ${type} type)

    if (NOT arg_VERSION)
        set(arg_VERSION ${CMAKE_PROJECT_VERSION})
    endif()
    if (NOT arg_INPUTS)
        message(FATAL_ERROR "${BoldRed}Must specify INPUTS for DeclareDocumentationTarget${ColorReset}")
    endif()

    NormalizeInputs(arg_INPUTS)
    AppendDefaultExcludePatterns(arg_EXCLUDE_PATTERNS)

    if (arg_COMPONENT_NAME)
        if(NOT type STREQUAL "${arg_COMPONENT_NAME}")
            set(component_tag "-${arg_COMPONENT_NAME}")
        endif()
    endif()

    set(DOCUMENTATION_DIR "${CMAKE_BINARY_DIR}/doc/${type}")
    set(DOCUMENTATION_BUILD_DIR "${CMAKE_BINARY_DIR}/doc_build/${type}/${arg_COMPONENT_NAME}")
    file(MAKE_DIRECTORY "${DOCUMENTATION_DIR}")
    file(MAKE_DIRECTORY "${DOCUMENTATION_BUILD_DIR}")

    if(type STREQUAL specification)
        set(autolink "YES")
        set(tag "")
    elseif(type STREQUAL test_specification)
        set(autolink "NO")
        set(tag "-tests")
    else()
        message(FATAL_ERROR "${BoldRed}Invalid Documentation Target type${ColorReset}")
    endif()

    set(main_pages_path "${CMAKE_SOURCE_DIR}/main_page.md")

    if (NOT EXISTS "${main_pages_path}")
        message(FATAL_ERROR "${BoldRed}Invalid markdown files path: ${main_pages_path} ${ColorReset}")
    endif()

    ConfigureDoxyfiles(
        "${main_pages_path}"
        "${arg_VERSION}"
        "${DOCUMENTATION_DIR}"
        "${DOCUMENTATION_BUILD_DIR}"
        "${arg_TITLE}"
        "${arg_STATUS}"
        "${arg_INPUTS}"
        "${arg_EXCLUDE_PATTERNS}"
        "${autolink}"
    )

    find_program(DOXYGEN_BINARY doxygen)
    if (NOT DOXYGEN_BINARY)
        message(FATAL_ERROR "${BoldRed}doxygen binary not found${ColorReset}")
    else()

    set(GEN_DOC_PDF_COMMAND
        cd ${DOCUMENTATION_BUILD_DIR}
        && ${DOXYGEN_BINARY} ${DOCUMENTATION_BUILD_DIR}/DoxyfilePDF
    )
    if (type STREQUAL test_specification)
        list(APPEND GEN_DOC_PDF_COMMAND && make -C ${CMAKE_BINARY_DIR} specification_parser)
    endif()
    list(APPEND GEN_DOC_PDF_COMMAND && make -C ${DOCUMENTATION_BUILD_DIR}/latex)


    set(GEN_DOC_HTML_COMMAND
        cd ${DOCUMENTATION_BUILD_DIR}
        && ${DOXYGEN_BINARY} ${DOCUMENTATION_BUILD_DIR}/DoxyfileHTML
    )

    set(html_target_name ${type}-html${component_tag})
    set(pdf_target_name ${type}-pdf${component_tag})

    string(REPLACE "_" "-" html_target_name ${html_target_name})
    string(REPLACE "_" "-" pdf_target_name ${pdf_target_name})
    string(REPLACE " " "" document_name ${arg_TITLE})

    add_custom_target(
        ${html_target_name}
        COMMAND ${GEN_DOC_HTML_COMMAND}
        COMMAND /bin/bash -c "if [ ${component_tag} ]; then mv ${DOCUMENTATION_DIR}/html ${DOCUMENTATION_DIR}/html${component_tag}; fi"
        VERBATIM
        USES_TERMINAL
    )

    add_custom_target(
        ${pdf_target_name}
        COMMAND ${GEN_DOC_PDF_COMMAND}
        COMMAND mv
                ${DOCUMENTATION_BUILD_DIR}/latex/refman.pdf
                ${DOCUMENTATION_DIR}/${document_name}-${arg_VERSION}.pdf
        VERBATIM
        USES_TERMINAL
    )

    add_dependencies( doc${tag}-html ${html_target_name} )
    add_dependencies( doc${tag}-pdf ${pdf_target_name} )

    install(
        DIRECTORY ${DOCUMENTATION_DIR}/
        DESTINATION doc
    )
    endif()
endfunction()

macro(AppendDefaultExcludePatterns EXCLUDE_PATTERNS)
    list(APPEND ${EXCLUDE_PATTERNS} "*_poc/*" "*_demo/*")
    list(REMOVE_DUPLICATES ${EXCLUDE_PATTERNS})
    message(STATUS "Doxygen EXCLUDE_PATTERNS: ${${EXCLUDE_PATTERNS}}")
endmacro()

macro(NormalizeInputs INPUTS)
    foreach(dir ${${INPUTS}})
        get_filename_component(abs_dir ${dir} ABSOLUTE BASE_DIR ${CMAKE_SOURCE_DIR})
        list(REMOVE_ITEM ${INPUTS} ${dir})
        list(APPEND ${INPUTS} ${abs_dir})
    endforeach()
    message(STATUS "Doxygen INPUTS: ${${INPUTS}}")
endmacro()
