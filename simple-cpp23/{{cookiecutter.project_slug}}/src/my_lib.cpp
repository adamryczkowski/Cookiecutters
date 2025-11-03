#include "{{cookiecutter.project_slug}}/my_lib.hpp"
#include <utility>

namespace app {

int add(int a, int b) { return a + b; }

Greeter::Greeter(std::string name) : name_(std::move(name)) {}

std::string Greeter::greet() const {
  return "Hello, " + name_ + "!";
}

}  // namespace app
