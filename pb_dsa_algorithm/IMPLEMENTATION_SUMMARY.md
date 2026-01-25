# PB-DSA Algorithm Implementation Summary

## Overview

This ROS 2 package implements the **Priority-Based Dynamic Sorting Algorithm (PB-DSA)** as described in the bachelor's thesis "Návrh novej klasifikácie AGV systémov" by Vladyslav Polishchuk.

## Package Structure

```
pb_dsa_algorithm/
├── CMakeLists.txt              # Build configuration
├── package.xml                  # Package metadata
├── setup.py                     # Python package setup
├── README.md                    # English documentation
├── README_SK.md                # Slovak documentation
├── IMPLEMENTATION_SUMMARY.md    # This file
├── config/
│   └── pb_dsa_config.yaml      # Configuration parameters
├── launch/
│   └── pb_dsa_system.launch.py # Launch file for entire system
├── msg/                         # Custom message definitions
│   ├── Task.msg
│   ├── AGVStatus.msg
│   └── TaskAssignment.msg
├── srv/                         # Custom service definitions
│   ├── SubmitTask.srv
│   ├── GetTaskStatus.srv
│   ├── AssignTask.srv
│   └── GetAGVStatus.srv
├── src/pb_dsa_algorithm/       # Python source code
│   ├── __init__.py
│   ├── task_dispatcher.py      # Main dispatcher node
│   ├── agv_fleet_manager.py    # Fleet management node
│   ├── route_planner.py        # Route planning node
│   └── battery_manager.py      # Battery management node
└── scripts/
    └── demo_submit_task.py      # Demo script
```

## Core Components

### 1. Task Dispatcher (`task_dispatcher.py`)

**Purpose**: Main algorithm implementation that assigns tasks to AGVs based on priority and optimization criteria.

**Key Features**:
- Priority-based task queue management (3 levels: Critical 10min, High 30min, Standard 2h)
- Dynamic AGV selection using multi-criteria scoring:
  - Distance to pickup (40% weight)
  - Battery level (30% weight)
  - Current load (20% weight)
  - Capability matching (50 point penalty)
- Deadline monitoring and escalation
- Automatic task assignment loop

**ROS Interfaces**:
- Subscribes to: `/pb_dsa/tasks`, `/pb_dsa/agv_status`
- Publishes: `/pb_dsa/task_assignments`
- Services: `/pb_dsa/submit_task`, `/pb_dsa/get_task_status`, `/pb_dsa/assign_task`

### 2. AGV Fleet Manager (`agv_fleet_manager.py`)

**Purpose**: Manages the fleet of AGVs, tracks their status, and coordinates with the dispatcher.

**Key Features**:
- Fleet registry and status tracking
- Battery level monitoring
- Automatic charging coordination
- Task assignment handling
- Demo fleet initialization (3 AGVs)

**ROS Interfaces**:
- Subscribes to: `/pb_dsa/task_assignments`
- Publishes: `/pb_dsa/agv_status`
- Services: `/pb_dsa/get_agv_status`

### 3. Route Planner (`route_planner.py`)

**Purpose**: Plans optimal routes for AGVs using SLAM-based navigation.

**Key Features**:
- Route planning from start → pickup → delivery
- Obstacle avoidance
- Corridor-based navigation
- Route optimization (waypoint reduction)
- Path clearance checking

**ROS Interfaces**:
- Subscribes to: `/pb_dsa/task_assignments`
- Publishes: `/pb_dsa/planned_routes`

### 4. Battery Manager (`battery_manager.py`)

**Purpose**: Monitors battery levels and predicts charging needs.

**Key Features**:
- Battery level monitoring for all AGVs
- Charging time prediction
- Low battery threshold detection
- Battery health assessment
- Adaptive charging scheduling

**ROS Interfaces**:
- Subscribes to: `/pb_dsa/agv_status`
- Publishes: `/pb_dsa/charging_requests`

## Algorithm Flow

1. **Task Submission**: Task is submitted via service call with priority level, type, and locations
2. **Priority Queue**: Task is added to priority-sorted queue
3. **AGV Selection**: Algorithm scores available AGVs based on multiple criteria
4. **Task Assignment**: Best AGV is assigned and assignment is published
5. **Route Planning**: Route planner calculates optimal path
6. **Execution**: AGV executes task while status is monitored
7. **Completion**: Task completion updates fleet status

## Priority Levels

| Level | Time Limit | Use Cases |
|-------|------------|-----------|
| 1 (Critical) | 10 minutes | Urgent medicines, blood samples, organ transplants |
| 2 (High) | 30 minutes | High-priority supplies, time-sensitive materials |
| 3 (Standard) | 2 hours | Standard deliveries, non-urgent supplies |

## Configuration

All parameters can be configured in `config/pb_dsa_config.yaml`:
- Priority time limits
- Assignment scoring weights
- Battery thresholds
- Route planning parameters
- Integration settings

## Usage Example

### Launch System
```bash
ros2 launch pb_dsa_algorithm pb_dsa_system.launch.py
```

### Submit Critical Task
```bash
ros2 service call /pb_dsa/submit_task pb_dsa_algorithm/srv/SubmitTask \
  "{priority_level: 1, task_type: 'medicine', \
    pickup_location: {x: 20.0, y: 15.0, z: 0.0}, \
    delivery_location: {x: 30.0, y: 25.0, z: 0.0}, \
    pickup_zone: 'pharmacy', delivery_zone: 'ward_3'}"
```

### Check Task Status
```bash
ros2 service call /pb_dsa/get_task_status pb_dsa_algorithm/srv/GetTaskStatus \
  "{task_id: 'task_uuid_here'}"
```

## Integration Points

The system is designed for integration with:
- **Hospital Information Systems (HIS)**: Via REST API
- **Laboratory Information Systems (LIS)**: Via REST API  
- **MQTT**: For real-time communication (configurable)
- **Wi-Fi 6**: For AGV communication

## Future Enhancements

- Full SLAM integration with actual map data
- Advanced pathfinding (A*, RRT*)
- Machine learning for demand prediction
- Multi-floor navigation with elevator integration
- Real-time obstacle detection
- QR code system integration

## Testing

The package includes:
- Demo fleet of 3 AGVs with different capabilities
- Demo task submission script
- Simulated battery management
- Basic route planning

## Build and Run

```bash
# Build
cd ~/ros2_ws
colcon build --packages-select pb_dsa_algorithm

# Source
source install/setup.bash

# Run
ros2 launch pb_dsa_algorithm pb_dsa_system.launch.py
```

## Author

Vladyslav Polishchuk  
Technical University of Košice  
Faculty of Mining, Ecology, Process Control and Geotechnology

## License

MIT License

