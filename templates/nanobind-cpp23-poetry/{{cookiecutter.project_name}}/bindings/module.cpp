#include <nanobind/nanobind.h>
#include <nanobind/stl/string.h>

#include "mylib/mylib.hpp"

namespace nb = nanobind;

NB_MODULE(_{{ cookiecutter.package_name }}_impl, m) {
  m.doc() = "nanobind bindings for mylib";

  m.def("add", &mylib::add, "Add two integers", nb::arg("a"), nb::arg("b"));

  nb::class_<mylib::Greeter>(m, "Greeter")
      .def(nb::init<std::string>(), nb::arg("name"))
      .def("greet", &mylib::Greeter::greet);
}
