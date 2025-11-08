from {{cookiecutter.project_app_name}} import app_greet


def test_app_greet():
    assert app_greet("Alice") == "Hello, Alice!"

