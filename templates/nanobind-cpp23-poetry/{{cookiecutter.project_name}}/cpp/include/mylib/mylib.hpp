#pragma once

#include <string>
#include <string_view>

namespace mylib {

// A simple example free function
int add(int a, int b);

// A simple example class
class Greeter {
public:
  explicit Greeter(std::string name);
  std::string greet() const;

private:
  std::string name_;
};

} // namespace mylib
