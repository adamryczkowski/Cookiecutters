#include "mylib/mylib.hpp"

namespace mylib {

int add(int a, int b) { return a + b; }

Greeter::Greeter(std::string name) : name_(std::move(name)) {}

std::string Greeter::greet() const { return "Hello, " + name_ + "!"; }

} // namespace mylib
