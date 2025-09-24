import math
from dataclasses import dataclass


@dataclass
class Point:
    """Точка в 2D координатах (км)"""
    x: float
    y: float

    def distance_to(self, other: 'Point') -> float:
        return math.sqrt((self.x - other.x) ** 2 + (self.y - other.y) ** 2)

    def __str__(self):
        return f"({self.x:.1f}, {self.y:.1f})"


@dataclass
class UAV:
    """Параметри БпЛА"""
    name: str
    max_flight_time: float      # години
    max_range: float           # км
    operational_radius: float   # км
    max_speed: float           # км/год
    min_speed: float           # км/год
    cruise_speed: float        # км/год
    camera_fov: float          # градуси
    ins_error: float           # відсотки
    flight_altitude: float     # метри

    def __str__(self):
        return f"🚁 {self.name}: {self.max_range}км, {self.cruise_speed}км/год"


@dataclass  
class OperatingPoint:
    """Об'єкт прив'язки (ОП)"""
    position: Point
    radius: float              # км

    def contains_point(self, point: Point) -> bool:
        return self.position.distance_to(point) <= self.radius

    def __str__(self):
        return f"OP{self.position}_r{self.radius:.3f}"


@dataclass
class ThreatZone:
    """Зона загрози"""
    name: str
    position: Point
    threat_type: str           # PPO, SAM, MVG, ZRV
    range_km: float
    fire_intensity: float
    pk_100_500: float          # ймовірність ураження 100-500м
    pk_500_1000: float         # ймовірність ураження 500-1000м  
    pk_1000_3000: float        # ймовірність ураження 1000-3000м
    maneuver_range: float
    detection_intensity: float
    search_time: float

    def get_threat_at_distance(self, distance_km: float) -> float:
        """Ймовірність ураження на відстані"""
        distance_m = distance_km * 1000
        
        if distance_m <= 100:
            return self.pk_100_500
        elif distance_m <= 500:
            factor = (distance_m - 100) / 400
            return self.pk_100_500 * (1.0 - factor * 0.2)
        elif distance_m <= 1000:
            return self.pk_500_1000
        elif distance_m <= 3000:
            return self.pk_1000_3000
        else:
            return 0.0

    def __str__(self):
        return f"⚠️ {self.name} ({self.threat_type}) {self.range_km:.1f}км"