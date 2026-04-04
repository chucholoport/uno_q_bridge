from setuptools import find_packages, setup

package_name = 'uno_q_bridge'

setup(
    name=package_name,
    version='0.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
    ],
    install_requires=[
        'setuptools',
        'msgpack'
    ],
    zip_safe=True,
    maintainer='jesus.loport',
    maintainer_email='jesus.loport@outlook.com',
    description='Arduino Uno Q bridge package',
    license='Apache-2.0',
    extras_require={
        'test': [
            'pytest',
        ],
    },
    entry_points={
        'console_scripts': [
            'uno_q_bridge = uno_q_bridge.uno_q_bridge:main',
            'chassis_bridge = uno_q_bridge.chassis_bridge:main',
        ],
    },
)
