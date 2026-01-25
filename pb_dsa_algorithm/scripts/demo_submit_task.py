#!/usr/bin/env python3
"""
Demo script to submit tasks to the PB-DSA system
"""

import rclpy
from rclpy.node import Node
from pb_dsa_algorithm.srv import SubmitTask
from geometry_msgs.msg import Point
import sys


def submit_task_demo():
    """Submit a demo task to the PB-DSA system"""
    rclpy.init()
    
    node = Node('demo_task_submitter')
    client = node.create_client(SubmitTask, '/pb_dsa/submit_task')
    
    # Wait for service to be available
    if not client.wait_for_service(timeout_sec=5.0):
        node.get_logger().error('Service /pb_dsa/submit_task not available')
        return
    
    # Create request
    request = SubmitTask.Request()
    request.priority_level = 1  # Critical
    request.task_type = "medicine"
    request.pickup_location = Point(x=20.0, y=15.0, z=0.0)
    request.delivery_location = Point(x=30.0, y=25.0, z=0.0)
    request.pickup_zone = "pharmacy"
    request.delivery_zone = "ward_3"
    request.qr_code = "QR123456"
    request.hospital_system_id = "HIS001"
    
    # Send request
    node.get_logger().info('Submitting task...')
    future = client.call_async(request)
    rclpy.spin_until_future_complete(node, future)
    
    if future.result() is not None:
        response = future.result()
        if response.success:
            node.get_logger().info(f'Task submitted successfully! Task ID: {response.task_id}')
        else:
            node.get_logger().error(f'Task submission failed: {response.message}')
    else:
        node.get_logger().error('Service call failed')
    
    node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    submit_task_demo()

