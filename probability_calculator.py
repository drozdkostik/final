import math
from typing import List, Optional
from models import Point, UAV, OperatingPoint, ThreatZone


class ProbabilityCalculator:
    """Розрахунок ймовірностей для маршрутизації БпЛА з накопичувальною логікою"""

    def __init__(self, uav: UAV, threats: List[ThreatZone],
                 op_recognition_probability: float = 0.99):
        self.uav = uav
        self.threats = threats
        self.op_recognition_probability = op_recognition_probability
        self.operating_points = []

    def set_operating_points(self, operating_points: List[OperatingPoint]):
        """Встановлює список ОП для роботи з накопичувальною логікою"""
        self.operating_points = operating_points

    def calculate_route_probability(self, route: List[Point]) -> float:
        """
        Загальна ймовірність успіху маршруту з накопичувальною логікою ОП

        Args:
            route: Список точок маршруту

        Returns:
            Ймовірність успішного проходження маршруту (0-1)
        """
        if len(route) < 2:
            return 1.0

        # Використовуємо новий метод з накопичувальною логікою
        if self.operating_points:
            return self.calculate_route_probability_with_op_chain(route)

        # Fallback до старої логіки якщо ОП не встановлені
        total_probability = 1.0
        for i in range(len(route) - 1):
            segment_prob = self.calculate_edge_survival_probability(route[i], route[i + 1])
            total_probability *= segment_prob
        return total_probability

    def calculate_route_probability_with_op_chain(self, route: List[Point], r_target_km: float = 0.1) -> float:
        """
          P(route) = (∏ виживання сегментів) * (∏ вага_ОП_i) * P_states_to_target

        Де:
          вага_ОП_i = recognition_i(=0.98) * P_survive(OP_i)
          P_states_to_target: рекурентна модель станів P_i(j) з ум.ймовірностями:
              P(A_i | j) = min(1, (r_cam + r_op_i) / (ε * sum_{k=j+1..i} L_k))
          ціль: P(target | j) = min(1, (r_cam + r_target_km) / (ε * sum_{k=j+1..n+1} L_k))

        Параметри:
          route: [start, ..., target] з опціональними ОП як проміжні точки (центри ОП)
          r_target_km: радіус цілі (км), дефолт 0.1 (100 м)
        """
        # --- 0) Тривіальний випадок ---
        if len(route) < 2:
            return 1.0

        # --- 1) Добуток виживань по всіх ребрах маршруту ---
        survival_prod = 1.0
        for i in range(len(route) - 1):
            survival_prod *= self.calculate_edge_survival_probability(route[i], route[i + 1])

        # --- 2) Збираємо L-вектор та ОП уздовж маршруту ---
        distances, ops_in_route = self._collect_leg_distances_and_ops(route)
        n = len(ops_in_route)

        # Якщо немає ОП: вихід у ціль напряму
        r_cam = self._calculate_camera_coverage_radius()
        epsilon = max(1e-12, float(self.uav.ins_error) / 100.0)  # INS-похибка у частках

        if n == 0:
            total_L = sum(distances) if distances else route[0].distance_to(route[-1])
            p_target = 1.0 if total_L <= 0.0 else min(1.0, (r_cam + r_target_km) / (epsilon * total_L))
            return max(0.0, min(1.0, survival_prod * p_target))

        # --- 3) Добуток ваг ОП: ∏ (recognition * survival_OP) ---
        recognition = float(self.op_recognition_probability or 0.98)
        op_weight_prod = 1.0
        for op in ops_in_route:
            op_survival = self._calculate_op_zone_survival(op)
            op_weight_prod *= max(0.0, min(1.0, recognition * op_survival))

        # --- 4) Рекурентна модель станів P_i(j) ---
        # Початковий вектор станів: після 0 ОП успішний індекс = 0
        states = [0.0] * (n + 1)
        states[0] = 1.0

        # Допоміжна: суми відстаней для O(1) доступу sum_{j+1..i} L_k
        # distances = [L1, L2, ..., L_{n+1}] довжини n+1
        # Префіксні суми: ps[t] = L1 + ... + L_t, ps[0] = 0
        ps = [0.0]
        acc = 0.0
        for L in distances:
            acc += L
            ps.append(acc)

        def sum_L(a_inclusive: int, b_inclusive: int) -> float:
            """Сума від L_a до L_b включно; індекси 1..n+1 для відповідності формулі."""
            if b_inclusive < a_inclusive:
                return 0.0
            return ps[b_inclusive] - ps[a_inclusive - 1]

        # Ідемо по ОП: i = 1..n
        for i in range(1, n + 1):
            new_states = [0.0] * (n + 1)
            r_op_i = max(0.0, float(ops_in_route[i - 1].radius))

            for j in range(i):  # j = 0..i-1 (останній успішний ОП)
                w = states[j]
                if w <= 0.0:
                    continue

                # Довжина відстані між останнім успішним j та поточним i: sum_{k=j+1..i} L_k
                dist_j_to_i = sum_L(j + 1, i)  # індекси L починаються з 1

                # Умовна ймовірність виходу в зону ОП_i
                if dist_j_to_i <= 0.0:
                    p_success = 1.0
                else:
                    p_success = min(1.0, (r_cam + r_op_i) / (epsilon * dist_j_to_i))

                # Невдача на i-му ОП: залишаємось у j
                new_states[j] += w * (1.0 - p_success)

                # Успіх на i-му ОП: переходимо у стан i (лише геометрична частина!)
                new_states[i] += w * p_success

            states = new_states

        # --- 5) Вихід у зону цілі з кожного кінцевого стану j = 0..n ---
        p_states_to_target = 0.0
        for j, w in enumerate(states):
            if w <= 1e-18:
                continue
            # ∑_{k=j+1..n+1} L_k
            dist_to_target = sum_L(j + 1, n + 1)
            if dist_to_target <= 0.0:
                p_target = 1.0
            else:
                p_target = min(1.0, (r_cam + r_target_km) / (epsilon * dist_to_target))
            p_states_to_target += w * p_target

        p_states_to_target = max(0.0, min(1.0, p_states_to_target))

        # --- 6) Загальна формула ---
        return max(0.0, min(1.0, survival_prod * op_weight_prod * p_states_to_target))

    def _find_op_at_point(self, point: Point, tolerance: float = 0.1) -> Optional[OperatingPoint]:
        """
        Знаходить ОП в заданій точці з допуском

        Args:
            point: Точка для пошуку
            tolerance: Допуск для співставлення (км)

        Returns:
            OperatingPoint або None якщо не знайдено
        """
        for op in self.operating_points:
            if point.distance_to(op.position) <= tolerance:
                return op
        return None

    def _collect_leg_distances_and_ops(self, route: List[Point]) -> tuple:
        """
        Збирає відстані між сегментами та ОП уздовж маршруту

        Args:
            route: Список точок маршруту [start, op1, op2, ..., target]

        Returns:
            tuple: (distances, ops_in_route) де:
                - distances: список відстаней між сусідніми точками
                - ops_in_route: список ОП які входять до маршруту
        """
        distances = []
        ops_in_route = []

        # Розраховуємо відстані між сусідніми точками маршруту
        for i in range(len(route) - 1):
            dist = route[i].distance_to(route[i + 1])
            distances.append(dist)

        # Знаходимо ОП які відповідають проміжним точкам маршруту (без старту та цілі)
        for point in route[1:-1]:  # Пропускаємо старт (route[0]) та ціль (route[-1])
            found_op = self._find_op_at_point(point, tolerance=0.1)
            if found_op:
                ops_in_route.append(found_op)

        return distances, ops_in_route

    def calculate_edge_survival_probability(self, start: Point, end: Point) -> float:
        """Ймовірність проходження сегменту маршруту"""
        survival_probability = 1.0

        for threat in self.threats:
            if self._edge_intersects_threat_zone(start, end, threat):
                hit_probability = self._get_hit_probability_by_distance(start, end, threat)
                survival_probability *= (1.0 - hit_probability)

        return survival_probability

    def calculate_op_weight_coefficient(self, op: OperatingPoint, edge_length: float,
                                        previous_current_flight_prob: float = None) -> float:
        """
        Ваговий коефіцієнт для ОП з урахуванням накопичувальної логіки

        Args:
            op: Об'єкт ОП
            edge_length: Довжина ребра до ОП
            previous_current_flight_prob: Попередня current_flight_prob для накопичення

        Returns:
            Ваговий коефіцієнт ОП (0-1)
        """
        # Три компоненти
        recognition_prob = self.op_recognition_probability
        current_flight_prob = self._calculate_flight_to_op_probability(op, edge_length)
        survival_prob = self._calculate_op_zone_survival(op)

        # ⭐ ПРАВИЛЬНА ЛОГІКА: перевіряємо попередню current_flight_prob
        if previous_current_flight_prob is not None and previous_current_flight_prob < 0.8:
            # Застосовуємо накопичувальну логіку
            final_flight_prob = current_flight_prob * previous_current_flight_prob
            print(
                f"🔗 Накопичувальна ймовірність: попередня current={previous_current_flight_prob:.6f} < 0.8, "
                f"накопичена = {current_flight_prob:.6f} * {previous_current_flight_prob:.6f} = {final_flight_prob:.6f}")
        else:
            final_flight_prob = current_flight_prob
            if previous_current_flight_prob is not None:
                print(f"✅ Звичайний режим: попередня current={previous_current_flight_prob:.6f} >= 0.8")

        return recognition_prob * final_flight_prob * survival_prob

    def _calculate_flight_to_op_probability(self, op: OperatingPoint, edge_length: float) -> float:
        """Ймовірність успішного польоту до ОП"""
        # Радіус покриття камери
        r_cam = self._calculate_camera_coverage_radius()

        # Радіус ОП
        r_op = op.radius

        # Похибка ІНС
        ins_error_km = edge_length * (self.uav.ins_error / 100.0)

        # Формула
        if ins_error_km > 0:
            raw_prob = (r_cam-r_op) / ins_error_km
            return max(0.0, min(1.0, raw_prob))
        else:
            return 1.0

    def _calculate_op_zone_survival(self, op: OperatingPoint) -> float:
        """Ймовірність виживання в зоні ОП"""
        survival_probability = 1.0

        for threat in self.threats:
            distance_to_threat = op.position.distance_to(threat.position)
            effective_range = self._get_effective_threat_range_at_altitude(threat)

            if distance_to_threat <= effective_range:
                hit_probability = threat.get_threat_at_distance(distance_to_threat)
                survival_probability *= (1.0 - hit_probability)

        return survival_probability

    def _calculate_camera_coverage_radius(self) -> float:
        """Радіус покриття камери"""
        altitude_km = self.uav.flight_altitude / 1000.0
        fov_rad = math.radians(self.uav.camera_fov)
        return altitude_km * math.tan(fov_rad / 2)

    def _edge_intersects_threat_zone(self, start: Point, end: Point, threat: ThreatZone) -> bool:
        """Чи перетинає ребро зону загрози"""
        line_distance = self._point_to_line_distance(threat.position, start, end)
        effective_range = self._get_effective_threat_range_at_altitude(threat)
        return line_distance <= effective_range

    def _point_to_line_distance(self, point: Point, line_start: Point, line_end: Point) -> float:
        """Відстань від точки до лінії"""
        A = line_end.y - line_start.y
        B = line_start.x - line_end.x
        C = line_end.x * line_start.y - line_start.x * line_end.y

        line_length = math.sqrt(A * A + B * B)
        if line_length == 0:
            return point.distance_to(line_start)

        return abs(A * point.x + B * point.y + C) / line_length

    def _get_hit_probability_by_distance(self, start: Point, end: Point, threat: ThreatZone) -> float:
        """Ймовірність ураження"""
        closest_distance = self._point_to_line_distance(threat.position, start, end)
        return threat.get_threat_at_distance(closest_distance)

    def _get_effective_threat_range_at_altitude(self, threat: ThreatZone) -> float:
        """Ефективна дальність загрози на висоті"""
        base_range = threat.range_km
        altitude_km = self.uav.flight_altitude / 1000.0

        if threat.threat_type.upper() in ["PPO", "AAA"]:
            altitude_factor = max(0.5, 1.0 - altitude_km * 0.1)
        elif threat.threat_type.upper() in ["SAM", "ZRV"]:
            altitude_factor = min(1.5, 1.0 + altitude_km * 0.05)
        else:
            altitude_factor = 1.0

        return base_range * altitude_factor