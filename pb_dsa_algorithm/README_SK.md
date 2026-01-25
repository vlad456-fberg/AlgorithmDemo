# Algoritmus prioritného dynamického triedenia (PB-DSA) pre správu flotily AGV

ROS 2 implementácia algoritmu PB-DSA pre správu flotily AGV v nemocničnom prostredí podľa bakalárskej práce "Návrh novej klasifikácie AGV systémov" od Vladyslava Polishchuka.

## Prehľad

Algoritmus PB-DSA je navrhnutý na efektívnu správu servisných AGV (automatizovaných riadených vozidiel) v nemocničnom prostredí, pričom zabezpečuje, aby kritické zásielky (lieky, krvné vzorky, transplantáty) dorazili na miesto určenia v čo najkratšom čase a zároveň optimalizuje využitie celej flotily AGV.

## Funkcie

- **Priradenie úloh na základe priority**: Tri úrovne priority (Kritická 10min, Vysoká 30min, Štandardná 2h)
- **Dynamický výber AGV**: Zohľadňuje vzdialenosť, úroveň batérie, aktuálne zaťaženie a schopnosti
- **Plánovanie trás**: Navigácia založená na SLAM s vyhýbaním sa prekážkam
- **Správa batérií**: Prediktívne nabíjanie a monitorovanie zdravia batérie
- **Koordinácia flotily**: Centralizovaná správa viacerých AGV

## Architektúra systému

Systém pozostáva zo štyroch hlavných uzlov ROS 2:

1. **Task Dispatcher** (`task_dispatcher.py`): Hlavný dispečer, ktorý prideľuje úlohy AGV na základe priority a optimalizačných kritérií
2. **AGV Fleet Manager** (`agv_fleet_manager.py`): Spravuje flotilu AGV a sleduje ich stav
3. **Route Planner** (`route_planner.py`): Plánuje optimálne trasy pomocou navigácie založenej na SLAM
4. **Battery Manager** (`battery_manager.py`): Monitoruje úrovne batérií a predpovedá potreby nabíjania

## Inštalácia

### Predpoklady

- ROS 2 (Humble alebo novší)
- Python 3.8+
- Požadované Python balíčky: numpy, scipy

### Inštrukcie na zostavenie

```bash
# Prejdite do vášho ROS 2 workspace
cd ~/ros2_ws/src

# Naklonujte alebo skopírujte tento balík
# cd pb_dsa_algorithm

# Zostavte balík
cd ~/ros2_ws
colcon build --packages-select pb_dsa_algorithm

# Zdrojujte workspace
source install/setup.bash
```

## Použitie

### Spustenie kompletného systému

```bash
ros2 launch pb_dsa_algorithm pb_dsa_system.launch.py
```

### Odoslanie úlohy

Pomocou služby ROS 2:

```bash
ros2 service call /pb_dsa/submit_task pb_dsa_algorithm/srv/SubmitTask \
  "{priority_level: 1, task_type: 'medicine', \
    pickup_location: {x: 20.0, y: 15.0, z: 0.0}, \
    delivery_location: {x: 30.0, y: 25.0, z: 0.0}}"
```

## Typy správ

### Správa úlohy (Task)
- `task_id`: Jedinečný identifikátor
- `priority_level`: 1 (Kritická), 2 (Vysoká), 3 (Štandardná)
- `task_type`: "medicine", "blood_sample", "transplant", "waste", "supplies"
- `pickup_location` / `delivery_location`: Geometrické body
- `deadline`: Absolútny časový limit

### Správa stavu AGV (AGVStatus)
- `agv_id`: Jedinečný identifikátor AGV
- `status`: "idle", "busy", "charging", "maintenance", "error"
- `battery_level`: Percento batérie (0-100)
- `current_pose`: Aktuálna poloha a orientácia
- `capabilities`: Zoznam schopností (napr. ["refrigerated", "secure"])

## Detaily algoritmu

### Úrovne priority

1. **Úroveň priority 1 (Kritická)**: 10-minútový limit
   - Urgentné lieky
   - Krvné vzorky
   - Transplantáty orgánov
   
2. **Úroveň priority 2 (Vysoká)**: 30-minútový limit
   - Vysokoprioritné zásoby
   - Časovo citlivé materiály
   
3. **Úroveň priority 3 (Štandardná)**: 2-hodinový limit
   - Štandardné zásielky
   - Neurgentné zásoby

### Bodovanie priradenia úlohy

Algoritmus hodnotí dostupné AGV na základe:
- **Vzdialenosť** (40% váha): Vzdialenosť k miestu vyzdvihnutia
- **Úroveň batérie** (30% váha): Preferujú sa AGV s vyššou batériou
- **Aktuálne zaťaženie** (20% váha): Preferujú sa menej zaťažené AGV
- **Schopnosti** (50 bodová penalizácia): Chýbajúce požadované schopnosti

Kritické úlohy (Priority 1) dostávajú multiplikátor skóre 0.7x na prioritu bližších AGV.

## Licencia

MIT License

## Autor

Vladyslav Polishchuk  
Technická univerzita v Košiciach  
Fakulta baníctva, ekológie, riadenia a geotechnológií

## Referencie

Na základe bakalárskej práce: "Návrh novej klasifikácie AGV systémov" (2026)

