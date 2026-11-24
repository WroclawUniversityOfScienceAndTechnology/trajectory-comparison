# #
# Copyright (C) 2020 ZF Friedrichshafen AG. All rights reserved.
# #

function(AssertExists file)
    if (NOT EXISTS ${file})
        message(FATAL_ERROR "${Red}cppcheck - file '${file}' not found${ColorReset}")
    endif()
endfunction()

function(ConfigureIfTemplate inFile outFile)
    if (inFile MATCHES "^.+\.in$")
        get_filename_component(supFileName ${inFile} NAME_WLE)
        configure_file(${inFile} ${supFileName})
        set(${outFile} ${CMAKE_CURRENT_BINARY_DIR}/${supFileName} PARENT_SCOPE)
    else()
        set(${outFile} ${inFile} PARENT_SCOPE)
    endif()
endfunction()
