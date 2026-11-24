#!/bin/sh

OUT_DIR='/repo/out'
UNIT_TEST_DIR=${OUT_DIR}'/tests/ut'

cd ${UNIT_TEST_DIR}
CTEST_OUTPUT_ON_FAILURE=1 ctest -V -T Test



