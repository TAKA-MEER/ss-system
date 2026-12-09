from setuptools import setup

package_name = "ss_locator"

setup(
    name=package_name,
    version="0.1.0",
    packages=[package_name, package_name + ".demo2"],
    package_data={package_name + ".demo2": ["web/*.html", "web/*.js", "web/*.css"]},
    data_files=[
        ("share/ament_index/resource_index/packages", ["resource/" + package_name]),
        ("share/" + package_name, ["package.xml"]),
        ("share/" + package_name + "/config", ["config/locator.yaml"]),
    ],
    install_requires=["setuptools"],
    zip_safe=True,
    maintainer="ss-system maintainers",
    maintainer_email="maintainer@example.com",
    description="Panel locator node and estimation package.",
    license="AGPL-3.0-only",
    tests_require=["pytest"],
    entry_points={
        "console_scripts": [
            "locator_node = ss_locator.locator_node:main",
            "lug_demo = ss_locator.lug_demo:main",
            "locate_cli = ss_locator.locate_cli:main",
            "mount_calib = ss_locator.mount_calib:main",
        ],
    },
)
