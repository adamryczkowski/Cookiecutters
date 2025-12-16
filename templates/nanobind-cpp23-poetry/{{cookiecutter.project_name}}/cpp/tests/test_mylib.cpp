#include "mylib/mylib.hpp"

#include <gtest/gtest.h>

TEST(Mylib, Add) {
  EXPECT_EQ(mylib::add(2, 3), 5);
  EXPECT_EQ(mylib::add(-1, 1), 0);
  EXPECT_EQ(mylib::add(0, 0), 0);
}

TEST(Mylib, Greeter) {
  mylib::Greeter g("World");
  auto s = g.greet();
  EXPECT_NE(s.find("World"), std::string::npos);
}
