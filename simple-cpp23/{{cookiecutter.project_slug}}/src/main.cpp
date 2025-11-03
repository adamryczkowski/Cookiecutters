#include "{{cookiecutter.project_slug}}/my_lib.hpp"
#include <iostream>
#include <string>

int main(int argc, char** argv) {
  (void)argc;
  (void)argv;

  // Use the library so the CLI engages symbols for coverage and linkage sanity.
  int sum = app::add(2, 3);
  app::Greeter greeter("World");

  std::cout << "Sum(2,3)=" << sum << "\n";
  std::cout << greeter.greet() << "\n";
  return 0;
}
