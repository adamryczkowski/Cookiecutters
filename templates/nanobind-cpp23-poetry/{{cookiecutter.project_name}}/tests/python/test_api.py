import {{ cookiecutter.package_name }} as pkg


def test_add():
    assert pkg.add(2, 3) == 5
    assert pkg.add(-1, 1) == 0


def test_greeter():
    g = pkg.Greeter("World")
    assert "World" in g.greet()
