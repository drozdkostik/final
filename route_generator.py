# Імпортуємо модуль 'math' для математичних операцій.
import math
# Імпортуємо типи 'List', 'Optional' для анотації типів, що покращує читабельність коду.
from typing import List, Optional, Tuple
# Імпортуємо класи моделей даних з відповідних файлів.
from models import Point, UAV, OperatingPoint, ThreatZone
# Імпортуємо клас для розрахунку ймовірностей.
from probability_calculator import ProbabilityCalculator
# Імпортуємо інструменти для створення комбінацій та перестановок.
from itertools import permutations, combinations


# Оголошуємо клас, що відповідає за генерацію маршрутів.
class RouteGenerator:
    """Генератор маршрутів для БпЛА"""

    # Конструктор класу, який ініціалізує початкову та кінцеву точки.
    def __init__(self, start_point: Point, target_point: Point):
        self.start = start_point  # Початкова точка маршруту.
        self.target = target_point  # Кінцева точка (ціль) маршруту.
        self.operating_points: List[OperatingPoint] = []  # Список для зберігання операційних точок (ОП).
        self.threat_zones: List[ThreatZone] = []  # Список для зберігання зон загроз.
        self.uav: UAV = None  # Об'єкт БпЛА, спочатку не визначений.
        self.probability_calculator: Optional[
            ProbabilityCalculator] = None  # Калькулятор ймовірностей, спочатку не визначений.

        # Списки для зберігання результатів генерації.
        self.all_routes: List[List[Point]] = []  # Список усіх згенерованих маршрутів.
        self.route_probabilities: List[float] = []  # Список ймовірностей для кожного маршруту.


    # Метод для завантаження вхідних даних з файлів.
    def load_data(self):
        """Завантаження даних з файлів"""
        # Імпортуємо завантажувач даних локально, щоб уникнути циклічних залежностей.
        from data_loader import DataLoader

        # Створюємо екземпляр завантажувача.
        loader = DataLoader()

        # Завантажуємо дані про БпЛА.
        uavs = loader.load_uav_data()
        # Якщо БпЛА успішно завантажено.
        if uavs:
            self.uav = list(uavs.values())[0]  # Беремо перший БпЛА зі списку.
            print(f"✅ БпЛА: {self.uav.name}")
        else:
            # Якщо дані про БпЛА відсутні, створюємо тестовий екземпляр з параметрами за замовчуванням.
            self.uav = UAV(
                name="Default-UAV",
                max_flight_time=2.0,
                max_range=250.0,
                operational_radius=200.0,
                max_speed=400.0,
                min_speed=80.0,
                cruise_speed=350.0,
                camera_fov=90.0,
                ins_error=1.0,
                flight_altitude=100.0
            )
        self.probability_calculator = ProbabilityCalculator(
            uav=self.uav,
            threats=self.threat_zones
        )
        # Передаємо координати старту і цілі
        self.probability_calculator.start = self.start
        self.probability_calculator.target = self.target

        self.probability_calculator.set_operating_points(self.operating_points)
        # Завантажуємо дані про операційні точки та зони загроз.
        self.operating_points = loader.load_operating_points()
        self.threat_zones = loader.load_threat_data()

        # Ініціалізуємо калькулятор ймовірностей з завантаженими даними.
        self.probability_calculator = ProbabilityCalculator(
            uav=self.uav,
            threats=self.threat_zones
        )
        # Передаємо калькулятору список ОП для активації накопичувальної логіки.
        self.probability_calculator.set_operating_points(self.operating_points)
        print(f"🔗 Калькулятор налаштовано для накопичувальної логіки ОП")

    # Основний метод для генерації всіх можливих маршрутів.
    def generate_all_routes(self, max_ops: int = 3, min_ops: int = 1,
                            max_distance_to_target: float = 15.0,
                            min_segment_len: Optional[float] = None,
                            max_segment_len: Optional[float] = None,
                            fuel_capacity: Optional[float] = None,
                            fuel_consumption: Optional[float] = None,
                            # Нові обмеження
                            max_routes_per_op_count: Optional[int] = None,
                            min_probability: Optional[float] = None
                            ):
        """Генерація всіх можливих маршрутів з використанням інкрементального підходу (DFS)"""
        if not self.operating_points or not self.uav:
            print("❌ Дані не завантажені!")
            return

        print(f"\n🗺️ Генерація маршрутів від {self.start} до {self.target}")
        print(f"БпЛА дальність: {self.uav.max_range}км, ОП: {len(self.operating_points)}")
        print(f"🔄 Використовується накопичувальна логіка ОП (правило 80%)")
        print(f"📊 Діапазон ОП: {min_ops}-{max_ops}")
        print(f"📍 Останній ОП не далі {max_distance_to_target}км від цілі")

        if min_segment_len is not None:
            print(f"📏 Мін. довжина сегмента: {min_segment_len} км")
        if max_segment_len is not None:
            print(f"📏 Макс. довжина сегмента: {max_segment_len} км")
        if fuel_capacity is not None and fuel_consumption is not None:
            fuel_range = fuel_capacity / fuel_consumption
            print(
                f"⛽ Обмеження по паливу: {fuel_capacity} од. | {fuel_consumption} од/км (дальність: {fuel_range:.1f} км)")
        if max_routes_per_op_count is not None:
            print(f"🔝 Макс. маршрутів на рівень ОП: {max_routes_per_op_count} (раннє завершення)")
        if min_probability is not None:
            print(f"🎯 Мін. ймовірність: {min_probability}")

        self.all_routes.clear()
        self.route_probabilities.clear()

        # Обробка прямого маршруту (0 ОП)
        if min_ops == 0:
            direct_distance = self.start.distance_to(self.target)
            if direct_distance <= self.uav.max_range:
                direct_route = [self.start, self.target]

                is_valid = True
                if fuel_capacity and fuel_consumption:
                    if not self._is_fuel_sufficient(direct_route, fuel_capacity, fuel_consumption):
                        is_valid = False
                if min_segment_len or max_segment_len:
                    if not self._is_segments_length_valid(direct_route, min_segment_len, max_segment_len):
                        is_valid = False

                if is_valid:
                    direct_prob = self._calculate_route_probability(direct_route)
                    if min_probability is None or direct_prob >= min_probability:
                        self.all_routes.append(direct_route)
                        self.route_probabilities.append(direct_prob)
                        print(f"✅ Пряма траса: {direct_distance:.1f}км (P={direct_prob:.6f})")

        # Збираємо всі обмеження в один словник
        constraints = {
            'max_distance_to_target': max_distance_to_target,
            'min_segment_len': min_segment_len,
            'max_segment_len': max_segment_len,
            'fuel_capacity': fuel_capacity,
            'fuel_consumption': fuel_consumption,
            'max_routes_per_op_count': max_routes_per_op_count,
            'min_probability': min_probability
        }

        # Генерація маршрутів з ОП
        start_range = max(1, min_ops) if min_ops > 0 else 1
        for num_ops in range(start_range, min(max_ops + 1, len(self.operating_points) + 1)):
            print(f"\n🔄 Інкрементальна побудова маршрутів через {num_ops} ОП...")

            # Викликаємо новий інкрементальний генератор
            routes_and_probs_this_level = self._generate_routes_incrementally(num_ops, constraints)

            print(f"   ✅ Знайдено {len(routes_and_probs_this_level)} валідних маршрутів.")

            # Додаємо результати до загального списку
            for route, prob in routes_and_probs_this_level:
                self.all_routes.append(route)
                self.route_probabilities.append(prob)

        # Фінальне сортування всіх зібраних маршрутів
        if self.all_routes:
            print("\n📊 Сортування фінального списку маршрутів...")
            route_pairs = list(zip(self.all_routes, self.route_probabilities))
            route_pairs.sort(key=lambda x: x[1], reverse=True)
            self.all_routes, self.route_probabilities = zip(*route_pairs)
            self.all_routes = list(self.all_routes)
            self.route_probabilities = list(self.route_probabilities)

        print(f"\n📊 ПІДСУМОК ГЕНЕРАЦІЇ:")
        print(f"   ✅ Всього маршрутів: {len(self.all_routes)}")
        if self.route_probabilities:
            print(f"   🏆 Найкраща ймовірність: {max(self.route_probabilities):.6f}")
        else:
            print("   ❌ Немає маршрутів, що відповідають усім критеріям")

    def _build_routes_recursively(
            self,
            current_path: List[Point],
            available_ops: set,
            target_op_count: int,
            level_results: list,
            constraints: dict
    ):
        """
        Рекурсивне ядро для інкрементальної побудови маршрутів (DFS).
        Будує маршрут по одному "хопу" за раз, застосовуючи обмеження на кожному кроці.
        """
        # Раннє завершення - якщо ми вже зібрали достатньо маршрутів
        if constraints.get('max_routes_per_op_count') and len(level_results) >= constraints['max_routes_per_op_count']:
            return

        # Базовий випадок рекурсії: ми збудували шлях з потрібною кількістю ОП
        if len(current_path) - 1 == target_op_count:
            last_op_point = current_path[-1]

            # Фінальні перевірки для повного маршруту
            if last_op_point.distance_to(self.target) > constraints['max_distance_to_target']:
                return

            final_route = current_path + [self.target]

            # Перевірка останнього сегмента (від останньої ОП до цілі)
            if not self._is_segments_length_valid(final_route[-2:], constraints.get('min_segment_len'),
                                                  constraints.get('max_segment_len')):
                return
            if not self._is_forward_progress(final_route[-2:]):
                return

            # Перевірка загальної відстані та палива для всього маршруту
            if self._calculate_route_distance(final_route) > self.uav.max_range:
                return
            if constraints.get('fuel_capacity') and not self._is_fuel_sufficient(final_route,
                                                                                 constraints['fuel_capacity'],
                                                                                 constraints['fuel_consumption']):
                return

            # Якщо все добре, розраховуємо ймовірність і додаємо
            prob = self._calculate_route_probability(final_route)
            if constraints.get('min_probability') is None or prob >= constraints['min_probability']:
                level_results.append((final_route, prob))
            return

        # Рекурсивний крок: додаємо наступну ОП до маршруту
        last_point_in_path = current_path[-1]

        for op in list(available_ops):
            next_point = op.position

            # Інкрементальні перевірки на кожному кроці
            # 1. Довжина нового сегмента
            segment_distance = last_point_in_path.distance_to(next_point)
            if constraints.get('min_segment_len') and segment_distance < constraints['min_segment_len']:
                continue
            if constraints.get('max_segment_len') and segment_distance > constraints['max_segment_len']:
                continue

            # 2. Прогрес до цілі
            if next_point.distance_to(self.target) >= last_point_in_path.distance_to(self.target):
                continue

            # Якщо всі проміжні перевірки пройдено, заглиблюємося далі
            self._build_routes_recursively(
                current_path + [next_point],
                available_ops - {op},  # Видаляємо використану ОП
                target_op_count,
                level_results,
                constraints
            )

    def _generate_routes_incrementally(self, num_ops: int, constraints: dict) -> List[Tuple[List[Point], float]]:
        """
        Запускає інкрементальну побудову маршрутів для заданої кількості ОП.
        """
        level_results = []
        initial_path = [self.start]
        available_ops = list(self.operating_points)  # ✅ Використовуємо список

        self._build_routes_recursively(
            current_path=initial_path,
            available_ops=available_ops,
            target_op_count=num_ops,
            level_results=level_results,
            constraints=constraints
        )
        return level_results


    def _calculate_route_distance(self, route: List[Point]) -> float:
        """Загальна відстань маршруту (гарантовано включає старт і ціль)."""
        if not route:
            return 0.0

        # Копія, щоб не мутувати оригінал
        points = list(route)
        tol = 0.1  # км, той самий допуск що й у пошуку ОП

        # Якщо перша точка не є стартом — додамо старт на початок
        if self.start and points[0].distance_to(self.start) > tol:
            points.insert(0, self.start)

        # Якщо остання точка не є ціллю — додамо ціль у кінець
        if self.target and points[-1].distance_to(self.target) > tol:
            points.append(self.target)

        if len(points) < 2:
            return 0.0

        # Сума відстаней між сусідніми точками
        return sum(a.distance_to(b) for a, b in zip(points, points[1:]))

    def _build_routes_recursively(
            self,
            current_path: List[Point],
            available_ops: list,  # ✅ Змінено на list
            target_op_count: int,
            level_results: list,
            constraints: dict
    ):
        """
        Рекурсивне ядро для інкрементальної побудови маршрутів (DFS).
        Будує маршрут по одному "хопу" за раз, застосовуючи обмеження на кожному кроці.
        """
        # <<< НОВЕ: Раннє завершення >>>
        # Якщо ми вже зібрали достатньо маршрутів, негайно припиняємо пошук.
        if constraints['max_routes_per_op_count'] and len(level_results) >= constraints['max_routes_per_op_count']:
            return

        # === Базовий випадок рекурсії: ми збудували шлях з потрібною кількістю ОП ===
        if len(current_path) - 1 == target_op_count:
            last_op_point = current_path[-1]

            # Фінальні перевірки для повного маршруту
            if last_op_point.distance_to(self.target) > constraints['max_distance_to_target']:
                return

            final_route = current_path + [self.target]

            # Перевірка останнього сегмента (від останньої ОП до цілі)
            if not self._is_segments_length_valid(final_route[-2:], constraints['min_segment_len'],
                                                  constraints['max_segment_len']):
                return
            if not self._is_forward_progress(final_route[-2:]):
                return

            # Перевірка загальної відстані та палива для всього маршруту
            if self._calculate_route_distance(final_route) > self.uav.max_range:
                return
            if constraints['fuel_capacity'] and not self._is_fuel_sufficient(final_route, constraints['fuel_capacity'],
                                                                             constraints['fuel_consumption']):
                return

            # Якщо все добре, розраховуємо ймовірність і додаємо
            prob = self._calculate_route_probability(final_route)
            if constraints['min_probability'] is None or prob >= constraints['min_probability']:
                level_results.append((final_route, prob))
            return

        # === Рекурсивний крок: додаємо наступну ОП до маршруту ===
        last_point_in_path = current_path[-1]

        for i, op in enumerate(available_ops):  # ✅ Використовуємо enumerate для отримання індексу
            next_point = op.position

            # --- Інкрементальні перевірки на кожному кроці ---
            # 1. Довжина нового сегмента
            segment_distance = last_point_in_path.distance_to(next_point)
            if constraints.get('min_segment_len') and segment_distance < constraints['min_segment_len']:
                continue
            if constraints.get('max_segment_len') and segment_distance > constraints['max_segment_len']:
                continue

            # 2. Прогрес до цілі
            if next_point.distance_to(self.target) >= last_point_in_path.distance_to(self.target):
                continue

            # Якщо всі проміжні перевірки пройдено, заглиблюємося далі
            # ✅ Створюємо новий список без поточної ОП
            remaining_ops = available_ops[:i] + available_ops[i + 1:]

            self._build_routes_recursively(
                current_path + [next_point],
                remaining_ops,  # ✅ Передаємо список без використаної ОП
                target_op_count,
                level_results,
                constraints
            )

    def _is_fuel_sufficient(self, route: List[Point], fuel_capacity: float, consumption_rate: float) -> bool:
        """Перевіряє, чи вистачить палива для проходження всього маршруту."""
        total_distance = self._calculate_route_distance(route)
        required_fuel = total_distance * consumption_rate

        return required_fuel <= fuel_capacity

    # Приватний метод для перевірки довжини сегментів
    def _is_segments_length_valid(self, route: List[Point], min_len: Optional[float], max_len: Optional[float]) -> bool:
        """Перевіряє, чи довжина кожного сегмента маршруту відповідає заданим обмеженням."""
        for i in range(len(route) - 1):
            segment_distance = route[i].distance_to(route[i + 1])

            if min_len is not None and segment_distance < min_len:
                return False  # Сегмент закороткий

            if max_len is not None and segment_distance > max_len:
                return False  # Сегмент задовгий

        return True


    # Приватний метод для розрахунку ймовірності з детальним виведенням інформації.
    def _calculate_route_probability_with_detailed_logging(self, route: List[Point]) -> float:
        """Розрахунок ймовірності маршруту з детальним логуванням накопичувальної логіки"""
        if len(route) <= 2:
            return self._calculate_route_probability(route)

        print(f"\n🧮 Розрахунок маршруту: {' → '.join(str(p) for p in route)}")
        print(f"   📏 Загальна відстань: {self._calculate_route_distance(route):.1f} км")

        ops_in_route = []
        for point in route[1:-1]:
            for op in self.operating_points:
                if point.distance_to(op.position) <= 0.1:
                    ops_in_route.append(op)
                    break
        print(f"   🎯 ОП в маршруті: {len(ops_in_route)}")

        prob = self.probability_calculator.calculate_route_probability(route)
        return prob

    # Приватний метод для розрахунку загальної довжини маршруту.

    # Приватний метод, що перевіряє, чи кожна наступна точка маршруту є ближчою до цілі.
    def _is_forward_progress(self, route: List[Point]) -> bool:
        """Перевірка що маршрут наближає до цілі"""
        # Для коротких маршрутів перевірка не потрібна.
        if len(route) < 3:
            return True

        # Ітеруємо по всіх сегментах.
        for i in range(len(route) - 1):
            # Відстань від поточної точки до цілі.
            current_to_target = route[i].distance_to(self.target)
            # Відстань від наступної точки до цілі.
            next_to_target = route[i + 1].distance_to(self.target)

            # Якщо наступна точка не ближча (або далі), маршрут не є оптимальним.
            if next_to_target >= current_to_target:
                return False

        return True  # Якщо всі точки послідовно наближаються до цілі.

    # Приватний метод-обгортка для виклику калькулятора ймовірностей.
    def _calculate_route_probability(self, route: List[Point]) -> float:
        """Розрахунок ймовірності маршруту"""
        if self.probability_calculator:
            return self.probability_calculator.calculate_route_probability(route)
        return 1.0

    # Метод для отримання заданої кількості найкращих маршрутів.
    def get_best_routes(self, count: int = 10) -> List[List[Point]]:
        """Отримання найкращих маршрутів"""
        return self.all_routes[:count]


    # Метод для отримання детальної інформації про конкретний маршрут за його індексом.
    def get_route_info(self, route_index: int) -> dict:
        """Інформація про маршрут"""
        if 0 <= route_index < len(self.all_routes):
            route = self.all_routes[route_index]
            return {
                'route': route,
                'distance': self._calculate_route_distance(route),
                'probability': self.route_probabilities[route_index],
                'ops_count': len(route) - 2,
                'segments': len(route) - 1
            }
        return {}


    # Метод для виведення результатів генерації у консоль.
    def print_results(self, top_count: int = 5):
        """Виведення результатів"""
        print(f"\n📊 ТОП-{top_count} МАРШРУТІВ:")
        print("=" * 80)

        if not self.all_routes:
            print("Не знайдено жодного маршруту, що відповідає критеріям.")
            return

        for i in range(min(top_count, len(self.all_routes))):
            route = self.all_routes[i]
            prob = self.route_probabilities[i]
            dist = self._calculate_route_distance(route)
            ops_count = len(route) - 2

            print(f"#{i + 1}: Ймовірність={prob:.6f}, Відстань={dist:.1f}км, ОП={ops_count}")
            print(f"    Маршрут: {' → '.join(str(p) for p in route)}")
            print()

    # Метод для демонстрації та тестування роботи накопичувальної логіки.
        def test_cumulative_logic(self):
            """Тестування нової рекурентної моделі на прикладі"""
            # ... (код цього методу залишається без змін)

    # Цей блок виконується, якщо скрипт запускається як основна програма.

# Гарна практика ✅ (Вставити в кінець файлу route_generator.py без відступів)

if __name__ == "__main__":
    """
    Головний блок для демонстрації та тестування роботи генератора.
    Цей код виконається тільки при прямому запуску файлу.
    """
    print("🚀 Запуск демонстрації RouteGenerator...")

    # 1. Ініціалізація
    start_point = Point(0, 0)
    target_point = Point(60, 30)
    generator = RouteGenerator(start_point, target_point)

    # 2. Завантаження даних (імітація, оскільки реальні файли можуть бути відсутні)
    # У вашому випадку load_data() завантажить дані з файлів
    generator.load_data()
    print("-" * 40)

    # 3. Генерація маршрутів з розширеними параметрами для демонстрації
    print("▶️ Запуск генерації маршрутів з обмеженнями...")
    generator.generate_all_routes(
        max_ops=4,
        min_ops=1,
        max_distance_to_target=20.0,
        min_segment_len=5.0,      # Мінімальна довжина сегмента
        max_segment_len=40.0,     # Максимальна довжина сегмента
        fuel_capacity=100.0,      # Бак на 100 одиниць
        fuel_consumption=0.4      # Витрата 0.4 од/км (дальність 250 км)
    )
    print("✅ Генерація завершена.")
    print("-" * 40)

    # 4. Виведення результатів
    generator.print_results(top_count=5)

    # 5. Демонстрація методу get_route_info (якщо є маршрути)
    if generator.all_routes:
        print("\nℹ️  Детальна інформація про найкращий маршрут:")
        info = generator.get_route_info(0)
        for key, value in info.items():
            print(f"   - {key}: {value}")