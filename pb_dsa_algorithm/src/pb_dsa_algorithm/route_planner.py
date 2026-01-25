#!/usr/bin/env python3
"""
Route Planner Node
Plans optimal routes for AGVs using SLAM-based navigation
"""

import rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile, ReliabilityPolicy
import math
from typing import List, Tuple
import numpy as np

from pb_dsa_algorithm.msg import TaskAssignment
from nav_msgs.msg import Path
from geometry_msgs.msg import PoseStamped, Point
from std_msgs.msg import Header


class RoutePlanner(Node):
    """
    Route Planner for AGV Navigation
    
    Uses SLAM-based navigation to plan optimal routes.
    Considers obstacles, corridors, and dynamic environment changes.
    """
    
    def __init__(self):
        super().__init__('route_planner')
        
        qos_profile = QoSProfile(
            reliability=ReliabilityPolicy.RELIABLE,
            depth=10
        )
        
        self.task_assignment_sub = self.create_subscription(
            TaskAssignment,
            '/pb_dsa/task_assignments',
            self.task_assignment_callback,
            qos_profile
        )
        
        self.route_pub = self.create_publisher(
            Path,
            '/pb_dsa/planned_routes',
            qos_profile
        )
        
        self.obstacles: List[Tuple[float, float, float]] = []
        self.corridors: List[Tuple[float, float, float, float]] = []
        
        self.initialize_demo_map()
        
        self.get_logger().info('Route Planner initialized')
    
    def initialize_demo_map(self):
        """Initialize demo map with corridors and obstacles"""
        self.corridors = [
            (0.0, 0.0, 50.0, 0.0),
            (0.0, 0.0, 0.0, 30.0),
            (25.0, 0.0, 25.0, 30.0),
        ]
        
        self.obstacles = [
            (15.0, 15.0, 2.0),
            (35.0, 10.0, 1.5),
        ]
    
    def task_assignment_callback(self, msg: TaskAssignment):
        """Plan route when task is assigned"""
        route = self.plan_route(
            start=(10.0, 5.0),
            pickup=(msg.planned_route.poses[0].pose.position.x if msg.planned_route.poses 
                   else 20.0, 
                   msg.planned_route.poses[0].pose.position.y if msg.planned_route.poses 
                   else 15.0),
            delivery=(msg.planned_route.poses[-1].pose.position.x if msg.planned_route.poses 
                     else 30.0,
                     msg.planned_route.poses[-1].pose.position.y if msg.planned_route.poses 
                     else 20.0)
        )
        
        if route:
            path_msg = Path()
            path_msg.header = Header()
            path_msg.header.stamp = self.get_clock().now().to_msg()
            path_msg.header.frame_id = "map"
            path_msg.poses = route
            
            self.route_pub.publish(path_msg)
            self.get_logger().info(
                f'Planned route for task {msg.task_id} with {len(route)} waypoints'
            )
    
    def plan_route(self, start: Tuple[float, float], 
                   pickup: Tuple[float, float],
                   delivery: Tuple[float, float]) -> List[PoseStamped]:
        """
        Plan route from start -> pickup -> delivery
        
        Uses simplified path planning (in production would use A* or RRT*)
        """
        route = []
        
        waypoints = [start, pickup, delivery]
        
        current_time = self.get_clock().now()
        
        for i, waypoint in enumerate(waypoints):
            if i > 0:
                prev_waypoint = waypoints[i-1]
                intermediate = self.get_corridor_waypoints(prev_waypoint, waypoint)
                route.extend(intermediate)
            
            pose_stamped = PoseStamped()
            pose_stamped.header = Header()
            pose_stamped.header.stamp = current_time.to_msg()
            pose_stamped.header.frame_id = "map"
            pose_stamped.pose.position = Point(x=waypoint[0], y=waypoint[1], z=0.0)
            route.append(pose_stamped)
        
        return route
    
    def get_corridor_waypoints(self, start: Tuple[float, float], 
                              end: Tuple[float, float]) -> List[PoseStamped]:
        """
        Get waypoints along corridors between start and end points
        Simplified implementation - would use proper pathfinding in production
        """
        waypoints = []
        
        dx = end[0] - start[0]
        dy = end[1] - start[1]
        distance = math.sqrt(dx*dx + dy*dy)
        
        num_waypoints = max(2, int(distance / 5.0))
        
        current_time = self.get_clock().now()
        
        for i in range(1, num_waypoints):
            t = i / num_waypoints
            x = start[0] + t * dx
            y = start[1] + t * dy
            
            if self.is_point_clear((x, y)):
                pose_stamped = PoseStamped()
                pose_stamped.header = Header()
                pose_stamped.header.stamp = current_time.to_msg()
                pose_stamped.header.frame_id = "map"
                pose_stamped.pose.position = Point(x=x, y=y, z=0.0)
                waypoints.append(pose_stamped)
        
        return waypoints
    
    def is_point_clear(self, point: Tuple[float, float]) -> bool:
        """Check if point is clear of obstacles"""
        for obstacle in self.obstacles:
            dist = math.sqrt(
                (point[0] - obstacle[0])**2 + 
                (point[1] - obstacle[1])**2
            )
            if dist < obstacle[2]:
                return False
        return True
    
    def calculate_route_cost(self, route: List[PoseStamped]) -> float:
        """Calculate total cost/distance of route"""
        if len(route) < 2:
            return 0.0
        
        total_distance = 0.0
        for i in range(1, len(route)):
            p1 = route[i-1].pose.position
            p2 = route[i].pose.position
            dx = p2.x - p1.x
            dy = p2.y - p1.y
            total_distance += math.sqrt(dx*dx + dy*dy)
        
        return total_distance
    
    def optimize_route(self, route: List[PoseStamped]) -> List[PoseStamped]:
        """
        Optimize route by removing unnecessary waypoints
        (Simplified - would use more sophisticated algorithms in production)
        """
        if len(route) <= 2:
            return route
        
        optimized = [route[0]]
        
        for i in range(1, len(route) - 1):
            prev_point = (route[i-1].pose.position.x, route[i-1].pose.position.y)
            curr_point = (route[i].pose.position.x, route[i].pose.position.y)
            next_point = (route[i+1].pose.position.x, route[i+1].pose.position.y)
            
            if self.is_path_clear(prev_point, next_point):
                continue
            else:
                optimized.append(route[i])
        
        optimized.append(route[-1])
        return optimized
    
    def is_path_clear(self, start: Tuple[float, float], 
                      end: Tuple[float, float]) -> bool:
        """Check if straight path between two points is clear"""
        dx = end[0] - start[0]
        dy = end[1] - start[1]
        distance = math.sqrt(dx*dx + dy*dy)
        
        num_samples = max(5, int(distance / 1.0))
        
        for i in range(num_samples + 1):
            t = i / num_samples
            x = start[0] + t * dx
            y = start[1] + t * dy
            
            if not self.is_point_clear((x, y)):
                return False
        
        return True


def main(args=None):
    rclpy.init(args=args)
    route_planner = RoutePlanner()
    
    try:
        rclpy.spin(route_planner)
    except KeyboardInterrupt:
        pass
    finally:
        route_planner.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()

