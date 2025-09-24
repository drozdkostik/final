"""
🔍 Калькулятор ймовірностей з спіральним пошуком ОП
Версія 2.0: Модель з обов'язковим пошуком для корекції навігації ("яскравий стовп").
"""

import math
import random
from typing import List, Optional, Tuple
from models import Point, UAV, OperatingPoint, ThreatZone
from probability_calculator import ProbabilityCalculator


class SpiralSearchCalculator(ProbabilityCalculator):
    """
    ✅ ОНОВЛЕНА ЛОГІКА:
    Калькулятор, що моделює спіральний пошук як обов'язковий етап
    для корекції навігаційної помилки (ІНС) на кожному операційному пункті (ОП).
    """

    # Ця функція не змінилася
    def __init__(self, uav: UAV, threats: List[ThreatZone],
                 op_recognition_probability: float = 0.99,
                 spiral_search_enabled: bool = True,
                 max_search_spirals: int = 6,
                 search_time_penalty: float = 0.95):
        super().__init__(uav, threats, op_recognition_probability)
        self.spiral_search_enabled = spiral_search_enabled
        self.max_search_spirals = max_search_spirals
        self.search_time_penalty = search_time_penalty
        self.camera_radius = self._calculate_camera_coverage_radius()
        self.search_step = self._calculate_spiral_search_step()

    # Ця функція не змінилася
    def _calculate_spiral_search_step(self) -> float:
        return self.camera_radius * 0.95

    def _simulate_arrival_point(self, target_point: Point, cumulative_error_distance: float) -> Point:
        if cumulative_error_distance <= 0:
            return target_point
        uncertainty_radius = cumulative_error_distance * (self.uav.ins_error / 100.0)
        uncertainty_radius = min(uncertainty_radius, 3.0)
        random_angle = random.uniform(0, 2 * math.pi)
        random_offset = random.uniform(0, uncertainty_radius)
        arrival_x = target_point.x + random_offset * math.cos(random_angle)
        arrival_y = target_point.y + random_offset * math.sin(random_angle)
        return Point(arrival_x, arrival_y)

    def _perform_spiral_search(self, arrival_point: Point, op: OperatingPoint) -> dict:
        """
        ✅ НОВИЙ МЕТОД:
        Виконує симуляцію спірального пошуку та повертає його результати.
        """
        distance_to_op = arrival_point.distance_to(op.position)
        max_search_radius = self.camera_radius + self.max_search_spirals * self.search_step

        if distance_to_op > max_search_radius:
            return {'found_prob': 0.0, 'search_dist': 0.0, 'search_time': 0.0}

        # Ймовірність знаходження залежить від відстані та якості сенсорів
        geometric_prob = max(0, 1 - (distance_to_op / max_search_radius))
        found_prob = geometric_prob * self.op_recognition_probability

        # Розрахунок додаткових витрат на пошук
        spirals_needed = math.ceil(distance_to_op / self.search_step)
        search_dist = 0.0
        for i in range(int(spirals_needed)):
            radius = self.camera_radius + i * self.search_step
            search_dist += 2 * math.pi * radius

        # Час пошуку (спрощена модель)
        search_time = spirals_needed * 1.5 # 1.5 хвилини на виток

        return {'found_prob': found_prob, 'search_dist': search_dist, 'search_time': search_time}

    # Ця функція не змінилася (але тепер використовується в новій логіці)
    def _calculate_spiral_survival_probability(self, op: OperatingPoint, spiral_distance: float,
                                               search_time_minutes: float) -> float:
        survival_probability = 1.0
        search_time_hours = search_time_minutes / 60.0
        for threat in self.threats:
            distance_to_threat = op.position.distance_to(threat.position)
            if distance_to_threat <= self._get_effective_threat_range_at_altitude(threat):
                base_hit_prob = threat.get_threat_at_distance(distance_to_threat)
                time_factor = 1.0 + search_time_hours * 2.0
                distance_factor = 1.0 + (spiral_distance / 10.0) * 0.5
                adjusted_hit_prob = min(0.95, base_hit_prob * time_factor * distance_factor)
                survival_probability *= (1.0 - adjusted_hit_prob)
        return survival_probability

    def calculate_route_probability(self, route: List[Point]) -> float:
        """
        Цей метод тепер є обгорткою для simulate_route для сумісності.
        Він запускає повну симуляцію, але повертає тільки ймовірність.
        """
        if not self.spiral_search_enabled:
            return super().calculate_route_probability(route)

        probability, _ = self.simulate_route(route)
        return probability

    def simulate_route(self, route: List[Point]) -> Tuple[float, float]:
        """
        ✅ НОВИЙ ГОЛОВНИЙ МЕТОД:
        Виконує повну симуляцію маршруту та повертає (ймовірність, дистанція).
        """
        if len(route) < 2:
            return (1.0, 0.0)

        final_prob = 1.0
        cumulative_error_distance = 0.0
        current_uav_pos = route[0]
        total_distance = 0.0

        for i in range(len(route) - 1):
            target_point_ideal = route[i + 1]

            segment_dist = current_uav_pos.distance_to(target_point_ideal)

            survival_on_segment = self.calculate_edge_survival_probability(current_uav_pos, target_point_ideal)
            final_prob *= survival_on_segment

            cumulative_error_distance += segment_dist
            arrival_point = self._simulate_arrival_point(target_point_ideal, cumulative_error_distance)
            op_at_target = self._find_op_at_point(target_point_ideal)

            if op_at_target:
                if arrival_point.distance_to(op_at_target.position) <= op_at_target.radius:
                    total_distance += segment_dist
                    current_uav_pos = op_at_target.position
                    cumulative_error_distance = 0.0
                    final_prob *= self.op_recognition_probability
                    continue

                distance_to_op = arrival_point.distance_to(op_at_target.position)
                spirals_needed = 0
                search_dist = 0.0
                temp_radius = self.camera_radius

                while distance_to_op + op_at_target.radius > temp_radius:
                    search_dist += 2 * math.pi * temp_radius
                    temp_radius += self.search_step
                    spirals_needed += 1
                    if spirals_needed > self.max_search_spirals:
                        final_prob = 0.0
                        break

                if final_prob == 0.0: break

                search_time = spirals_needed * 1.5

                # ✅ ВИПРАВЛЕННЯ 1: Враховуємо виживання ПІД ЧАС пошуку
                survival_during_search = self._calculate_spiral_survival_probability(op_at_target, search_dist,
                                                                                     search_time)

                final_prob *= self.op_recognition_probability * survival_during_search
                total_distance += segment_dist + search_dist
                current_uav_pos = op_at_target.position
                cumulative_error_distance = 0.0
            else:
                total_distance += segment_dist
                current_uav_pos = arrival_point

        if total_distance > self.uav.max_range:
            return (0.0, total_distance)

        return max(0.0, min(1.0, final_prob)), total_distance

    # Ця функція не змінилася
    # Гарна практика ✅ (Виправлена версія методу)

    def compare_with_original(self, route: List[Point]) -> dict:
        """
        Порівнює результати симуляції зі спіральним пошуком та без нього,
        коректно отримуючи всі необхідні дані.
        """
        # Зберігаємо поточне налаштування, щоб відновити його в кінці
        spiral_enabled_backup = self.spiral_search_enabled

        # --- 1. Розрахунок зі спіральним пошуком ---
        self.spiral_search_enabled = True
        # ✅ КЛЮЧОВА ЗМІНА: Викликаємо simulate_route, який повертає і ймовірність, і відстань
        spiral_prob, spiral_dist = self.simulate_route(route)

        # --- 2. Розрахунок оригінальним методом (без спіралей) ---
        self.spiral_search_enabled = False
        # Викликаємо метод батьківського класу для отримання "чистої" ймовірності
        original_prob = super().calculate_route_probability(route)
        # Розраховуємо базову відстань як просту суму довжин сегментів
        original_dist = sum(route[i].distance_to(route[i + 1]) for i in range(len(route) - 1))

        # --- 3. Відновлення початкового стану ---
        self.spiral_search_enabled = spiral_enabled_backup

        # Повертаємо словник з коректними даними
        return {
            'original_probability': original_prob,
            'spiral_probability': spiral_prob,
            'original_distance': original_dist,
            'spiral_distance': spiral_dist,
        }

# Цей блок не змінився
def test_spiral_search():
    from data_loader import quick_load
    print("🧪 ТЕСТУВАННЯ СПІРАЛЬНОГО ПОШУКУ (v2.0)")
    print("=" * 50)
    uavs, threats, ops = quick_load()
    if not uavs or not ops:
        print("❌ Недостатньо даних для тестування")
        return
    uav = list(uavs.values())[0]
    uav.ins_error = 3.0 # Ставимо велику помилку у 5% для гарантованого промаху

    spiral_calc = SpiralSearchCalculator(
        uav=uav,
        threats=threats,
        op_recognition_probability=0.95,
        spiral_search_enabled=True,
        max_search_spirals=3

    )
    spiral_calc.set_operating_points(ops)
    test_route = [
        Point(10, 10),
        ops[0].position,
        ops[1].position,
        Point(60, 35)
    ]
    print(f"\n🗺️ Тестовий маршрут: {' → '.join(str(p) for p in test_route)}")
    comparison = spiral_calc.compare_with_original(test_route)
    print(f"\n📊 РЕЗУЛЬТАТИ ПОРІВНЯННЯ:")
    print(f"   Оригінальний: P={comparison['original_probability']:.6f}, Дист={comparison['original_distance']:.2f} км")
    print(f"   Зі спіраллю:  P={comparison['spiral_probability']:.6f}, Дист={comparison['spiral_distance']:.2f} км")

if __name__ == "__main__":
    test_spiral_search()