#include <gtest/gtest.h>
#include "{{cookiecutter.project_slug}}/my_lib.hpp"

namespace {

TEST(MyLib_Add, SumsTwoIntegers) {
  EXPECT_EQ(app::add(1, 2), 3);
  EXPECT_EQ(app::add(-5, 5), 0);
}

TEST(MyLib_Greeter, GreetsByName) {
  app::Greeter g("Tester");
  EXPECT_EQ(g.greet(), "Hello, Tester!");
}

}  // namespace
