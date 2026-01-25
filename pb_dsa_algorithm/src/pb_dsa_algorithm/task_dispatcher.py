#!/usr/bin/env python3
"""
Priority-Based Dynamic Sorting Algorithm (PB-DSA) - Task Dispatcher Node
Main dispatcher that assigns tasks to AGVs based on priority and optimization criteria
"""

import rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile, ReliabilityPolicy, DurabilityPolicy
import uuid
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import math

from pb_dsa_algorithm.msg import Task, TaskAssignment, AGVStatus
from pb_dsa_algorithm.srv import SubmitTask, GetTaskStatus, AssignTask


class TaskDispatcher(Node):
    """
    Priority-Based Dynamic Sorting Algorithm Dispatcher
    
    Manages task queue and assigns tasks to AGVs based on:
    - Priority level (1=Critical 10min, 2=High 30min, 3=Standard 2h)
    - Distance from pickup location
    - Battery status
    - Current load
    - Vehicle capabilities
    """
    
    def __init__(self):
        super().__init__('task_dispatcher')
        
        qos_profile = QoSProfile(
            reliability=ReliabilityPolicy.RELIABLE,
            durability=DurabilityPolicy.TRANSIENT_LOCAL,
            depth=10
        )
        
        self.task_assignment_pub = self.create_publisher(
            TaskAssignment,
            '/pb_dsa/task_assignments',
            qos_profile
        )
        
        self.task_sub = self.create_subscription(
            Task,
            '/pb_dsa/tasks',
            self.task_callback,
            qos_profile
        )
        
        self.agv_status_sub = self.create_subscription(
            AGVStatus,
            '/pb_dsa/agv_status',
            self.agv_status_callback,
            qos_profile
        )
        
        self.submit_task_srv = self.create_service(
            SubmitTask,
            '/pb_dsa/submit_task',
            self.submit_task_callback
        )
        
        self.get_task_status_srv = self.create_service(
            GetTaskStatus,
            '/pb_dsa/get_task_status',
            self.get_task_status_callback
        )
        
        self.assign_task_srv = self.create_service(
            AssignTask,
            '/pb_dsa/assign_task',
            self.assign_task_callback
        )
        
        self.pending_tasks: Dict[str, Task] = {}
        self.assigned_tasks: Dict[str, Task] = {}
        self.completed_tasks: Dict[str, Task] = {}
        self.agv_fleet: Dict[str, AGVStatus] = {}
        
        self.priority_limits = {
            1: 600,
            2: 1800,
            3: 7200
        }
        
        self.create_timer(1.0, self.assignment_loop)
        
        self.get_logger().info('PB-DSA Task Dispatcher initialized')
    
    def task_callback(self, msg: Task):
        """Handle incoming task messages"""
        self.get_logger().info(f'Received task: {msg.task_id} (Priority {msg.priority_level})')
        
        if msg.status == "pending":
            self.pending_tasks[msg.task_id] = msg
            self.attempt_task_assignment()
    
    def agv_status_callback(self, msg: AGVStatus):
        """Update AGV status in fleet registry"""
        self.agv_fleet[msg.agv_id] = msg
        
        if msg.status == "idle" and msg.current_task_id == "":
            self.attempt_task_assignment()
    
    def submit_task_callback(self, request, response):
        """Service callback for submitting new tasks"""
        try:
            task = Task()
            task.task_id = str(uuid.uuid4())
            task.priority_level = request.priority_level
            task.task_type = request.task_type
            task.pickup_location = request.pickup_location
            task.delivery_location = request.delivery_location
            task.pickup_zone = request.pickup_zone
            task.delivery_zone = request.delivery_zone
            task.qr_code = request.qr_code if request.qr_code else ""
            task.hospital_system_id = request.hospital_system_id if request.hospital_system_id else ""
            task.status = "pending"
            task.created_time = self.get_clock().now().to_msg()
            task.assigned_agv_id = ""
            
            deadline_seconds = self.priority_limits.get(task.priority_level, 7200)
            deadline_time = self.get_clock().now().to_msg()
            deadline_time.sec += deadline_seconds
            task.deadline = deadline_time
            
            self.pending_tasks[task.task_id] = task
            self.get_logger().info(
                f'Task submitted: {task.task_id} (Priority {task.priority_level}, '
                f'Type: {task.task_type})'
            )
            
            response.success = True
            response.task_id = task.task_id
            response.message = "Task submitted successfully"
            
            self.attempt_task_assignment()
            
        except Exception as e:
            self.get_logger().error(f'Error submitting task: {str(e)}')
            response.success = False
            response.task_id = ""
            response.message = f"Error: {str(e)}"
        
        return response
    
    def get_task_status_callback(self, request, response):
        """Service callback to get task status"""
        task_id = request.task_id
        
        task = None
        if task_id in self.pending_tasks:
            task = self.pending_tasks[task_id]
        elif task_id in self.assigned_tasks:
            task = self.assigned_tasks[task_id]
        elif task_id in self.completed_tasks:
            task = self.completed_tasks[task_id]
        
        if task:
            response.found = True
            response.status = task.status
            response.assigned_agv_id = task.assigned_agv_id
            if task.assigned_agv_id and task.assigned_agv_id in self.agv_fleet:
                agv = self.agv_fleet[task.assigned_agv_id]
                distance = self.calculate_distance(
                    agv.current_pose.position,
                    task.pickup_location
                ) + self.calculate_distance(
                    task.pickup_location,
                    task.delivery_location
                )
                estimated_seconds = int(distance / 0.5)
                response.estimated_delivery_time = self.get_clock().now().to_msg()
                response.estimated_delivery_time.sec += estimated_seconds
            response.message = "Task found"
        else:
            response.found = False
            response.message = "Task not found"
        
        return response
    
    def assign_task_callback(self, request, response):
        """Service callback for manual task assignment"""
        task_id = request.task_id
        agv_id = request.agv_id
        
        if task_id not in self.pending_tasks:
            response.success = False
            response.message = "Task not found in pending tasks"
            return response
        
        if agv_id not in self.agv_fleet:
            response.success = False
            response.message = "AGV not found in fleet"
            return response
        
        task = self.pending_tasks[task_id]
        agv = self.agv_fleet[agv_id]
        
        if agv.status != "idle":
            response.success = False
            response.message = f"AGV {agv_id} is not idle (status: {agv.status})"
            return response
        
        self.assign_task_to_agv(task, agv)
        response.success = True
        response.message = f"Task {task_id} assigned to AGV {agv_id}"
        
        return response
    
    def assignment_loop(self):
        """Main assignment loop - attempts to assign pending tasks"""
        self.attempt_task_assignment()
        self.check_task_deadlines()
    
    def attempt_task_assignment(self):
        """Attempt to assign pending tasks to available AGVs"""
        if not self.pending_tasks:
            return
        
        sorted_tasks = sorted(
            self.pending_tasks.values(),
            key=lambda t: (t.priority_level, t.deadline.sec)
        )
        
        available_agvs = [
            agv for agv in self.agv_fleet.values()
            if agv.status == "idle" and agv.current_task_id == ""
        ]
        
        if not available_agvs:
            return
        
        for task in sorted_tasks:
            if task.task_id in self.assigned_tasks:
                continue
            
            best_agv = self.find_best_agv_for_task(task, available_agvs)
            
            if best_agv:
                self.assign_task_to_agv(task, best_agv)
                available_agvs.remove(best_agv)
    
    def find_best_agv_for_task(self, task: Task, available_agvs: List[AGVStatus]) -> Optional[AGVStatus]:
        """
        Find the best AGV for a task based on multiple criteria:
        - Distance to pickup location
        - Battery level
        - Current load
        - Capabilities match
        """
        if not available_agvs:
            return None
        
        best_agv = None
        best_score = float('inf')
        
        for agv in available_agvs:
            distance = self.calculate_distance(
                agv.current_pose.position,
                task.pickup_location
            )
            
            distance_score = min(distance / 100.0, 1.0) * 40
            
            battery_score = (100.0 - agv.battery_level) / 100.0 * 30
            
            load_score = agv.current_load / 100.0 * 20
            
            capability_score = 0
            if task.task_type == "medicine" and "refrigerated" not in agv.capabilities:
                capability_score = 50
            
            total_score = distance_score + battery_score + load_score + capability_score
            
            if task.priority_level == 1:
                total_score *= 0.7
            
            if total_score < best_score:
                best_score = total_score
                best_agv = agv
        
        return best_agv
    
    def assign_task_to_agv(self, task: Task, agv: AGVStatus):
        """Assign a task to an AGV and publish assignment"""
        task.assigned_agv_id = agv.agv_id
        task.status = "assigned"
        
        if task.task_id in self.pending_tasks:
            del self.pending_tasks[task.task_id]
        self.assigned_tasks[task.task_id] = task
        
        assignment = TaskAssignment()
        assignment.task_id = task.task_id
        assignment.agv_id = agv.agv_id
        
        distance_to_pickup = self.calculate_distance(
            agv.current_pose.position,
            task.pickup_location
        )
        distance_to_delivery = self.calculate_distance(
            task.pickup_location,
            task.delivery_location
        )
        
        avg_speed = 0.5
        pickup_eta = int(distance_to_pickup / avg_speed)
        delivery_eta = int((distance_to_pickup + distance_to_delivery) / avg_speed)
        
        assignment.estimated_pickup_time = self.get_clock().now().to_msg()
        assignment.estimated_pickup_time.sec += pickup_eta
        
        assignment.estimated_delivery_time = self.get_clock().now().to_msg()
        assignment.estimated_delivery_time.sec += delivery_eta
        
        assignment.route_cost = distance_to_pickup + distance_to_delivery
        assignment.assignment_reason = f"Best match: distance={distance_to_pickup:.1f}m, battery={agv.battery_level:.1f}%"
        
        self.task_assignment_pub.publish(assignment)
        
        self.get_logger().info(
            f'Assigned task {task.task_id} (Priority {task.priority_level}) '
            f'to AGV {agv.agv_id}'
        )
    
    def check_task_deadlines(self):
        """Check for tasks approaching or past deadline"""
        current_time = self.get_clock().now()
        
        for task_id, task in list(self.pending_tasks.items()):
            deadline_time = task.deadline
            time_remaining = deadline_time.sec - current_time.nanoseconds // 1e9
            
            if time_remaining < 0:
                self.get_logger().warn(
                    f'Task {task_id} has passed deadline! Priority: {task.priority_level}'
                )
            elif time_remaining < 300:
                self.get_logger().warn(
                    f'Task {task_id} approaching deadline! {time_remaining}s remaining'
                )
    
    def calculate_distance(self, point1, point2) -> float:
        """Calculate Euclidean distance between two points"""
        dx = point1.x - point2.x
        dy = point1.y - point2.y
        dz = point1.z - point2.z
        return math.sqrt(dx*dx + dy*dy + dz*dz)
    
    def task_completed_callback(self, task_id: str):
        """Handle task completion"""
        if task_id in self.assigned_tasks:
            task = self.assigned_tasks[task_id]
            task.status = "completed"
            self.completed_tasks[task_id] = task
            del self.assigned_tasks[task_id]
            self.get_logger().info(f'Task {task_id} completed')


def main(args=None):
    rclpy.init(args=args)
    dispatcher = TaskDispatcher()
    
    try:
        rclpy.spin(dispatcher)
    except KeyboardInterrupt:
        pass
    finally:
        dispatcher.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()

