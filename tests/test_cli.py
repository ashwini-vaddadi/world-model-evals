from importlib.metadata import version

from typer.testing import CliRunner

from wme.cli import app


def test_version_option_prints_the_installed_package_version():
    result = CliRunner().invoke(app, ["--version"])

    assert result.exit_code == 0
    assert version("wme") in result.output
