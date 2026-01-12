//! Integration tests for {{ cookiecutter.project_slug }}.

use {{ cookiecutter.project_slug | replace('-', '_') }}::add;

#[test]
fn test_add_integration() {
    assert_eq!(add(10, 20), 30);
}

#[test]
fn test_add_large_numbers() {
    assert_eq!(add(1_000_000, 2_000_000), 3_000_000);
}
