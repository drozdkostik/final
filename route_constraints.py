# -*- coding: utf-8 -*-
"""
Система обмежень для генерації маршрутів БпЛА
"""
from typing import List, Tuple, Optional
from models import Point, UAV, ThreatZone


class FuelConstraint:
    """Обмеження на основі витрати палива"""

    def __init__(self, fuel_capacity: float, fuel_consumption_per_km: float, reserve_factor: float = 0.15):
        """
        Ініціалізація паливних обмежень

        Args:
            fuel_capacity: Загальна ємність паливного баку (л)
            fuel_consumption_per_km: Витрата палива на км (л/км)
            reserve_factor: Коефіцієнт резерву (0.15 = 15% резерв)
        """
        self.fuel_capacity = fuel_capacity
        self.consumption_rate = fuel_consumption_per_km
        self.reserve_factor = reserve_factor

    def max_flight_distance(self) -> float:
        """Максимальна дистанція з урахуванням резерву"""
        usable_fuel = self.fuel_capacity * (1 - self.reserve_factor)
        return usable_fuel / self.consumption_rate

    def validate_route(self, route: List[Point]) -> Tuple[bool, float]:
        """
        Перевірка маршруту на відповідність паливним обмеженням

        Returns:
            (is_valid, fuel_needed): Чи валідний маршрут та скільки палива потрібно
        """
        total_distance = sum(
            route[i].distance_to(route[i + 1])
            for i in range(len(route) - 1)
        )
        fuel_needed = total_distance * self.consumption_rate
        max_distance = self.max_flight_distance()

        return total_distance <= max_distance, fuel_needed


class RouteConstraints:
    """Централізована система обмежень маршрутів"""

    def __init__(self, config: dict):
        """
        Ініціалізація системи обмежень

        Args:
            config: Словник конфігурації з параметрами:
                - max_total_distance: Максимальна загальна відстань маршруту
                - max_segment_distance: Максимальна відстань сегмента
                - min_segment_distance: Мінімальна відстань сегмента
                - max_distance_to_target: Максимальна відстань від останнього ОП до цілі
                - max_ops_count: Максимальна кількість ОП
                - threat_penalty_factor: Коефіцієнт штрафу за загрози
                - fuel_capacity: Ємність паливного баку (опціонально)
                - fuel_consumption_per_km: Витрата палива (опціонально)
        """
        # Базові обмеження
        self.max_total_distance = config.get('max_total_distance', float('inf'))
        self.max_segment_distance = config.get('max_segment_distance', 50.0)
        self.min_segment_distance = config.get('min_segment_distance', 1.0)

        # Спеціальні обмеження
        self.max_distance_to_target = config.get('max_distance_to_target', 20.0)
        self.max_ops_count = config.get('max_ops_count', 5)

        # Адаптивні коефіцієнти
        self.threat_penalty_factor = config.get('threat_penalty_factor', 0.1)

        # Паливні обмеження (опціонально)
        self.fuel_constraint = None
        if 'fuel_capacity' in config and 'fuel_consumption_per_km' in config:
            self.fuel_constraint = FuelConstraint(
                fuel_capacity=config['fuel_capacity'],
                fuel_consumption_per_km=config['fuel_consumption_per_km'],
                reserve_factor=config.get('fuel_reserve_factor', 0.15)
            )

    def validate_route(self, route: List[Point], uav: UAV, threats: List[ThreatZone] = None) -> Tuple[bool, str]:
        """
        Комплексна перевірка маршруту на всі обмеження

        Args:
            route: Список точок маршруту
            uav: Об'єкт БпЛА
            threats: Список зон загроз (опціонально)

        Returns:
            (is_valid, error_message): Чи валідний маршрут та опис помилки
        """
        if len(route) < 2:
            return False, "Маршрут повинен містити принаймні 2 точки"

        # 1. Перевірка загальної довжини
        total_dist = self._calculate_total_distance(route)
        if total_dist > self.max_total_distance:
            return False, f"Загальна довжина {total_dist:.1f}км перевищує ліміт {self.max_total_distance:.1f}км"

        # 2. Перевірка сегментів
        for i in range(len(route) - 1):
            segment_dist = route[i].distance_to(route[i + 1])

            # Максимальна відстань сегмента
            effective_max_segment = self._calculate_dynamic_max_range(
                route[i], route[i + 1], uav, threats
            )

            if segment_dist > effective_max_segment:
                return False, f"Сегмент {i + 1} ({segment_dist:.1f}км) перевищує ліміт {effective_max_segment:.1f}км"

            # Мінімальна відстань сегмента
            if segment_dist < self.min_segment_distance:
                return False, f"Сегмент {i + 1} ({segment_dist:.1f}км) менше мінімуму {self.min_segment_distance:.1f}км"

        # 3. Перевірка фінального сегменту до цілі
        if len(route) > 2:
            final_segment = route[-2].distance_to(route[-1])
            if final_segment > self.max_distance_to_target:
                return False, f"Фінальний сегмент {final_segment:.1f}км перевищує ліміт {self.max_distance_to_target:.1f}км"

        # 4. Перевірка кількості ОП
        ops_count = len(route) - 2
        if ops_count > self.max_ops_count:
            return False, f"Кількість ОП {ops_count} перевищує ліміт {self.max_ops_count}"

        # 5. Паливні обмеження
        if self.fuel_constraint:
            fuel_valid, fuel_needed = self.fuel_constraint.validate_route(route)
            if not fuel_valid:
                max_dist = self.fuel_constraint.max_flight_distance()
                return False, f"Маршрут {total_dist:.1f}км перевищує паливний ліміт {max_dist:.1f}км"

        return True, "Маршрут відповідає всім обмеженням"

    def _calculate_total_distance(self, route: List[Point]) -> float:
        """Розрахунок загальної відстані маршруту"""
        return sum(
            route[i].distance_to(route[i + 1])
            for i in range(len(route) - 1)
        )

    def _calculate_dynamic_max_range(self, current_point: Point, next_point: Point,
                                     uav: UAV, threats: List[ThreatZone] = None) -> float:
        """
        Розрахунок динамічного обмеження дальності залежно від загроз

        Args:
            current_point: Поточна точка
            next_point: Наступна точка
            uav: Об'єкт БпЛА
            threats: Список зон загроз

        Returns:
            Ефективна максимальна дальність для сегмента
        """
        base_range = min(self.max_segment_distance, uav.max_range)

        if not threats:
            return base_range

        # Перевіряємо наявність загроз на шляху
        threats_on_path = self._find_threats_on_segment(current_point, next_point, threats)

        for threat in threats_on_path:
            # Зменшуємо дозволену дальність при проходженні через загрозливі зони
            # Припускаємо, що у загрози є атрибут danger_level (1-10)
            danger_level = getattr(threat, 'danger_level', 5)
            threat_penalty = danger_level * self.threat_penalty_factor
            base_range *= (1 - threat_penalty)

        # Мінімум 50% від базової дальності
        return max(base_range * 0.5, base_range)

    def _find_threats_on_segment(self, start: Point, end: Point,
                                 threats: List[ThreatZone]) -> List[ThreatZone]:
        """
        Знаходить загрози, що перетинаються з сегментом маршруту

        Args:
            start: Початкова точка сегмента
            end: Кінцева точка сегмента
            threats: Список зон загроз

        Returns:
            Список загроз на шляху
        """
        threats_on_path = []

        for threat in threats:
            # Спрощений алгоритм: перевіряємо відстань від центру загрози до лінії
            # Більш точний алгоритм би враховував геометрію перетину
            threat_center = threat.position

            # Відстань від точки до лінії
            line_length = start.distance_to(end)
            if line_length == 0:
                continue

            # Проекція точки загрози на лінію сегмента
            t = max(0, min(1, (
                    (threat_center.x - start.x) * (end.x - start.x) +
                    (threat_center.y - start.y) * (end.y - start.y)
            ) / (line_length ** 2)))

            # Найближча точка на лінії
            closest_x = start.x + t * (end.x - start.x)
            closest_y = start.y + t * (end.y - start.y)
            closest_point = Point(closest_x, closest_y)

            # Перевіряємо, чи перетинається
            if threat_center.distance_to(closest_point) <= threat.range_km:
                threats_on_path.append(threat)

        return threats_on_path

    def get_constraint_summary(self) -> str:
        """Повертає текстовий опис активних обмежень"""
        summary = "🔒 АКТИВНІ ОБМЕЖЕННЯ:\n"
        summary += f"   📏 Макс. сегмент: {self.max_segment_distance}км\n"
        summary += f"   📐 Мін. сегмент: {self.min_segment_distance}км\n"
        summary += f"   🎯 Макс. до цілі: {self.max_distance_to_target}км\n"
        summary += f"   🔢 Макс. ОП: {self.max_ops_count}\n"
        summary += f"   ⚠️ Штраф за загрози: {self.threat_penalty_factor * 100}%\n"

        if self.fuel_constraint:
            max_dist = self.fuel_constraint.max_flight_distance()
            summary += f"   ⛽ Макс. дальність (паливо): {max_dist:.1f}км\n"

        if self.max_total_distance != float('inf'):
            summary += f"   📊 Макс. загальна відстань: {self.max_total_distance}км\n"

        return summary