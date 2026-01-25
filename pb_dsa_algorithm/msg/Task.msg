# Priority-Based Dynamic Sorting Algorithm - Task Message
# Represents a delivery task for AGV

string task_id                    # Unique task identifier
uint8 priority_level              # 1=Critical (10min), 2=High (30min), 3=Standard (2h)
string task_type                  # "medicine", "blood_sample", "transplant", "waste", "supplies"
geometry_msgs/Point pickup_location
geometry_msgs/Point delivery_location
string pickup_zone                # Zone identifier for pickup
string delivery_zone              # Zone identifier for delivery
time deadline                    # Absolute deadline timestamp
time created_time                 # Task creation timestamp
string status                     # "pending", "assigned", "in_progress", "completed", "failed"
string assigned_agv_id            # AGV assigned to this task
string qr_code                    # QR code for tracking
string hospital_system_id        # Integration with HIS/LIS

