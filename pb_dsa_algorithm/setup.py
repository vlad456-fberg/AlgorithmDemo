from setuptools import setup
import os
from glob import glob

package_name = 'pb_dsa_algorithm'

setup(
    name=package_name,
    version='1.0.0',
    packages=[package_name],
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        (os.path.join('share', package_name, 'launch'), glob('launch/*.py')),
        (os.path.join('share', package_name, 'config'), glob('config/*.yaml')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='Vladyslav Polishchuk',
    maintainer_email='vladyslav.polishchuk@example.com',
    description='Priority-Based Dynamic Sorting Algorithm for AGV fleet management',
    license='MIT',
    tests_require=['pytest'],
    entry_points={
        'console_scripts': [
            'task_dispatcher = pb_dsa_algorithm.task_dispatcher:main',
            'agv_fleet_manager = pb_dsa_algorithm.agv_fleet_manager:main',
            'route_planner = pb_dsa_algorithm.route_planner:main',
            'battery_manager = pb_dsa_algorithm.battery_manager:main',
        ],
    },
)

