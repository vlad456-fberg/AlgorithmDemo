#!/usr/bin/env python3
"""
Battery Manager Node
Manages AGV battery charging and predicts charging needs
"""

import rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile, ReliabilityPolicy
from typing import Dict
import time

from pb_dsa_algorithm.msg import AGVStatus
from std_msgs.msg import Float32


class BatteryManager(Node):
    """
    Battery Manager for AGV Fleet
    
    Monitors battery levels, predicts charging needs, and coordinates
    charging schedules to minimize downtime.
    """
    
    def __init__(self):
        super().__init__('battery_manager')
        
        qos_profile = QoSProfile(
            reliability=ReliabilityPolicy.RELIABLE,
            depth=10
        )
        
        self.agv_status_sub = self.create_subscription(
            AGVStatus,
            '/pb_dsa/agv_status',
            self.agv_status_callback,
            qos_profile
        )
        
        self.charging_request_pub = self.create_publisher(
            Float32,
            '/pb_dsa/charging_requests',
            qos_profile
        )
        
        self.agv_batteries: Dict[str, Dict] = {}
        
        self.low_battery_threshold = 20.0
        self.optimal_battery_min = 80.0
        self.critical_battery_threshold = 10.0
        
        self.create_timer(5.0, self.monitor_batteries)
        
        self.get_logger().info('Battery Manager initialized')
    
    def agv_status_callback(self, msg: AGVStatus):
        """Update battery status for AGV"""
        agv_id = msg.agv_id
        
        if agv_id not in self.agv_batteries:
            self.agv_batteries[agv_id] = {
                'battery_level': msg.battery_level,
                'voltage': msg.battery_voltage,
                'is_charging': msg.is_charging,
                'last_update': time.time(),
                'charging_history': []
            }
        else:
            self.agv_batteries[agv_id]['battery_level'] = msg.battery_level
            self.agv_batteries[agv_id]['voltage'] = msg.battery_voltage
            self.agv_batteries[agv_id]['is_charging'] = msg.is_charging
            self.agv_batteries[agv_id]['last_update'] = time.time()
    
    def monitor_batteries(self):
        """Monitor all AGV batteries and predict charging needs"""
        current_time = time.time()
        
        for agv_id, battery_data in self.agv_batteries.items():
            battery_level = battery_data['battery_level']
            
            if battery_level < self.critical_battery_threshold:
                self.get_logger().warn(
                    f'AGV {agv_id} has critical battery level: {battery_level:.1f}%'
                )
            
            if not battery_data['is_charging']:
                if battery_level < self.low_battery_threshold:
                    self.get_logger().info(
                        f'AGV {agv_id} should start charging soon '
                        f'(battery: {battery_level:.1f}%)'
                    )
    
    def predict_charging_time(self, agv_id: str, target_level: float = 90.0) -> float:
        """
        Predict time needed to charge AGV to target level
        
        Returns time in seconds
        """
        if agv_id not in self.agv_batteries:
            return 0.0
        
        battery_data = self.agv_batteries[agv_id]
        current_level = battery_data['battery_level']
        
        if current_level >= target_level:
            return 0.0
        
        charge_needed = target_level - current_level
        estimated_time = charge_needed * 10.0
        
        return estimated_time
    
    def should_charge_now(self, agv_id: str) -> bool:
        """Determine if AGV should start charging now"""
        if agv_id not in self.agv_batteries:
            return False
        
        battery_data = self.agv_batteries[agv_id]
        
        if battery_data['is_charging']:
            return False
        
        battery_level = battery_data['battery_level']
        
        if battery_level < self.low_battery_threshold:
            return True
        
        if battery_level < self.optimal_battery_min:
            return True
        
        return False
    
    def get_battery_health(self, agv_id: str) -> str:
        """Get battery health status"""
        if agv_id not in self.agv_batteries:
            return "unknown"
        
        battery_data = self.agv_batteries[agv_id]
        battery_level = battery_data['battery_level']
        voltage = battery_data['voltage']
        
        if battery_level < self.critical_battery_threshold:
            return "critical"
        elif battery_level < self.low_battery_threshold:
            return "low"
        elif voltage < 20.0:
            return "degraded"
        else:
            return "good"


def main(args=None):
    rclpy.init(args=args)
    battery_manager = BatteryManager()
    
    try:
        rclpy.spin(battery_manager)
    except KeyboardInterrupt:
        pass
    finally:
        battery_manager.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()

