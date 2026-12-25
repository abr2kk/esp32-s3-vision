# Generate the full lists after CMake has evaluated the IDF target expressions.
set(QSTR_HELPER ${MICROPY_BOARD_DIR}/../qstr.py)
file(GENERATE OUTPUT "${MICROPY_GENHDR_DIR}/cpp.flags" CONTENT "$<JOIN:${MICROPY_CPP_FLAGS},\n>\n")
file(GENERATE OUTPUT "${MICROPY_GENHDR_DIR}/cpp.sources" CONTENT "$<JOIN:${MICROPY_SOURCE_QSTR},\n>\n")
set(QSTR_RUN ${Python3_EXECUTABLE} ${QSTR_HELPER})
