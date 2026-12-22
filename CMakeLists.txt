cmake_minimum_required(VERSION 3.20)

project(WASP_Wildfire_Analysis_and_Spread_Prediction_Engine VERSION 1.0.0 LANGUAGES CXX)

add_executable(wasp-kernel main.cpp)
target_include_directories(wasp-kernel PRIVATE ${CMAKE_CURRENT_SOURCE_DIR}/include)
target_compile_features(wasp-kernel PRIVATE cxx_std_17)
if(CMAKE_CXX_COMPILER_ID MATCHES "GNU|Clang")
    target_compile_options(wasp-kernel PRIVATE -Wall -Wextra -Wpedantic -Werror)
endif()

include(CTest)
if(BUILD_TESTING)
    add_test(NAME cpp-kernel-self-test COMMAND wasp-kernel --self-test)
endif()
