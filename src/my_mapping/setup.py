from setuptools import setup
import os
from glob import glob

package_name = 'my_mapping'

setup(
    name=package_name,
    version='0.0.1',
    packages=[package_name],
    data_files=[
        ('share/ament_index/resource_index/packages',
         ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        # This will catch your new desktop_mapping_foxglove.launch.py
        (os.path.join('share', package_name, 'launch'), 
         glob('launch/*.py')),
        # Config files for SLAM and LiDAR params
        (os.path.join('share', package_name, 'config'), 
         glob('config/*.yaml')),
        # Scripts for networking or setup
        (os.path.join('share', package_name, 'scripts'), 
         glob('scripts/*.sh')),
        # Saved maps
        (os.path.join('share', package_name, 'maps'), 
         glob('maps/*')),
    ],
    entry_points={
        'console_scripts': [
            'pc2laser=my_mapping.pc2laser:main',
            'odom_relay=my_mapping.odom_relay:main',
            'yahboom_imu=my_mapping.yahboom_imu:main',
            'imu_cov_fixer = my_mapping.imu_cov_fixer:main'
        ],
    },
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='gvp',
    # You might want to update this email if you start your mapping company!
    maintainer_email='gvp@nvidia.com',
    description='LiDAR-based mapping platform for autonomous drones and robots',
    license='Apache-2.0',
    tests_require=['pytest'],
)
