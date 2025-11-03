#pragma once

#include <string>

namespace app {

// Simple API to be referenced from tests so coverage tools can pick it up.
int add(int a, int b);

// A tiny example class to exercise headers and sources in coverage.
class Greeter {
public:
  explicit Greeter(std::string name);
  std::string greet() const;  // returns "Hello, <name>!"

private:
  std::string name_;
};

}  // namespace app
