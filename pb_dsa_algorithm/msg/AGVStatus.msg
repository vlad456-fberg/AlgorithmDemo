# AGV Status Message
# Current status of an AGV in the fleet

string agv_id                     # Unique AGV identifier
string status                     # "idle", "busy", "charging", "maintenance", "error"
geometry_msgs/Pose current_pose   # Current position and orientation
float32 battery_level             # Battery percentage (0.0-100.0)
float32 battery_voltage           # Battery voltage
bool is_charging                  # Currently charging
string current_task_id            # Currently assigned task ID
string[] capabilities             # List of capabilities (e.g., ["refrigerated", "secure"])
float32 current_load              # Current load percentage
time last_update_time             # Last status update timestamp
string current_zone               # Current zone identifier

