"""
Priority-Based Dynamic Sorting Algorithm (PB-DSA) pre servisné AGV v nemocniciach
Autor: Vladyslav Polishchuk
Technická univerzita v Košiciach, 2026
"""

import heapq
import time
from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime
import threading

class PriorityLevel(Enum):
    CRITICAL = 1
    HIGH = 2
    STANDARD = 3

class AGVStatus(Enum):
    AVAILABLE = "available"
    BUSY = "busy"
    CHARGING = "charging"
    MAINTENANCE = "maintenance"

class TaskStatus(Enum):
    PENDING = "pending"
    ASSIGNED = "assigned"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"

@dataclass(order=True)
class Task:
    priority: int
    deadline: int
    task_id: str = field(compare=False)
    item_type: str = field(compare=False)
    pickup_location: str = field(compare=False)
    delivery_location: str = field(compare=False)
    created_at: float = field(compare=False, default_factory=time.time)
    status: TaskStatus = field(compare=False, default=TaskStatus.PENDING)
    assigned_agv: Optional[str] = field(compare=False, default=None)
    
    def time_remaining(self) -> float:
        return self.deadline - (time.time() - self.created_at)

@dataclass
class AGV:
    id: str
    current_location: str
    battery_level: float
    status: AGVStatus
    current_task: Optional[str] = None
    task_queue: List[str] = field(default_factory=list)
    capabilities: List[str] = field(default_factory=list)
    
    def can_accept_task(self) -> bool:
        return (self.status == AGVStatus.AVAILABLE and 
                self.battery_level > 0.2 and 
                len(self.task_queue) < 5)

class PBDSAAlgorithm:
    def __init__(self, hospital_map: Dict[str, Dict[str, float]]):
        self.hospital_map = hospital_map
        self.tasks: Dict[str, Task] = {}
        self.agvs: Dict[str, AGV] = {}
        self.task_queue = []
        self.lock = threading.RLock()
        
        self.metrics = {
            'tasks_completed': 0,
            'tasks_failed': 0,
            'avg_completion_time': 0.0,
            'critical_on_time': 0,
            'critical_total': 0
        }
        
        self.monitor_thread = threading.Thread(target=self._monitor_tasks, daemon=True)
        self.monitor_thread.start()
    
    def _monitor_tasks(self):
        while True:
            with self.lock:
                failed_tasks = []
                
                for task_id, task in self.tasks.items():
                    if task.status in [TaskStatus.PENDING, TaskStatus.ASSIGNED, TaskStatus.IN_PROGRESS]:
                        if task.time_remaining() < 0:
                            task.status = TaskStatus.FAILED
                            self.metrics['tasks_failed'] += 1
                            if task.priority == PriorityLevel.CRITICAL.value:
                                self._handle_critical_failure(task)
                            failed_tasks.append(task_id)
                
                for task_id in failed_tasks:
                    self._remove_task_from_queue(task_id)
            
            time.sleep(10)
    
    def _handle_critical_failure(self, task: Task):
        self._send_alert_to_staff(task)
        self._find_alternative_solution(task)
    
    def _send_alert_to_staff(self, task: Task):
        alert_msg = {
            'type': 'critical_task_failed',
            'task_id': task.task_id,
            'item_type': task.item_type,
            'locations': f"{task.pickup_location} -> {task.delivery_location}",
            'timestamp': datetime.now().isoformat()
        }
    
    def _find_alternative_solution(self, task: Task):
        available_agvs = [a for a in self.agvs.values() 
                         if a.can_accept_task() and a.id != task.assigned_agv]
        
        if available_agvs:
            nearest_agv = self._find_nearest_agv(task.pickup_location, available_agvs)
            if nearest_agv:
                task.assigned_agv = nearest_agv.id
                task.status = TaskStatus.ASSIGNED
                nearest_agv.task_queue.append(task.task_id)
                nearest_agv.status = AGVStatus.BUSY
                heapq.heappush(self.task_queue, (task.priority, task.deadline, task.task_id))
                return
    
    def _find_nearest_agv(self, location: str, agv_list: List[AGV]) -> Optional[AGV]:
        if not agv_list:
            return None
        
        nearest_agv = min(agv_list, 
                         key=lambda agv: self._calculate_distance(agv.current_location, location))
        return nearest_agv
    
    def add_agv(self, agv: AGV):
        with self.lock:
            self.agvs[agv.id] = agv
    
    def add_task(self, task: Task):
        with self.lock:
            self.tasks[task.task_id] = task
            heapq.heappush(self.task_queue, (task.priority, task.deadline, task.task_id))
            
            if task.priority == PriorityLevel.CRITICAL.value:
                self.metrics['critical_total'] += 1
            
            if task.priority == PriorityLevel.CRITICAL.value:
                self._process_tasks()
    
    def _process_tasks(self):
        with self.lock:
            temp_queue = []
            
            while self.task_queue:
                priority, deadline, task_id = heapq.heappop(self.task_queue)
                
                task = self.tasks.get(task_id)
                if not task or task.status != TaskStatus.PENDING:
                    continue
                
                suitable_agv = self._find_best_agv_for_task(task)
                
                if suitable_agv:
                    task.status = TaskStatus.ASSIGNED
                    task.assigned_agv = suitable_agv.id
                    suitable_agv.task_queue.append(task_id)
                    suitable_agv.status = AGVStatus.BUSY
                    suitable_agv.current_location = task.pickup_location
                    
                    threading.Thread(target=self._execute_task, 
                                   args=(suitable_agv.id, task_id), 
                                   daemon=True).start()
                else:
                    temp_queue.append((priority, deadline, task_id))
            
            for item in temp_queue:
                heapq.heappush(self.task_queue, item)
    
    def _find_best_agv_for_task(self, task: Task) -> Optional[AGV]:
        available_agvs = [a for a in self.agvs.values() if a.can_accept_task()]
        
        if not available_agvs:
            return None
        
        scored_agvs = []
        
        for agv in available_agvs:
            score = 0.0
            
            distance = self._calculate_distance(agv.current_location, task.pickup_location)
            distance_score = 1.0 / (1.0 + distance)
            score += distance_score * 0.4
            
            battery_score = agv.battery_level
            score += battery_score * 0.3
            
            load_score = 1.0 - (len(agv.task_queue) / 10.0)
            score += max(0, load_score) * 0.2
            
            capability_score = 1.0 if self._check_capabilities(agv, task) else 0.5
            score += capability_score * 0.1
            
            scored_agvs.append((score, agv))
        
        scored_agvs.sort(reverse=True, key=lambda x: x[0])
        
        if scored_agvs and scored_agvs[0][0] > 0.5:
            return scored_agvs[0][1]
        
        return None
    
    def _calculate_distance(self, loc1: str, loc2: str) -> float:
        if loc1 == loc2:
            return 0.0
        
        distances = {loc: float('inf') for loc in self.hospital_map}
        distances[loc1] = 0
        visited = set()
        
        while len(visited) < len(self.hospital_map):
            current = None
            min_dist = float('inf')
            
            for loc in self.hospital_map:
                if loc not in visited and distances[loc] < min_dist:
                    min_dist = distances[loc]
                    current = loc
            
            if current is None or current == loc2:
                break
            
            visited.add(current)
            
            for neighbor, weight in self.hospital_map[current].items():
                if neighbor not in visited:
                    new_dist = distances[current] + weight
                    if new_dist < distances[neighbor]:
                        distances[neighbor] = new_dist
        
        return distances.get(loc2, float('inf'))
    
    def _check_capabilities(self, agv: AGV, task: Task) -> bool:
        special_capabilities = {
            'blood': ['refrigerated', 'secure'],
            'organ': ['refrigerated', 'secure', 'monitored'],
            'medicine': ['secure'],
            'hazardous': ['sealed', 'ventilated']
        }
        
        required = special_capabilities.get(task.item_type, [])
        return all(cap in agv.capabilities for cap in required)
    
    def _execute_task(self, agv_id: str, task_id: str):
        with self.lock:
            agv = self.agvs.get(agv_id)
            task = self.tasks.get(task_id)
            
            if not agv or not task:
                return
            
            task.status = TaskStatus.IN_PROGRESS
            agv.current_task = task_id
        
        pickup_to_delivery = self._calculate_distance(
            task.pickup_location, 
            task.delivery_location
        )
        
        travel_time = pickup_to_delivery
        
        time.sleep(min(2, travel_time / 4))
        time.sleep(max(1, travel_time - 2))
        time.sleep(1)
        
        with self.lock:
            task.status = TaskStatus.COMPLETED
            agv.current_task = None
            if task_id in agv.task_queue:
                agv.task_queue.remove(task_id)
            
            agv.current_location = task.delivery_location
            agv.battery_level -= travel_time * 0.01
            
            self.metrics['tasks_completed'] += 1
            completion_time = time.time() - task.created_at
            
            if self.metrics['avg_completion_time'] == 0:
                self.metrics['avg_completion_time'] = completion_time
            else:
                self.metrics['avg_completion_time'] = (
                    self.metrics['avg_completion_time'] * 0.9 + 
                    completion_time * 0.1
                )
            
            if task.priority == PriorityLevel.CRITICAL.value:
                if completion_time <= task.deadline:
                    self.metrics['critical_on_time'] += 1
            
            if agv.battery_level < 0.3:
                self._send_to_charging(agv_id)
            elif not agv.task_queue:
                agv.status = AGVStatus.AVAILABLE
    
    def _send_to_charging(self, agv_id: str):
        with self.lock:
            agv = self.agvs.get(agv_id)
            if agv:
                agv.status = AGVStatus.CHARGING
                
                threading.Thread(target=self._charge_agv, args=(agv_id,), daemon=True).start()
    
    def _charge_agv(self, agv_id: str):
        time.sleep(30)
        
        with self.lock:
            agv = self.agvs.get(agv_id)
            if agv:
                agv.battery_level = 1.0
                agv.status = AGVStatus.AVAILABLE
    
    def _remove_task_from_queue(self, task_id: str):
        new_queue = []
        for priority, deadline, tid in self.task_queue:
            if tid != task_id:
                new_queue.append((priority, deadline, tid))
        
        self.task_queue = new_queue
        heapq.heapify(self.task_queue)
    
    def get_metrics(self) -> Dict:
        with self.lock:
            metrics = self.metrics.copy()
            
            total = metrics['tasks_completed'] + metrics['tasks_failed']
            if total > 0:
                metrics['success_rate'] = metrics['tasks_completed'] / total * 100
            else:
                metrics['success_rate'] = 0.0
            
            if metrics['critical_total'] > 0:
                metrics['critical_success_rate'] = (
                    metrics['critical_on_time'] / metrics['critical_total'] * 100
                )
            else:
                metrics['critical_success_rate'] = 0.0
            
            metrics['agv_status'] = {
                'total': len(self.agvs),
                'available': len([a for a in self.agvs.values() 
                                 if a.status == AGVStatus.AVAILABLE]),
                'busy': len([a for a in self.agvs.values() 
                            if a.status == AGVStatus.BUSY]),
                'charging': len([a for a in self.agvs.values() 
                                if a.status == AGVStatus.CHARGING])
            }
            
            return metrics

def create_sample_hospital_map():
    return {
        'pharmacy': {'corridor1': 10, 'elevator_a': 15},
        'corridor1': {'pharmacy': 10, 'lab': 20, 'elevator_a': 5},
        'lab': {'corridor1': 20, 'surgery': 15},
        'surgery': {'lab': 15, 'icu': 10, 'elevator_a': 25},
        'icu': {'surgery': 10, 'ward_a': 30},
        'ward_a': {'icu': 30, 'elevator_a': 20},
        'elevator_a': {'pharmacy': 15, 'corridor1': 5, 'surgery': 25, 'ward_a': 20, 'storage': 10},
        'storage': {'elevator_a': 10, 'charging_station': 5},
        'charging_station': {'storage': 5}
    }
