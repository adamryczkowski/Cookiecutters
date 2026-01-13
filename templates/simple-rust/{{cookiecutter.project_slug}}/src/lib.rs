//! {{ cookiecutter.project_description }}
//!
//! # Examples
//!
//! ```
//! use {{ cookiecutter.project_slug | replace('-', '_') }}::add;
//! assert_eq!(add(2, 3), 5);
//! ```

/// Adds two numbers together.
///
/// # Examples
///
/// ```
/// use {{ cookiecutter.project_slug | replace('-', '_') }}::add;
/// assert_eq!(add(2, 2), 4);
/// ```
#[must_use]
pub const fn add(left: u64, right: u64) -> u64 {
    left + right
}

/// A greeter that holds a name.
#[derive(Debug, Clone)]
pub struct Greeter {
    name: String,
}

impl Greeter {
    /// Creates a new greeter with the given name.
    ///
    /// # Examples
    ///
    /// ```
    /// use {{ cookiecutter.project_slug | replace('-', '_') }}::Greeter;
    /// let greeter = Greeter::new("World");
    /// ```
    #[must_use]
    pub fn new(name: impl Into<String>) -> Self {
        Self { name: name.into() }
    }

    /// Returns a greeting message.
    ///
    /// # Examples
    ///
    /// ```
    /// use {{ cookiecutter.project_slug | replace('-', '_') }}::Greeter;
    /// let greeter = Greeter::new("Rust");
    /// assert_eq!(greeter.greet(), "Hello, Rust!");
    /// ```
    #[must_use]
    pub fn greet(&self) -> String {
        format!("Hello, {}!", self.name)
    }

    /// Returns the name stored in the greeter.
    #[must_use]
    pub fn name(&self) -> &str {
        &self.name
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_add() {
        assert_eq!(add(2, 2), 4);
    }

    #[test]
    fn test_add_zero() {
        assert_eq!(add(0, 5), 5);
        assert_eq!(add(5, 0), 5);
    }

    #[test]
    fn test_greeter_new() {
        let greeter = Greeter::new("World");
        assert_eq!(greeter.name(), "World");
    }

    #[test]
    fn test_greeter_greet() {
        let greeter = Greeter::new("Rust");
        assert_eq!(greeter.greet(), "Hello, Rust!");
    }

    #[test]
    fn test_greeter_clone() {
        let greeter = Greeter::new("Test");
        let cloned = greeter.clone();
        assert_eq!(greeter.name(), cloned.name());
    }
}
