//! Integration tests for {{ cookiecutter.project_slug }}.

use {{ cookiecutter.project_slug | replace('-', '_') }}::{add, Greeter};

#[test]
fn test_add_integration() {
    assert_eq!(add(10, 20), 30);
}

#[test]
fn test_add_large_numbers() {
    assert_eq!(add(1_000_000, 2_000_000), 3_000_000);
}

#[test]
fn test_greeter_basic() {
    let greeter = Greeter::new("Integration Test");
    assert_eq!(greeter.greet(), "Hello, Integration Test!");
}

#[test]
fn test_greeter_empty_name() {
    let greeter = Greeter::new("");
    assert_eq!(greeter.greet(), "Hello, !");
}

#[test]
fn test_greeter_unicode() {
    let greeter = Greeter::new("世界");
    assert_eq!(greeter.greet(), "Hello, 世界!");
}

#[test]
fn test_greeter_from_string() {
    let name = String::from("Dynamic");
    let greeter = Greeter::new(name);
    assert_eq!(greeter.name(), "Dynamic");
}
