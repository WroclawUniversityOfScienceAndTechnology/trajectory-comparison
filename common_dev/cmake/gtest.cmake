find_package(GTest REQUIRED)
find_package(GMock REQUIRED)

add_library(GTestWithoutMain INTERFACE)
target_link_libraries(GTestWithoutMain
  INTERFACE
    GTest::GTest
    GMock::GMock
    Threads::Threads
)
target_compile_options(GTestWithoutMain INTERFACE -O0)

add_library(GTest INTERFACE)
target_link_libraries(GTest
        INTERFACE
        GTestWithoutMain
        GTest::Main
)
