# Task Assignment Message
# Assignment of a task to an AGV

string task_id
string agv_id
nav_msgs/Path planned_route       # Planned route for the task
time estimated_pickup_time        # Estimated time to reach pickup
time estimated_delivery_time      # Estimated delivery time
float32 route_cost                # Calculated route cost
string assignment_reason          # Reason for this assignment

