use {{ cookiecutter.project_slug | replace('-', '_') }}::add;

fn main() {
    let result = add(2, 3);
    println!("2 + 3 = {result}");
}
