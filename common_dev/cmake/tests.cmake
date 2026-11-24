function(DeclareTests)

    set(CTEST_COMMAND ctest -VV)

    add_custom_target(
        test-shuffle
        COMMAND
        ${CTEST_COMMAND} -L SHUFFLED
        VERBATIM
        USES_TERMINAL
    )

    add_custom_target(test-ut-shuffled
        COMMAND ${CTEST_COMMAND} -L UT-NO-REPEAT-SHUFFLED
        USES_TERMINAL
        )

    add_custom_target(test-ut-shuffled-repeat-n
        COMMAND ${CTEST_COMMAND} -L UT-REPEAT-N-SHUFFLED
        USES_TERMINAL
        )

    add_custom_target(test-it-qt-shuffled
        COMMAND ${CTEST_COMMAND} -L "\"IT-NO-REPEAT-SHUFFLED|QT-NO-REPEAT-SHUFFLED\""
        USES_TERMINAL
        )

    add_custom_target(test-it-qt-shuffled-repeat-n
        COMMAND ${CTEST_COMMAND} -L "\"IT-REPEAT-N-SHUFFLED|QT-REPEAT-N-SHUFFLED\""
        USES_TERMINAL
        )

    add_custom_target(test-it-qt-long-shuffled
        COMMAND ${CTEST_COMMAND} -L "\"IT-LONG-NO-REPEAT-SHUFFLED|QT-LONG-NO-REPEAT-SHUFFLED\""
        USES_TERMINAL
        )
endfunction()
