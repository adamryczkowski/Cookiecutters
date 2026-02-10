"""Default environment plot modules.

This package contains plot modules for the default Python environment.
Each module should define a generate_and_save() function that creates
and saves a plot to the output directory.

Plot Output Convention:
    plots/default/src/{name}.py -> docs/images/plots/default/{name}.svg

AsciiDoc Reference:
    image::plots/default/{name}.svg[Alt text]

Example module structure:
    def generate_and_save() -> Path:
        '''Generate and save the plot.'''
        fig = create_figure()
        output_path = get_output_path()
        fig.savefig(output_path)
        plt.close(fig)
        return output_path

    def get_output_path() -> Path:
        '''Return the output path for this plot.'''
        return Path(__file__).parents[3] / "docs" / "images" / "plots" / "default" / "example.svg"
"""
