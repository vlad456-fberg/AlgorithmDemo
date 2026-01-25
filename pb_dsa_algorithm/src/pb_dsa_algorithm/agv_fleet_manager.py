#!/usr/bin/env python3
"""
AGV Fleet Manager Node
Manages the fleet of AGVs, tracks their status, and coordinates with the dispatcher
"""

import rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile, ReliabilityPolicy, DurabilityPolicy
import time
from typing import Dict

from pb_dsa_algorithm.msg import AGVStatus, TaskAssignment
from pb_dsa_algorithm.srv import GetAGVStatus
from geometry_msgs.msg import Pose, Point, Quaternion
from std_msgs.msg import Header


class AGVFleetManager(Node):
    """
    AGV Fleet Manager
    
    Maintains registry of all AGVs in the fleet and their current status.
    Publishes AGV status updates and handles task assignments.
    """
    
    def __init__(self):
        super().__init__('agv_fleet_manager')
        
        qos_profile = QoSProfile(
            reliability=ReliabilityPolicy.RELIABLE,
            durability=DurabilityPolicy.TRANSIENT_LOCAL,
            depth=10
        )
        
        self.agv_status_pub = self.create_publisher(
            AGVStatus,
            '/pb_dsa/agv_status',
            qos_profile
        )
        
        self.task_assignment_sub = self.create_subscription(
            TaskAssignment,
            '/pb_dsa/task_assignments',
            self.task_assignment_callback,
            qos_profile
        )
        
        self.get_agv_status_srv = self.create_service(
            GetAGVStatus,
            '/pb_dsa/get_agv_status',
            self.get_agv_status_callback
        )
        
        self.fleet: Dict[str, AGVStatus] = {}
        
        self.initialize_demo_fleet()
        
        self.create_timer(2.0, self.publish_fleet_status)
        
        self.get_logger().info('AGV Fleet Manager initialized')
    
    def initialize_demo_fleet(self):
        """Initialize demo fleet of AGVs for testing"""
        demo_agvs = [
            {
                'id': 'agv_001',
                'initial_pose': (10.0, 5.0, 0.0),
                'capabilities': ['refrigerated', 'secure'],
                'battery': 85.0
            },
            {
                'id': 'agv_002',
                'initial_pose': (15.0, 10.0, 0.0),
                'capabilities': ['standard'],
                'battery': 92.0
            },
            {
                'id': 'agv_003',
                'initial_pose': (20.0, 8.0, 0.0),
                'capabilities': ['refrigerated', 'secure', 'heavy_load'],
                'battery': 78.0
            },
        ]
        
        for agv_config in demo_agvs:
            agv_status = AGVStatus()
            agv_status.agv_id = agv_config['id']
            agv_status.status = "idle"
            agv_status.battery_level = agv_config['battery']
            agv_status.battery_voltage = 24.0
            agv_status.is_charging = False
            agv_status.current_task_id = ""
            agv_status.capabilities = agv_config['capabilities']
            agv_status.current_load = 0.0
            agv_status.current_zone = "zone_1"
            
            agv_status.current_pose = Pose()
            agv_status.current_pose.position = Point(
                x=float(agv_config['initial_pose'][0]),
                y=float(agv_config['initial_pose'][1]),
                z=float(agv_config['initial_pose'][2])
            )
            agv_status.current_pose.orientation = Quaternion(x=0.0, y=0.0, z=0.0, w=1.0)
            
            self.fleet[agv_config['id']] = agv_status
        
        self.get_logger().info(f'Initialized {len(self.fleet)} AGVs in fleet')
    
    def task_assignment_callback(self, msg: TaskAssignment):
        """Handle task assignment to AGV"""
        agv_id = msg.agv_id
        
        if agv_id in self.fleet:
            agv = self.fleet[agv_id]
            agv.status = "busy"
            agv.current_task_id = msg.task_id
            self.get_logger().info(
                f'AGV {agv_id} assigned task {msg.task_id}'
            )
        else:
            self.get_logger().warn(f'Unknown AGV ID: {agv_id}')
    
    def get_agv_status_callback(self, request, response):
        """Service callback to get AGV status"""
        agv_id = request.agv_id
        
        if agv_id in self.fleet:
            agv = self.fleet[agv_id]
            response.found = True
            response.status = agv.status
            response.battery_level = agv.battery_level
            response.current_pose = agv.current_pose
            response.current_task_id = agv.current_task_id
        else:
            response.found = False
            response.status = ""
            response.battery_level = 0.0
            response.current_task_id = ""
        
        return response
    
    def publish_fleet_status(self):
        """Publish status updates for all AGVs in fleet"""
        current_time = self.get_clock().now()
        
        for agv_id, agv_status in self.fleet.items():
            agv_status.last_update_time = current_time.to_msg()
            
            if not agv_status.is_charging and agv_status.status == "busy":
                agv_status.battery_level = max(0.0, agv_status.battery_level - 0.1)
            
            if agv_status.battery_level < 20.0 and agv_status.status == "idle":
                agv_status.status = "charging"
                agv_status.is_charging = True
                self.get_logger().info(f'AGV {agv_id} started charging (battery: {agv_status.battery_level:.1f}%)')
            
            if agv_status.is_charging:
                agv_status.battery_level = min(100.0, agv_status.battery_level + 1.0)
                if agv_status.battery_level >= 90.0:
                    agv_status.is_charging = False
                    agv_status.status = "idle"
                    self.get_logger().info(f'AGV {agv_id} finished charging')
            
            self.agv_status_pub.publish(agv_status)
    
    def update_agv_pose(self, agv_id: str, new_pose: Pose):
        """Update AGV position (called by navigation system)"""
        if agv_id in self.fleet:
            self.fleet[agv_id].current_pose = new_pose
    
    def task_completed(self, agv_id: str, task_id: str):
        """Handle task completion"""
        if agv_id in self.fleet:
            agv = self.fleet[agv_id]
            if agv.current_task_id == task_id:
                agv.current_task_id = ""
                agv.status = "idle"
                self.get_logger().info(f'AGV {agv_id} completed task {task_id}')


def main(args=None):
    rclpy.init(args=args)
    fleet_manager = AGVFleetManager()
    
    try:
        rclpy.spin(fleet_manager)
    except KeyboardInterrupt:
        pass
    finally:
        fleet_manager.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()

