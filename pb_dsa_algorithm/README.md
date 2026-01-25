# Priority-Based Dynamic Sorting Algorithm (PB-DSA) for AGV Fleet Management

ROS 2 implementation of the PB-DSA algorithm for managing AGV fleets in hospital environments, as described in the bachelor's thesis "Návrh novej klasifikácie AGV systémov" by Vladyslav Polishchuk.

## Overview

The PB-DSA algorithm is designed to efficiently manage service AGVs (Automated Guided Vehicles) in hospital environments, ensuring critical deliveries (medicines, blood samples, transplants) arrive at their destination in the shortest possible time while optimizing the utilization of the entire AGV fleet.

## Features

- **Priority-Based Task Assignment**: Three priority levels (Critical 10min, High 30min, Standard 2h)
- **Dynamic AGV Selection**: Considers distance, battery level, current load, and capabilities
- **Route Planning**: SLAM-based navigation with obstacle avoidance
- **Battery Management**: Predictive charging and battery health monitoring
- **Fleet Coordination**: Centralized management of multiple AGVs

## System Architecture

The system consists of four main ROS 2 nodes:

1. **Task Dispatcher** (`task_dispatcher.py`): Main dispatcher that assigns tasks to AGVs based on priority and optimization criteria
2. **AGV Fleet Manager** (`agv_fleet_manager.py`): Manages the fleet of AGVs and tracks their status
3. **Route Planner** (`route_planner.py`): Plans optimal routes using SLAM-based navigation
4. **Battery Manager** (`battery_manager.py`): Monitors battery levels and predicts charging needs

## Installation

### Prerequisites

- ROS 2 (Humble or later)
- Python 3.8+
- Required Python packages: numpy, scipy

### Build Instructions

```bash
# Navigate to your ROS 2 workspace
cd ~/ros2_ws/src

# Clone or copy this package
# cd pb_dsa_algorithm

# Build the package
cd ~/ros2_ws
colcon build --packages-select pb_dsa_algorithm

# Source the workspace
source install/setup.bash
```

## Usage

### Launch the Complete System

```bash
ros2 launch pb_dsa_algorithm pb_dsa_system.launch.py
```

### Submit a Task

Using the ROS 2 service:

```bash
ros2 service call /pb_dsa/submit_task pb_dsa_algorithm/srv/SubmitTask \
  "{priority_level: 1, task_type: 'medicine', \
    pickup_location: {x: 20.0, y: 15.0, z: 0.0}, \
    delivery_location: {x: 30.0, y: 25.0, z: 0.0}}"
```

### Check Task Status

```bash
ros2 service call /pb_dsa/get_task_status pb_dsa_algorithm/srv/GetTaskStatus \
  "{task_id: 'your_task_id'}"
```

### Check AGV Status

```bash
ros2 service call /pb_dsa/get_agv_status pb_dsa_algorithm/srv/GetAGVStatus \
  "{agv_id: 'agv_001'}"
```

## Message Types

### Task Message
- `task_id`: Unique identifier
- `priority_level`: 1 (Critical), 2 (High), 3 (Standard)
- `task_type`: "medicine", "blood_sample", "transplant", "waste", "supplies"
- `pickup_location` / `delivery_location`: Geometry points
- `deadline`: Absolute deadline timestamp

### AGVStatus Message
- `agv_id`: Unique AGV identifier
- `status`: "idle", "busy", "charging", "maintenance", "error"
- `battery_level`: Battery percentage (0-100)
- `current_pose`: Current position and orientation
- `capabilities`: List of capabilities (e.g., ["refrigerated", "secure"])

## Algorithm Details

### Priority Levels

1. **Priority Level 1 (Critical)**: 10-minute deadline
   - Urgent medicines
   - Blood samples
   - Organ transplants
   
2. **Priority Level 2 (High)**: 30-minute deadline
   - High-priority supplies
   - Time-sensitive materials
   
3. **Priority Level 3 (Standard)**: 2-hour deadline
   - Standard deliveries
   - Non-urgent supplies

### Task Assignment Scoring

The algorithm scores available AGVs based on:
- **Distance** (40% weight): Distance to pickup location
- **Battery Level** (30% weight): Prefer AGVs with higher battery
- **Current Load** (20% weight): Prefer less loaded AGVs
- **Capabilities** (50 point penalty): Missing required capabilities

Critical tasks (Priority 1) receive a 0.7x score multiplier to prioritize closer AGVs.

## Configuration

Edit `config/pb_dsa_config.yaml` to customize:
- Priority time limits
- Assignment weights
- Battery thresholds
- Route planning parameters
- Integration settings

## Integration

The system is designed for integration with:
- **Hospital Information Systems (HIS)**: Via REST API
- **Laboratory Information Systems (LIS)**: Via REST API
- **MQTT**: For real-time communication
- **Wi-Fi 6**: For AGV communication

## Testing

A demo fleet of 3 AGVs is initialized by default:
- `agv_001`: Refrigerated, secure capabilities
- `agv_002`: Standard capabilities
- `agv_003`: Refrigerated, secure, heavy load capabilities

## Future Enhancements

- Full SLAM integration with actual map data
- Advanced pathfinding algorithms (A*, RRT*)
- Machine learning for demand prediction
- Multi-floor navigation with elevator integration
- Real-time obstacle detection and avoidance
- Integration with hospital QR code systems

## License

MIT License

## Author

Vladyslav Polishchuk  
Technical University of Košice  
Faculty of Mining, Ecology, Process Control and Geotechnology

## References

Based on the bachelor's thesis: "Návrh novej klasifikácie AGV systémov" (2026)

