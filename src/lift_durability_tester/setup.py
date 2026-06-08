from glob import glob
from setuptools import find_packages, setup

package_name = "lift_durability_tester"

setup(
    name=package_name,
    version="0.1.0",
    packages=find_packages(exclude=["test"]),
    py_modules=["sitecustomize"],
    data_files=[
        ("share/ament_index/resource_index/packages", [f"resource/{package_name}"]),
        (f"share/{package_name}", ["package.xml"]),
        (f"share/{package_name}/config", glob("config/*.yaml")),
        (f"share/{package_name}/launch", glob("launch/*.launch.py")),
        (f"share/{package_name}/docs", glob("docs/*.md")),
    ],
    install_requires=["setuptools"],
    extras_require={"test": ["pytest"]},
    zip_safe=True,
    maintainer="maintainer",
    maintainer_email="maintainer@example.com",
    description="Lift up/down durability cycle tester with transition diagnosis and artifacts.",
    license="Apache-2.0",
    entry_points={
        "console_scripts": [
            "lift_cycle_tester = lift_durability_tester.lift_cycle_tester:main",
            "lift_event_recorder = lift_durability_tester.lift_event_recorder:main",
            "mock_lift_controller = lift_durability_tester.test_support.mock_lift_controller:main",
        ],
    },
)
