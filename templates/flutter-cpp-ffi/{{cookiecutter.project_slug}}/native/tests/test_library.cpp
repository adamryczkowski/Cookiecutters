/**
 * @file test_library.cpp
 * @brief Unit tests for {{ cookiecutter.project_name }} native library.
 */

#include <gtest/gtest.h>
#include "{{ cookiecutter.project_slug }}.h"

class LibraryTest : public ::testing::Test {
protected:
    void SetUp() override {
        // Setup code if needed
    }

    void TearDown() override {
        // Cleanup code if needed
    }
};

TEST_F(LibraryTest, AddPositiveNumbers) {
    EXPECT_EQ(add(2, 3), 5);
    EXPECT_EQ(add(10, 20), 30);
    EXPECT_EQ(add(100, 200), 300);
}

TEST_F(LibraryTest, AddNegativeNumbers) {
    EXPECT_EQ(add(-2, -3), -5);
    EXPECT_EQ(add(-10, -20), -30);
}

TEST_F(LibraryTest, AddMixedNumbers) {
    EXPECT_EQ(add(-2, 3), 1);
    EXPECT_EQ(add(10, -20), -10);
    EXPECT_EQ(add(0, 0), 0);
}

TEST_F(LibraryTest, AddWithZero) {
    EXPECT_EQ(add(0, 5), 5);
    EXPECT_EQ(add(5, 0), 5);
    EXPECT_EQ(add(0, 0), 0);
}

TEST_F(LibraryTest, MultiplyPositiveNumbers) {
    EXPECT_EQ(multiply(2, 3), 6);
    EXPECT_EQ(multiply(10, 20), 200);
    EXPECT_EQ(multiply(7, 8), 56);
}

TEST_F(LibraryTest, MultiplyNegativeNumbers) {
    EXPECT_EQ(multiply(-2, -3), 6);
    EXPECT_EQ(multiply(-10, -20), 200);
}

TEST_F(LibraryTest, MultiplyMixedNumbers) {
    EXPECT_EQ(multiply(-2, 3), -6);
    EXPECT_EQ(multiply(10, -20), -200);
}

TEST_F(LibraryTest, MultiplyWithZero) {
    EXPECT_EQ(multiply(0, 5), 0);
    EXPECT_EQ(multiply(5, 0), 0);
    EXPECT_EQ(multiply(0, 0), 0);
}

TEST_F(LibraryTest, MultiplyWithOne) {
    EXPECT_EQ(multiply(1, 5), 5);
    EXPECT_EQ(multiply(5, 1), 5);
    EXPECT_EQ(multiply(1, 1), 1);
}

TEST_F(LibraryTest, GetPlatformVersion) {
    // Platform version should be a non-negative integer (or -1 for unknown)
    int32_t version = get_platform_version();
    EXPECT_GE(version, -1);
}
