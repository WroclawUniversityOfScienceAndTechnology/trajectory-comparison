#!/bin/sh

OUT_DIR='/repo/out'
UNIT_TEST_DIR=${OUT_DIR}'/tests/ut'
UNIT_DOCU_DIR=${OUT_DIR}'/docs'

cd ${UNIT_TEST_DIR}
mkdir ${UNIT_DOCU_DIR}

CTEST_OUTPUT_ON_FAILURE=1 ctest -V -T Test
lcov --capture --directory ${OUT_DIR} --output-file ${UNIT_DOCU_DIR}/coverage.info
lcov --remove ${UNIT_DOCU_DIR}/coverage.info '/usr/*' -o ${UNIT_DOCU_DIR}/coverage.info
genhtml ${UNIT_DOCU_DIR}/coverage.info --output-directory ${UNIT_DOCU_DIR}/coverage_html



