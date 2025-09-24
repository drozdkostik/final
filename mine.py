#!/usr/bin/env python3  # Задає інтерпретатор для виконання скрипта, вказуючи, що це Python 3.
# -*- coding: utf-8 -*-  # Встановлює кодування UTF-8, щоб коректно відображати кирилицю та інші символи.
"""
🔍 MINE - Модифікований Інтелектуальний Навігатор з Ефективним пошуком # Назва програми та її коротке призначення.

Головний файл для демонстрації спірального пошуку ОП # Пояснення призначення файлу.
Порівняння оригінального методу з новим підходом
"""
import hashlib
import math  # Імпортує модуль `math` для використання математичних функцій (наприклад, для розрахунків відстаней).
from typing import List, Tuple, Optional
import pandas as pd

from models import Point, OperatingPoint  # Імпортує клас `Point` з файлу `models.py` для роботи з координатами.
from data_loader import DataLoader, quick_load  # Імпортує класи для завантаження даних (точок, загроз тощо).
from route_generator import RouteGenerator  # Імпортує батьківський клас, від якого успадковується поточний.
from spiral_search_calculator import SpiralSearchCalculator  # Імпортує клас, що розраховує параметри спірального пошуку.
from probability_calculator import ProbabilityCalculator  # Імпортує клас, що обчислює ймовірність успіху маршруту.
from visualizer import Visualizer  # Імпортує клас для візуалізації даних.
from analyzer import RouteAnalyzer  # Імпортує клас для аналізу маршрутів.
import matplotlib.pyplot as plt  # Імпортує бібліотеку для створення статичних, анімованих та інтерактивних графіків.
import numpy as np  # Імпортує бібліотеку для роботи з числовими масивами.
from matplotlib.patches import Circle, FancyBboxPatch  # Імпортує класи для малювання круглих і прямокутних фігур на графіках.
from matplotlib.animation import FuncAnimation  # Імпортує клас для створення анімацій.
import matplotlib.patches as mpatches  # Імпортує модуль для створення елементів легенди.


class MineRouteGenerator(RouteGenerator):  # Визначення класу `MineRouteGenerator`, який успадковує методи і властивості від `RouteGenerator`.
    """
    Модифікований генератор маршрутів зі спіральним пошуком
    """

    def __init__(self, start_point: Point, target_point: Point,
                 use_spiral_search: bool = True): # Конструктор класу, який приймає початкову та кінцеву точки, а також прапорець для використання спірального пошуку.
        super().__init__(start_point, target_point)  # Виклик конструктора батьківського класу для ініціалізації базових атрибутів.
        self.use_spiral_search = use_spiral_search  # Зберігає прапорець, що вказує, чи потрібно використовувати спіральний пошук.
        self.spiral_calculator = None  # Ініціалізує змінну для об'єкта `SpiralSearchCalculator`, який буде створений пізніше.

        # Результати для порівняння
        self.original_routes = []  # Список для зберігання маршрутів, згенерованих без спірального пошуку.
        self.original_probabilities = []  # Список для збереження ймовірностей успіху для оригінальних маршрутів.
        self.spiral_routes = []  # Список для зберігання маршрутів, згенерованих зі спіральним пошуком.
        self.spiral_results = []  # Список для зберігання словників {'prob': float, 'dist': float}
        self.spiral_probabilities = []  # Список для збереження ймовірностей успіху для спіральних маршрутів.

    def _generate_route_hash(self, route: List[Point]) -> str:
        """Генерація унікального ідентифікатора маршруту"""
        route_string = "->".join([f"({p.x:.1f},{p.y:.1f})" for p in route])
        return hashlib.md5(route_string.encode()).hexdigest()[:8]


    def setup_spiral_calculator(self, op_recognition_prob: float = 0.95):
        """
        ✅ ВИПРАВЛЕННЯ: Додано всі параметри для стабільної ініціалізації.
        """
        if self.uav and self.threat_zones:
            self.spiral_calculator = SpiralSearchCalculator(
                uav=self.uav,
                threats=self.threat_zones,
                op_recognition_probability=op_recognition_prob,
                spiral_search_enabled=True,
                max_search_spirals=6,
                search_time_penalty=0.99
            )
            self.spiral_calculator.set_operating_points(self.operating_points)
            print(f"🔍 Налаштовано спіральний пошук з P_розпізн = {op_recognition_prob}")

    def generate_comparison_routes(self, max_ops: int = 3, min_ops: int = 1,
                                   max_distance_to_target: float = 20.0,
                                   min_segment_len: float = 8,
                                   max_segment_len: float = 20,
                                   fuel_capacity: float = None,
                                   fuel_consumption: float = None,
                                   # Нові параметри
                                   max_routes_per_op_count: Optional[int] = None,
                                   min_probability: Optional[float] = None):
        if not self.operating_points or not self.uav:
            print("⌚ Дані не завантажені!")
            return

        print(f"\n1️⃣ Генерація базових варіантів маршрутів:")
        # Передаємо всі параметри в основний генератор
        self.generate_all_routes(
            max_ops=max_ops,
            min_ops=min_ops,
            max_distance_to_target=max_distance_to_target,
            min_segment_len=min_segment_len,
            max_segment_len=max_segment_len,
            fuel_capacity=fuel_capacity,
            fuel_consumption=fuel_consumption,
            # Нові обмеження
            max_routes_per_op_count=max_routes_per_op_count,
            min_probability=min_probability
        )
        base_routes = self.all_routes.copy()

        # ✅ ВИПРАВЛЕННЯ: Перевірка, чи були згенеровані маршрути.
        if not base_routes:
            print("\n❌ ЖОДНОГО ВАЛІДНОГО МАРШРУТУ НЕ ЗНАЙДЕНО, що відповідає критеріям.")
            print("💡 Спробуйте змінити параметри генерації (min_ops, max_ops, max_distance_to_target).")
            print("   Або перевірте обмеження по паливу та довжині сегментів.")
            print("   Файл Excel не буде створено, оскільки немає даних для аналізу.")
            return

        print(f"   ✅ Згенеровано {len(base_routes)} унікальних маршрутів.")

        print(f"\n2️⃣ Розрахунок ОРИГІНАЛЬНИМ методом:")
        self.original_routes = base_routes
        original_calc = ProbabilityCalculator(self.uav, self.threat_zones)
        original_calc.set_operating_points(self.operating_points)
        self.original_probabilities = [original_calc.calculate_route_probability(r) for r in self.original_routes]
        print(f"   ✅ Розраховано {len(self.original_probabilities)} ймовірностей.")

        print(f"\n3️⃣ Симуляція СПІРАЛЬНИМ методом:")
        if not self.spiral_calculator:
            self.setup_spiral_calculator()

        self.spiral_routes = base_routes
        self.spiral_results = []

        for route in self.spiral_routes:
            prob, dist = self.spiral_calculator.simulate_route(route)
            self.spiral_results.append({'prob': prob, 'dist': dist})

        print(f"   ✅ Просимульовано {len(self.spiral_routes)} маршрутів.")

        sorted_indices = sorted(range(len(self.spiral_results)), key=lambda k: self.spiral_results[k]['prob'],
                                reverse=True)
        self.spiral_routes = [self.spiral_routes[i] for i in sorted_indices]
        self.spiral_results = [self.spiral_results[i] for i in sorted_indices]
        self.spiral_probabilities = [res['prob'] for res in self.spiral_results]

    def _analyze_comparison_results(self): # Приватний метод для аналізу результатів.
        """Аналіз результатів порівняння"""
        print(f"\n📊 АНАЛІЗ ПОРІВНЯННЯ:") # Виводить заголовок.
        print(f"=" * 50)

        if not self.original_probabilities or not self.spiral_probabilities: # Перевірка наявності даних.
            print("❌ Недостатньо даних для порівняння")
            return

        # Статистика по оригінальному методу
        orig_max = max(self.original_probabilities) # Знаходить максимальну ймовірність.
        orig_avg = sum(self.original_probabilities) / len(self.original_probabilities) # Розраховує середню.
        orig_min = min(self.original_probabilities) # Знаходить мінімальну.

        # Статистика по спіральному пошуку
        spiral_max = max(self.spiral_probabilities) # Знаходить максимальну ймовірність для спірального пошуку.
        spiral_avg = sum(self.spiral_probabilities) / len(self.spiral_probabilities) # Розраховує середню.
        spiral_min = min(self.spiral_probabilities) # Знаходить мінімальну.

        # ✅ НОВЕ: Аналіз відстаней
        orig_distances = [sum(route[i].distance_to(route[i + 1]) for i in range(len(route) - 1))
                          for route in self.original_routes] # Розраховує стандартні відстані для оригінальних маршрутів.
        spiral_distances = [self._calculate_route_distance_with_spiral(route)
                            for route in self.spiral_routes] # Розраховує відстані з урахуванням спірального пошуку.

        orig_avg_distance = sum(orig_distances) / len(orig_distances) if orig_distances else 0 # Обчислює середню відстань.
        spiral_avg_distance = sum(spiral_distances) / len(spiral_distances) if spiral_distances else 0 # Обчислює середню спіральну відстань.

        print(f"📈 СТАТИСТИКА ЙМОВІРНОСТЕЙ:") # Виводить статистику ймовірностей.
        print(f"{'Метод':<20} {'Кількість':<10} {'Максимум':<12} {'Середнє':<12} {'Мінімум':<12}")
        print(f"{'-' * 66}")
        print(f"{'Оригінальний':<20} {len(self.original_probabilities):<10} "
              f"{orig_max:<12.6f} {orig_avg:<12.6f} {orig_min:<12.6f}")
        print(f"{'Спіральний':<20} {len(self.spiral_probabilities):<10} "
              f"{spiral_max:<12.6f} {spiral_avg:<12.6f} {spiral_min:<12.6f}")

        print(f"\n📏 СТАТИСТИКА ВІДСТАНЕЙ:") # Виводить статистику відстаней.
        print(f"{'Метод':<20} {'Середня відстань (км)':<25}")
        print(f"{'-' * 45}")
        print(f"{'Оригінальний':<20} {orig_avg_distance:<25.2f}")
        print(f"{'Спіральний':<20} {spiral_avg_distance:<25.2f}")

        distance_increase = (
                    (spiral_avg_distance - orig_avg_distance) / orig_avg_distance * 100) if orig_avg_distance > 0 else 0 # Розраховує відсоток збільшення відстані.

        # Порівняння покращень
        improvement_max = ((spiral_max - orig_max) / orig_max * 100) if orig_max > 0 else 0 # Розраховує відсоток покращення максимальної ймовірності.
        improvement_avg = ((spiral_avg - orig_avg) / orig_avg * 100) if orig_avg > 0 else 0 # Розраховує відсоток покращення середньої ймовірності.

        print(f"\n💡 ВИСНОВКИ:") # Виводить висновки.
        print(f"   🏆 Покращення максимальної ймовірності: {improvement_max:+.2f}%")
        print(f"   📊 Покращення середньої ймовірності: {improvement_avg:+.2f}%")
        print(f"   📏 Збільшення середньої відстані: {distance_increase:+.2f}%")

        if improvement_max > 0: # Умова для позитивного висновку.
            print(f"   ✅ Спіральний пошук покращив результати!")
            if distance_increase > 10: # Додаткова умова, якщо відстань значно зросла.
                print(f"   ⚠️ Але значно збільшив відстань маршрутів")
        elif improvement_max < -5: # Умова для негативного висновку.
            print(f"   ⚠️ Спіральний пошук значно знизив ймовірності (через час пошуку та відстань)")
        else: # Умова для нейтрального висновку.
            print(f"   ➡️ Результати приблизно однакові")

    def plot_spiral_search_routes(self, top_routes: int = 3, save_path: str = "spiral_routes_map.png"):
        """
        ✅ ВИПРАВЛЕНА ВЕРСІЯ: Додано перевірку на довжину траєкторії спіралі.
        """
        if not self.spiral_routes or not self.spiral_calculator:
            print("❌ Немає даних спірального пошуку для візуалізації")
            return

        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(24, 12))

        # --- Знаходимо спільні маршрути ---
        common_routes = self._find_common_routes_for_visualization(top_routes)
        if not common_routes:
            print("❌ Не знайдено спільних маршрутів для порівняння")
            plt.show()
            return

        # --- Ліва карта (Оригінальні маршрути) ---
        ax1.set_title('Оригінальні маршрути', fontsize=14, fontweight='bold')
        self._draw_base_map(ax1)
        self._plot_common_routes_original(ax1, common_routes)

        # --- Права карта (Реалістична траєкторія) ---
        ax2.set_title('Реалістична траєкторія з умовним пошуком', fontsize=14, fontweight='bold')
        self._draw_base_map(ax2)

        colors = ['darkred', 'saddlebrown', 'maroon']
        for i, route_data in enumerate(common_routes):
            route = route_data['route']
            prob = route_data['spiral_prob']
            color = colors[i % len(colors)]

            realistic_path = [route[0]]
            cumulative_distance = 0.0

            for j in range(len(route) - 1):
                start_leg = realistic_path[-1]
                target_op_ideal = route[j + 1]
                segment_distance = start_leg.distance_to(target_op_ideal)
                cumulative_distance += segment_distance

                op_at_target = next(
                    (op for op in self.operating_points if op.position.distance_to(target_op_ideal) < 0.1), None)

                if op_at_target:
                    arrival_point = self.spiral_calculator._simulate_arrival_point(op_at_target.position,
                                                                                   cumulative_distance)

                    if arrival_point.distance_to(op_at_target.position) <= op_at_target.radius:
                        realistic_path.append(op_at_target.position)
                    else:
                        spiral_trajectory, found_point = self._generate_spiral_trajectory(arrival_point, op_at_target)
                        realistic_path.extend(spiral_trajectory)

                        # ✅ ВИПРАВЛЕННЯ: Додано перевірку на довжину спіралі
                        if j + 2 < len(route) and len(spiral_trajectory) >= 2:
                            next_target = route[j + 2]
                            turn_trajectory = self._generate_smooth_turn_trajectory(spiral_trajectory[-2], found_point,
                                                                                    next_target)
                            realistic_path.extend(turn_trajectory)

                    cumulative_distance = 0.0
                else:
                    realistic_path.append(target_op_ideal)

            x, y = [p.x for p in realistic_path], [p.y for p in realistic_path]
            ax2.plot(x, y, color=color, linewidth=2.0, alpha=0.9, label=f'Траєкторія #{i + 1} (P={prob:.4f})')

        self._add_integrated_spiral_legend(ax2)
        ax2.legend(loc='upper right')

        fig.tight_layout(pad=3.0)
        plt.savefig(save_path, dpi=300, bbox_inches='tight')
        print(f"💾 Карта порівняння збережена: {save_path}")
        plt.show()

    def _find_common_routes_for_visualization(self, top_count: int) -> List[dict]:
        """Знаходження спільних маршрутів для візуалізації"""
        common_routes = []

        # Створюємо індекс оригінальних маршрутів
        original_index = {}
        for i, route in enumerate(self.original_routes):
            route_key = self._generate_route_hash(route)
            original_index[route_key] = {
                'route': route,
                'probability': self.original_probabilities[i],
                'index': i
            }

        # Шукаємо відповідності у спіральних маршрутах
        for i, spiral_route in enumerate(self.spiral_routes):
            route_key = self._generate_route_hash(spiral_route)

            if route_key in original_index:
                original_data = original_index[route_key]

                common_routes.append({
                    'route': spiral_route,  # Той самий маршрут
                    'original_prob': original_data['probability'],
                    'spiral_prob': self.spiral_probabilities[i],
                    'original_index': original_data['index'],
                    'spiral_index': i
                })

        # Сортуємо за найкращою спіральною ймовірністю і беремо топ
        common_routes.sort(key=lambda x: x['spiral_prob'], reverse=True)

        return common_routes[:top_count]

    def _plot_common_routes_original(self, ax, common_routes):
        """Малювання спільних маршрутів з оригінальними розрахунками"""
        colors = ['blue', 'green', 'purple']

        for i, route_data in enumerate(common_routes):
            route = route_data['route']
            prob = route_data['original_prob']
            color = colors[i % len(colors)]

            x_coords = [p.x for p in route]
            y_coords = [p.y for p in route]

            ax.plot(x_coords, y_coords,
                    color=color, linewidth=3, alpha=0.8,
                    label=f'Оригінальний #{i + 1} (P={prob:.4f})')

            # Нумерація точок
            for j, point in enumerate(route):
                ax.annotate(f'{j}',
                            (point.x, point.y),
                            xytext=(10, 10), textcoords='offset points',
                            fontsize=9, fontweight='bold',
                            bbox=dict(boxstyle='circle', facecolor='yellow', alpha=0.7))

    def _plot_common_routes_spiral(self, ax, common_routes):
        """Малювання спільних маршрутів зі спіральними розрахунками"""
        colors = ['red', 'orange', 'brown']

        for i, route_data in enumerate(common_routes):
            route = route_data['route']
            prob = route_data['spiral_prob']
            color = colors[i % len(colors)]

            x_coords = [p.x for p in route]
            y_coords = [p.y for p in route]

            ax.plot(x_coords, y_coords,
                    color=color, linewidth=3, alpha=0.8,
                    label=f'Спіральний #{i + 1} (P={prob:.4f})')

            # Нумерація точок
            for j, point in enumerate(route):
                ax.annotate(f'{j}',
                            (point.x, point.y),
                            xytext=(10, 10), textcoords='offset points',
                            fontsize=9, fontweight='bold',
                            bbox=dict(boxstyle='circle', facecolor='yellow', alpha=0.7))

    def _plot_integrated_spiral_routes(self, ax, top_routes): # Приватний метод для візуалізації маршрутів з інтегрованими спіралями.
        """Відображення маршрутів з інтегрованими спіралями пошуку"""
        colors = ['red', 'orange', 'brown'] # Кольори для маршрутів.

        for route_idx in range(min(top_routes, len(self.spiral_routes))): # Цикл по найкращих маршрутах.
            route = self.spiral_routes[route_idx]
            prob = self.spiral_probabilities[route_idx]
            color = colors[route_idx % len(colors)]

            # Відображаємо основну структуру маршруту
            self._draw_route_with_integrated_spirals(ax, route, color, route_idx + 1, prob) # Викликає метод для малювання маршруту.

    def _draw_route_with_integrated_spirals(self, ax, route, color, route_num, probability):
        """
        ✅ ОНОВЛЕНА ВЕРСІЯ:
        Малювання маршруту, де спіралі залежать від умови (P(прильоту) < 1 або P(розпізнавання) < 1).
        """
        complete_trajectory = [route[0]]  # Починаємо траєкторію зі стартової точки

        # Проходимо по кожному сегменту маршруту
        for i in range(1, len(route)):
            prev_point = route[i - 1]
            current_point = route[i]

            # Перевіряємо, чи є поточна точка ОП
            is_op = any(op.position.distance_to(current_point) < 0.1 for op in self.operating_points)

            should_draw_spiral = False
            if is_op:
                # Використовуємо наш новий метод-помічник для прийняття рішення
                should_draw_spiral = self._should_visualize_spiral_for_op(route, i)

            if should_draw_spiral:
                # ✅ НОВА ЛОГІКА: Генеруємо спіральний пошук для цього ОП
                op_object = next((op for op in self.operating_points if op.position.distance_to(current_point) < 0.1),
                                 None)
                if op_object:
                    # Генеруємо реалістичну траєкторію пошуку
                    entry_point = self._simulate_random_entry_point(op_object, prev_point)
                    spiral_trajectory = self._generate_spiral_trajectory(entry_point, op_object,
                                                                         self.spiral_calculator.camera_radius,
                                                                         self.spiral_calculator.search_step)

                    # Додаємо шлях до точки входу і саму спіраль
                    complete_trajectory.append(entry_point)
                    complete_trajectory.extend(spiral_trajectory)

            # Додаємо фінальну точку сегмента (ОП або ціль)
            complete_trajectory.append(current_point)

        # Малюємо всю згенеровану траєкторію
        if len(complete_trajectory) > 1:
            traj_x = [p.x for p in complete_trajectory]
            traj_y = [p.y for p in complete_trajectory]
            ax.plot(traj_x, traj_y, color=color, linewidth=2.5, alpha=0.8, linestyle='-')

            # Додаємо стрілки напрямку
            if len(traj_x) >= 10:
                arrow_step = max(1, len(traj_x) // 6)
                for i in range(arrow_step, len(traj_x) - arrow_step, arrow_step):
                    ax.annotate('', xy=(traj_x[i], traj_y[i]),
                                xytext=(traj_x[i - arrow_step], traj_y[i - arrow_step]),
                                arrowprops=dict(arrowstyle='->', color=color, lw=1.5))

        # Легенда з інформацією про маршрут
        ax.plot([], [], color=color, linewidth=3, alpha=0.8,
                label=f'#{route_num} (P={probability:.4f})')
    def _generate_full_route_spiral(self, route, ops_in_route):
        """Генерація повної спіральної траєкторії для всього маршруту"""
        import math
        import random

        full_trajectory = []
        current_point = route[0]  # Початок маршруту

        for i, op in enumerate(ops_in_route):
            # Генеруємо спіраль від поточної точки до ОП
            spiral_to_op = self._generate_spiral_to_target(current_point, op)
            full_trajectory.extend(spiral_to_op)

            # Оновлюємо поточну точку
            current_point = spiral_to_op[-1] if spiral_to_op else op.position

        # Додаємо фінальний сегмент до цілі
        final_target = route[-1]
        if current_point.distance_to(final_target) > 0.1:
            final_segment = self._generate_direct_path(current_point, final_target)
            full_trajectory.extend(final_segment)

        return full_trajectory

    def _generate_spiral_to_target(self, start_point, target_op):
        """Генерація спіралі від стартової точки до ОП"""
        import math
        import random

        trajectory = [start_point]

        # Параметри спіралі
        camera_radius = self.spiral_calculator.camera_radius
        search_step = self.spiral_calculator.search_step

        # ✅ КЛЮЧОВЕ: Спіраль ОДРАЗУ від стартової точки
        spiral_center_x = start_point.x
        spiral_center_y = start_point.y

        # Визначаємо напрямок до ОП
        direction_to_op = math.atan2(target_op.position.y - start_point.y,
                                     target_op.position.x - start_point.x)

        # Спіральні параметри
        current_angle = direction_to_op  # Починаємо в напрямку ОП
        current_radius = 0.1
        angle_step = 0.1  # Дрібний крок для плавної спіралі

        # Спіраль розширюється поступово
        max_iterations = 500  # Обмеження для безпеки
        iterations = 0

        while iterations < max_iterations:
            # Координати поточної точки спіралі
            x = spiral_center_x + current_radius * math.cos(current_angle)
            y = spiral_center_y + current_radius * math.sin(current_angle)

            trajectory.append(Point(x, y))

            # Перевірка покриття ОП
            distance_to_op = math.sqrt((x - target_op.position.x) ** 2 + (y - target_op.position.y) ** 2)

            # ОП знайдено коли камера БпЛА покриває його повністю
            if distance_to_op <= target_op.radius + camera_radius:
                # Генеруємо точку знаходження в зоні ОП
                found_radius = random.uniform(0, min(target_op.radius, camera_radius * 0.2))
                found_angle = random.uniform(0, 2 * math.pi)
                found_x = target_op.position.x + found_radius * math.cos(found_angle)
                found_y = target_op.position.y + found_radius * math.sin(found_angle)
                trajectory.append(Point(found_x, found_y))
                break

            # ✅ Поступове наближення до ОП через спіраль
            # Центр спіралі поволі зміщується в напрямку ОП
            shift_factor = 0.002  # Повільне зміщення
            spiral_center_x += shift_factor * (target_op.position.x - spiral_center_x)
            spiral_center_y += shift_factor * (target_op.position.y - spiral_center_y)

            # Збільшуємо параметри спіралі
            current_angle += angle_step
            current_radius += search_step / 100  # Повільне розширення

            iterations += 1

        return trajectory

    def _mark_spiral_key_points(self, ax, route, ops_in_route, trajectory, route_num):
        """Позначення ключових точок спірального маршруту"""

        # Стартова точка
        start = route[0]
        ax.plot(start.x, start.y, 'o', color='green', markersize=12)
        ax.annotate(f'Старт_{route_num}', (start.x, start.y),
                    xytext=(5, 5), textcoords='offset points',
                    fontsize=9, color='green', fontweight='bold')

        # Знайдені ОП
        for i, op in enumerate(ops_in_route):
            # Знаходимо приблизну точку знаходження ОП в траєкторії
            op_found_point = self._find_op_in_trajectory(trajectory, op)
            if op_found_point:
                ax.plot(op_found_point.x, op_found_point.y, 's', color='orange', markersize=10)
                ax.annotate(f'ОП{i + 1}_знайдено', (op_found_point.x, op_found_point.y),
                            xytext=(5, -15), textcoords='offset points',
                            fontsize=8, color='orange', fontweight='bold')

        # Фінальна точка
        end = route[-1]
        ax.plot(end.x, end.y, '*', color='red', markersize=15)

    def _generate_complete_spiral_search(self, start_point, op, next_point):
        """Генерація повного спірального пошуку від точки входу до виходу"""
        import math
        import random

        trajectory = [start_point]

        # Параметри спіралі
        camera_radius = self.spiral_calculator.camera_radius
        search_step = self.spiral_calculator.search_step

        # ✅ Спіраль починається від точки входу
        spiral_center_x = start_point.x
        spiral_center_y = start_point.y

        # Спіральний пошук до повного покриття зони ОП
        current_angle = 0
        current_radius = 0.1  # Починаємо з центру
        angle_step = 0.15  # Крок кута
        radius_growth = search_step / (2 * math.pi / angle_step)

        # Визначаємо коли зона ОП повністю покрита
        op_coverage_radius = op.radius + camera_radius
        max_search_radius = start_point.distance_to(op.position) + op_coverage_radius

        found_op = False

        while current_radius <= max_search_radius and not found_op:
            # Координати поточної точки спіралі
            x = spiral_center_x + current_radius * math.cos(current_angle)
            y = spiral_center_y + current_radius * math.sin(current_angle)

            trajectory.append(Point(x, y))

            # Перевірка: чи зона ОП повністю покрита камерою БпЛА
            distance_to_op_center = math.sqrt((x - op.position.x) ** 2 + (y - op.position.y) ** 2)

            if distance_to_op_center + camera_radius >= op.radius:
                # ОП повністю покритий! Знаходимо точку ОП
                found_radius = random.uniform(0, min(op.radius, camera_radius * 0.3))
                found_angle = random.uniform(0, 2 * math.pi)
                found_x = op.position.x + found_radius * math.cos(found_angle)
                found_y = op.position.y + found_radius * math.sin(found_angle)

                # Додаємо точку знаходження ОП
                trajectory.append(Point(found_x, found_y))
                found_op = True

                # ✅ Плавний рух до наступної точки маршруту
                if next_point:
                    # Генеруємо плавну траєкторію виходу
                    exit_trajectory = self._generate_smooth_exit(Point(found_x, found_y), next_point)
                    trajectory.extend(exit_trajectory)

            # Збільшуємо параметри спіралі
            current_angle += angle_step
            current_radius += radius_growth

        return trajectory

    def _generate_smooth_exit(self, op_found_point, next_target):
        """Генерація плавної траєкторії від знайденого ОП до наступної цілі"""
        trajectory = []

        # Плавна крива від ОП до наступної точки
        steps = 10
        for i in range(1, steps + 1):
            progress = i / steps
            # Інтерполяція між точками
            x = op_found_point.x + progress * (next_target.x - op_found_point.x)
            y = op_found_point.y + progress * (next_target.y - op_found_point.y)
            trajectory.append(Point(x, y))

        return trajectory

    def _calculate_search_zone_entry(self, approach_point, op): # Метод для розрахунку точки входу в зону пошуку.
        """Розрахунок точки входу в зону пошуку ОП"""
        import random
        import math

        # Визначаємо зону входу на основі невизначеності навігації
        ins_error = self.uav.ins_error / 100.0  # Похибка INS в частках
        approach_distance = approach_point.distance_to(op.position)

        # Радіус невизначеності залежить від відстані та похибки INS
        uncertainty_radius = approach_distance * ins_error
        uncertainty_radius = max(uncertainty_radius, 0.1)  # Мінімум 100м
        uncertainty_radius = min(uncertainty_radius, 3.0)  # Максимум 3км

        # Генеруємо випадкову точку входу в зону невизначеності
        random_angle = random.uniform(0, 2 * math.pi) # Випадковий кут.
        random_distance = random.uniform(0.2, 1.0) * uncertainty_radius # Випадкова відстань від центру невизначеності.

        entry_x = op.position.x + random_distance * math.cos(random_angle) # Розраховує координату X.
        entry_y = op.position.y + random_distance * math.sin(random_angle) # Розраховує координату Y.

        return Point(entry_x, entry_y) # Повертає об'єкт `Point`.

    def _draw_realistic_spiral_for_route(self, ax, op, entry_point, color, op_num):
        """Малювання реалістичної спіралі від точки входу"""

        # ✅ Зона камери навколо ТОЧКИ ВХОДУ (не ОП!)
        camera_circle = Circle(
            (entry_point.x, entry_point.y),  # Центр - точка входу БпЛА
            self.spiral_calculator.camera_radius,
            color='cyan', alpha=0.3, linestyle='-',
            linewidth=2, fill=False
        )
        ax.add_patch(camera_circle)

        # ✅ Спіральні зони пошуку навколо точки входу
        for spiral in range(3):
            radius = self.spiral_calculator.camera_radius + (spiral + 1) * self.spiral_calculator.search_step
            spiral_circle = Circle(
                (entry_point.x, entry_point.y),  # Центр - точка входу БпЛА
                radius,
                color='magenta', alpha=max(0.02, 0.1 - spiral * 0.03),
                linestyle=':', linewidth=1, fill=False
            )
            ax.add_patch(spiral_circle)

        # ✅ Генеруємо та малюємо спіральну траєкторію
        spiral_trajectory = self._generate_spiral_trajectory(
            entry_point, op,
            self.spiral_calculator.camera_radius,
            self.spiral_calculator.search_step
        )

        if len(spiral_trajectory) > 1:
            spiral_x = [p.x for p in spiral_trajectory]
            spiral_y = [p.y for p in spiral_trajectory]

            # Малюємо спіральну траєкторію
            ax.plot(spiral_x, spiral_y, color='red', linewidth=2, alpha=0.9, linestyle='-')

            # Додаємо стрілки напрямку
            if len(spiral_x) >= 6:
                for arrow_i in range(2, len(spiral_x) - 1, max(1, len(spiral_x) // 3)):
                    ax.annotate('', xy=(spiral_x[arrow_i], spiral_y[arrow_i]),
                                xytext=(spiral_x[arrow_i - 2], spiral_y[arrow_i - 2]),
                                arrowprops=dict(arrowstyle='->', color='red', lw=1.5))

        # Позначаємо точки
        ax.plot(entry_point.x, entry_point.y, 'o', color='green', markersize=10)
        ax.annotate(f'БпЛА_вхід_{op_num}', (entry_point.x, entry_point.y),
                    xytext=(5, 5), textcoords='offset points',
                    fontsize=8, color='green', fontweight='bold')

        # Точка знаходження ОП (остання точка спіралі)
        if spiral_trajectory:
            found_point = spiral_trajectory[-1]
            ax.plot(found_point.x, found_point.y, 's', color='orange', markersize=10)
            ax.annotate(f'Знайдено_ОП{op_num}', (found_point.x, found_point.y),
                        xytext=(5, -15), textcoords='offset points',
                        fontsize=8, color='orange', fontweight='bold')
            return found_point

        return op.position
    def _draw_dynamic_camera_zones(self, ax, entry_points, op_positions): # Метод для малювання динамічних зон камери.
        """Малювання динамічних зон камери навколо БпЛА"""
        camera_radius = self.spiral_calculator.camera_radius

        for i, (entry_point, op_pos) in enumerate(zip(entry_points, op_positions)): # Цикл.
            # Зона камери навколо точки входу БпЛА
            camera_circle = Circle(
                (entry_point.x, entry_point.y),
                camera_radius,
                color='cyan', alpha=0.3, linestyle='-',
                linewidth=2, fill=False
            )
            ax.add_patch(camera_circle) # Додає коло.

            # Лінія зв'язку між БпЛА та ОП
            ax.plot([entry_point.x, op_pos.x], [entry_point.y, op_pos.y],
                    color='gray', linewidth=1, alpha=0.5, linestyle='--') # Малює лінію.

            # Позначка центру зони камери
            ax.plot(entry_point.x, entry_point.y, 'x', color='cyan',
                    markersize=8, markeredgewidth=2)
            ax.annotate(f'Камера_{i + 1}', (entry_point.x, entry_point.y),
                        xytext=(-10, 10), textcoords='offset points',
                        fontsize=8, color='cyan', fontweight='bold')

    def _add_integrated_spiral_legend(self, ax): # Метод для створення інтегрованої легенди.
        """Додавання легенди для інтегрованої візуалізації"""
        import matplotlib.patches as mpatches

        patches = [
            mpatches.Patch(color='cyan', alpha=0.4, label='Зона камери БпЛА'),
            mpatches.Patch(color='magenta', alpha=0.15, label='Зони спірального пошуку БпЛА'),
            mpatches.Patch(color='red', alpha=0.6, label='Траєкторія пошуку БпЛА'),
            mpatches.Patch(color='green', alpha=0.8, label='Точки входу БпЛА'),
            mpatches.Patch(color='orange', alpha=0.8, label='Точки знаходження ОП'),
            mpatches.Patch(color='blue', alpha=0.2, label='Зони ОП'),
            mpatches.Patch(color='gray', alpha=0.7, label='Зв\'язок БпЛА-ОП'),
        ] # Створює список об'єктів-патчів для легенди.
        ax.legend(handles=patches, loc='upper right') # Додає легенду на графік.

    def _calculate_route_distance_with_spiral(self, route: List[Point]) -> float:
        """Розрахунок відстані маршруту з урахуванням спірального пошуку"""
        if self.spiral_calculator and hasattr(self.spiral_calculator, 'calculate_route_distance_with_spiral_search'):
            try:
                return self.spiral_calculator.calculate_route_distance_with_spiral_search(route)
            except Exception as e:
                print(f"⚠️ Помилка спірального розрахунку: {e}")
                # Fallback до правильного розрахунку відстані
                base_distance = self._calculate_base_distance_correct(route)
                ops_count = len(route) - 2
                estimated_spiral_distance = base_distance * 0.1 + ops_count * 2.0
                return base_distance + estimated_spiral_distance
        else:
            # Правильний розрахунок базової відстані
            base_distance = self._calculate_base_distance_correct(route)
            ops_count = len(route) - 2

            if ops_count > 0:
                estimated_spiral_distance = base_distance * 0.1 + ops_count * 2.0
                return base_distance + estimated_spiral_distance
            else:
                return base_distance

    def _calculate_base_distance_correct(self, route: List[Point]) -> float:
        """Правильний розрахунок базової відстані маршруту з гарантованим включенням старту і цілі"""
        if not route:
            return 0.0

        # Копія для уникнення мутації
        points = list(route)
        tol = 0.1  # км, допуск для порівняння координат

        # Гарантуємо наявність старту на початку
        if self.start and (not points or points[0].distance_to(self.start) > tol):
            points.insert(0, self.start)

        # Гарантуємо наявність цілі в кінці
        if self.target and (not points or points[-1].distance_to(self.target) > tol):
            points.append(self.target)

        if len(points) < 2:
            return 0.0

        # Сума відстаней між всіма сусідніми точками
        return sum(points[i].distance_to(points[i + 1]) for i in range(len(points) - 1))


    def _draw_base_map(self, ax): # Метод для малювання базової карти.
        """Малювання базової карти на заданій осі"""
        # Загрози
        for threat in self.threat_zones: # Цикл по загрозах.
            circle = Circle(
                (threat.position.x, threat.position.y),
                threat.range_km,
                color='red', alpha=0.2, linestyle='--'
            )
            ax.add_patch(circle) # Додає коло.
            ax.plot(threat.position.x, threat.position.y, 's',
                    color='red', markersize=8, alpha=0.8) # Малює квадрат.
            ax.annotate(threat.name,
                        (threat.position.x, threat.position.y),
                        xytext=(5, 5), textcoords='offset points',
                        fontsize=8, color='red', fontweight='bold') # Додає назву.

        # ОП
        for i, op in enumerate(self.operating_points): # Цикл по ОП.
            circle = Circle(
                (op.position.x, op.position.y),
                op.radius,
                color='blue', alpha=0.3, fill=True
            )
            ax.add_patch(circle)
            ax.plot(op.position.x, op.position.y, 'o',
                    color='blue', markersize=8)
            # ax.annotate(f'ОП{i + 1}',
            #             (op.position.x, op.position.y),
            #             xytext=(5, -15), textcoords='offset points',
            #             fontsize=8, color='blue', fontweight='bold')

        # Старт і ціль
        ax.plot(self.start.x, self.start.y, 'go', markersize=15, label='Старт') # Малює старт.
        ax.plot(self.target.x, self.target.y, 'r*', markersize=18, label='Ціль') # Малює ціль.

        ax.set_xlabel('X (км)', fontsize=12) # Підпис осі X.
        ax.set_ylabel('Y (км)', fontsize=12) # Підпис осі Y.
        ax.grid(True, alpha=0.3) # Сітка.
        ax.set_aspect('equal') # Рівний масштаб осей.
        ax.legend() # Легенда.

    def _plot_routes_on_axis(self, ax, routes, probabilities, method_name, colors): # Метод для малювання маршрутів.
        """Малювання маршрутів на заданій осі"""
        for i, (route, prob) in enumerate(zip(routes, probabilities)): # Цикл по маршрутах.
            color = colors[i % len(colors)]

            x_coords = [p.x for p in route]
            y_coords = [p.y for p in route]

            ax.plot(x_coords, y_coords,
                    color=color, linewidth=3, alpha=0.8,
                    label=f'{method_name} #{i + 1} (P={prob:.4f})') # Малює лінію маршруту.

            # Нумерація точок
            for j, point in enumerate(route): # Цикл по точках.
                ax.annotate(f'{j}',
                            (point.x, point.y),
                            xytext=(10, 10), textcoords='offset points',
                            fontsize=9, fontweight='bold',
                            bbox=dict(boxstyle='circle', facecolor='yellow', alpha=0.7)) # Додає номери точок.

    def _add_spiral_search_zones(self, ax):
        """
        ✅ ОНОВЛЕНА ВЕРСІЯ ВІЗУАЛІЗАЦІЇ:
        Малює спіралі тільки якщо накопичена відстань від останнього ОП значна.
        """
        if not self.spiral_calculator or not self.spiral_routes:
            return

        # Беремо для візуалізації тільки найкращий маршрут, щоб не захаращувати карту
        top_route = self.spiral_routes[0]

        cumulative_distance = 0.0

        # Ітеруємо по кожному сегменту найкращого маршруту
        for i in range(len(top_route) - 1):
            start_point = top_route[i]
            end_point = top_route[i + 1]
            segment_distance = start_point.distance_to(end_point)
            cumulative_distance += segment_distance

            # Перевіряємо, чи є кінцева точка ОП
            op_at_target = next((op for op in self.operating_points if op.position.distance_to(end_point) < 0.1), None)

            if op_at_target:
                # Встановлюємо поріг відстані, після якого малюємо спіраль (наприклад, 5 км)
                DISTANCE_THRESHOLD_FOR_SPIRAL = 5.0

                if cumulative_distance > DISTANCE_THRESHOLD_FOR_SPIRAL:
                    # Малюємо елементи спірального пошуку
                    entry_point = self.spiral_calculator._simulate_arrival_point(op_at_target.position,
                                                                                 cumulative_distance)

                    # Зона камери навколо точки входу
                    camera_circle = Circle((entry_point.x, entry_point.y), self.spiral_calculator.camera_radius,
                                           color='cyan', alpha=0.3, fill=False)
                    ax.add_patch(camera_circle)

                    # Зони пошуку
                    for spiral in range(self.spiral_calculator.max_search_spirals):
                        radius = self.spiral_calculator.camera_radius + (
                                    spiral + 1) * self.spiral_calculator.search_step
                        spiral_circle = Circle((entry_point.x, entry_point.y), radius, color='magenta', alpha=0.05,
                                               linestyle=':', fill=False)
                        ax.add_patch(spiral_circle)

                    ax.plot(entry_point.x, entry_point.y, 'g^', markersize=8,
                            label='Точка входу БпЛА' if i == 1 else "")
                    ax.plot(op_at_target.position.x, op_at_target.position.y, 's', color='orange', markersize=10,
                            label='Точка знаходження ОП' if i == 1 else "")

                # Якщо ОП знайдено, скидаємо накопичену відстань для наступного сегменту
                cumulative_distance = 0.0

        # Додаємо легенду один раз
        self._add_integrated_spiral_legend(ax)

    def _draw_realistic_spiral_search_trajectories(self, ax, op, route_ops_mapping): # Метод для малювання реалістичних траєкторій.
        """Малювання реалістичних траєкторій спірального пошуку"""

        camera_radius = self.spiral_calculator.camera_radius
        search_step = self.spiral_calculator.search_step
        max_spirals = self.spiral_calculator.max_search_spirals

        # Знаходимо всі маршрути, що використовують цей ОП
        op_usage = []
        for route_idx, ops_info in route_ops_mapping.items():
            for info in ops_info:
                if (info['op'].position.x == op.position.x and
                        info['op'].position.y == op.position.y):
                    op_usage.append({
                        'route_idx': route_idx,
                        'approach_from': info['approach_from'],
                        'exit_to': info['exit_to']
                    })
        # Візуалізуємо траєкторію для кожного використання
        colors = ['red', 'darkred', 'crimson']

        for i, usage in enumerate(op_usage):
            color = colors[i % len(colors)]
            approach_point = usage['approach_from']

            # 1. Симулюємо точку входу БпЛА в зону пошуку
            entry_point = self._simulate_random_entry_point(op, approach_point)

            # Малюємо точку входу БпЛА
            ax.plot(entry_point.x, entry_point.y, 'o',
                    color='green', markersize=10, alpha=0.9)
            ax.annotate(f'БпЛА_вхід_{i + 1}',
                        (entry_point.x, entry_point.y),
                        xytext=(5, 5), textcoords='offset points',
                        fontsize=8, color='green', fontweight='bold')

            # 2. Зона камери навколо точки входу БпЛА
            camera_circle = Circle(
                (entry_point.x, entry_point.y),  # Навколо БпЛА!
                camera_radius,
                color='cyan', alpha=0.4, linestyle='-',
                linewidth=2, fill=False
            )
            ax.add_patch(camera_circle)

            # 3. Спіральні зони пошуку навколо БпЛА
            for spiral in range(max_spirals):
                radius = camera_radius + (spiral + 1) * search_step

                # ✅ ВИПРАВЛЕННЯ: Обмежуємо alpha від 0.02 до 0.15
                alpha_value = max(0.02, 0.15 - spiral * 0.03)

                # ✅ ВИПРАВЛЕННЯ: Обмежуємо максимальний радіус
                max_display_radius = 50.0  # км
                if radius > max_display_radius:
                    continue

                spiral_circle = Circle(
                    (entry_point.x, entry_point.y),
                    radius,
                    color='magenta',
                    alpha=alpha_value,  # Гарантовано позитивне значення
                    linestyle=':',
                    linewidth=1,
                    fill=False
                )
                ax.add_patch(spiral_circle)

                # ✅ ДОДАТКОВО: Підпис номера витка спіралі
                label_x = entry_point.x + radius * 0.7
                label_y = entry_point.y + radius * 0.7
                ax.annotate(f'S{spiral + 1}',
                            (label_x, label_y),
                            fontsize=8,
                            color='magenta',
                            alpha=alpha_value)
            # 4. Малюємо траєкторію підльоту до зони пошуку
            ax.plot([approach_point.x, entry_point.x],
                    [approach_point.y, entry_point.y],
                    color=color, linewidth=2, alpha=0.7, linestyle='-')

            # 5. Генеруємо та малюємо спіральну траєкторію пошуку
            spiral_trajectory = self._generate_spiral_trajectory(entry_point, op, camera_radius, search_step)

            if len(spiral_trajectory) > 1:
                spiral_x = [p.x for p in spiral_trajectory]
                spiral_y = [p.y for p in spiral_trajectory]

                # Малюємо спіральну траєкторію
                ax.plot(spiral_x, spiral_y, color='red', linewidth=3, alpha=0.9, linestyle='-')

                # Додаємо стрілки напрямку
                if len(spiral_x) >= 6:
                    for arrow_i in range(2, len(spiral_x) - 1, max(1, len(spiral_x) // 3)):
                        ax.annotate('', xy=(spiral_x[arrow_i], spiral_y[arrow_i]),
                                    xytext=(spiral_x[arrow_i - 2], spiral_y[arrow_i - 2]),
                                    arrowprops=dict(arrowstyle='->', color='red', lw=2))

            # 6. Точка знаходження ОП (остання точка спіралі)
            if spiral_trajectory:
                found_point = spiral_trajectory[-1]
                ax.plot(found_point.x, found_point.y, 's',
                        color='orange', markersize=12, alpha=0.9)
                ax.annotate(f'Знайдено_ОП{i + 1}',
                            (found_point.x, found_point.y),
                            xytext=(5, -15), textcoords='offset points',
                            fontsize=8, color='orange', fontweight='bold')

            # 7. Лінія зв'язку БпЛА -> ОП
            ax.plot([entry_point.x, op.position.x],
                    [entry_point.y, op.position.y],
                    color='gray', linewidth=1, alpha=0.7, linestyle='--')

    def _generate_smooth_turn_trajectory(self, start_point: Point, end_direction_point: Point, next_target: Point) -> \
    List[Point]:
        """Генерує траєкторію плавного повороту."""
        turn_points = []
        # Вектор виходу зі спіралі
        exit_vector_x = end_direction_point.x - start_point.x
        exit_vector_y = end_direction_point.y - start_point.y
        # Вектор до наступної цілі
        target_vector_x = next_target.x - end_direction_point.x
        target_vector_y = next_target.y - end_direction_point.y

        # Розрахунок точок кривої Безьє для плавного переходу
        control_point1_x = end_direction_point.x + exit_vector_x * 0.5
        control_point1_y = end_direction_point.y + exit_vector_y * 0.5
        control_point2_x = end_direction_point.x + target_vector_x * 0.1
        control_point2_y = end_direction_point.y + target_vector_y * 0.1

        for t in [i / 10.0 for i in range(11)]:
            # Формула кубічної кривої Безьє
            x = (1 - t) ** 3 * end_direction_point.x + 3 * (1 - t) ** 2 * t * control_point1_x + 3 * (
                        1 - t) * t ** 2 * control_point2_x + t ** 3 * next_target.x
            y = (1 - t) ** 3 * end_direction_point.y + 3 * (1 - t) ** 2 * t * control_point1_y + 3 * (
                        1 - t) * t ** 2 * control_point2_y + t ** 3 * next_target.y
            turn_points.append(Point(x, y))
        return turn_points

    def _generate_spiral_trajectory(self, entry_point: Point, op: OperatingPoint) -> Tuple[List[Point], Point]:
        """
        ✅ НОВА ВЕРСІЯ: Генерує гладку, геометрично правильну спіраль Архімеда.
        """
        trajectory = []

        # Параметри для гладкої спіралі
        angle = 0.0
        # 'a' контролює відстань між витками. Робимо її рівною кроку пошуку.
        a = self.spiral_calculator.search_step / (2 * math.pi)

        # Кількість точок на один повний оберт
        points_per_rotation = 50

        spirals_count = 0
        max_spirals = self.spiral_calculator.max_search_spirals

        while spirals_count <= max_spirals:
            # Рівняння спіралі Архімеда в полярних координатах: r = a * angle
            radius = a * angle

            # Переводимо в декартові координати з центром в точці входу
            x = entry_point.x + radius * math.cos(angle)
            y = entry_point.y + radius * math.sin(angle)
            current_uav_pos = Point(x, y)
            trajectory.append(current_uav_pos)

            # Перевіряємо умову зупинки
            distance_to_op_center = current_uav_pos.distance_to(op.position)
            if distance_to_op_center + op.radius <= self.spiral_calculator.camera_radius:
                return trajectory, current_uav_pos

            # Збільшуємо кут для наступної точки
            angle += (2 * math.pi) / points_per_rotation

            if angle > (spirals_count + 1) * 2 * math.pi:
                spirals_count += 1

        # Якщо ліміт витків досягнуто, а ОП не знайдено
        trajectory.append(op.position)
        return trajectory, op.position

    def _simulate_random_entry_point(self, op, approach_direction):
        """Симуляція випадкової точки входу в зону пошуку"""
        import random
        import math

        # Визначаємо зону входу (розширена зона навколо ОП)
        search_zone_radius = max(op.radius * 1.5, self.spiral_calculator.camera_radius * 1.2)

        # Генеруємо випадковий кут відхилення від прямого напрямку (±45°)
        direct_angle = math.atan2(op.position.y - approach_direction.y,
                                  op.position.x - approach_direction.x)
        deviation_angle = random.uniform(-math.pi / 4, math.pi / 4)  # ±45°
        entry_angle = direct_angle + deviation_angle

        # Випадкова відстань в зоні пошуку
        entry_distance = random.uniform(search_zone_radius * 0.8, search_zone_radius)

        # Розраховуємо координати точки входу
        entry_x = op.position.x - entry_distance * math.cos(entry_angle)
        entry_y = op.position.y - entry_distance * math.sin(entry_angle)

        return Point(entry_x, entry_y)

    def _simulate_spiral_search_trajectory(self, ax, op, entry_point, color, trajectory_num):
        """Симуляція траєкторії спірального пошуку з випадковим знаходженням ОП"""
        import math
        import numpy as np
        import random

        camera_radius = self.spiral_calculator.camera_radius
        search_step = self.spiral_calculator.search_step
        max_spirals = self.spiral_calculator.max_search_spirals

        # Параметри спіралі
        center_x, center_y = op.position.x, op.position.y

        # Спіральна траєкторія від точки входу
        trajectory_points_x = [entry_point.x]
        trajectory_points_y = [entry_point.y]

        # Початковий радіус та кут від точки входу
        start_radius = entry_point.distance_to(op.position)
        start_angle = math.atan2(entry_point.y - center_y, entry_point.x - center_x)

        # Генеруємо спіральну траєкторію
        num_turns = random.randint(1, max_spirals)  # Випадкова кількість витків
        points_per_turn = 20

        for turn in range(num_turns):
            for point in range(points_per_turn):
                # Поточний кут (зменшується для спіралі всередину)
                angle = start_angle - (turn * 2 * math.pi + point * 2 * math.pi / points_per_turn)

                # Поточний радіус (зменшується зі спіраллю)
                radius = start_radius - turn * search_step - point * search_step / points_per_turn

                if radius <= camera_radius:  # Досягли зони камери
                    # Випадкова точка знаходження ОП в зоні камери або радіусі ОП
                    found_radius = random.uniform(0, min(camera_radius, op.radius))
                    found_angle = random.uniform(0, 2 * math.pi)
                    found_x = center_x + found_radius * math.cos(found_angle)
                    found_y = center_y + found_radius * math.sin(found_angle)

                    trajectory_points_x.append(found_x)
                    trajectory_points_y.append(found_y)
                    break

                # Додаємо точку спіралі
                x = center_x + radius * math.cos(angle)
                y = center_y + radius * math.sin(angle)
                trajectory_points_x.append(x)
                trajectory_points_y.append(y)

            if radius <= camera_radius:
                break

        # Малюємо спіральну траєкторію
        if len(trajectory_points_x) > 1:
            ax.plot(trajectory_points_x, trajectory_points_y,
                    color=color, linewidth=2, alpha=0.8,
                    linestyle='-', marker='.', markersize=2)

            # Додаємо стрілки напрямку
            if len(trajectory_points_x) >= 4:
                mid_idx = len(trajectory_points_x) // 2
                ax.annotate('',
                            xy=(trajectory_points_x[mid_idx], trajectory_points_y[mid_idx]),
                            xytext=(trajectory_points_x[mid_idx - 2], trajectory_points_y[mid_idx - 2]),
                            arrowprops=dict(arrowstyle='->', color=color, lw=2))

        # Повертаємо точку знаходження ОП
        return Point(trajectory_points_x[-1], trajectory_points_y[-1])

    def _simulate_exit_point(self, op, found_point, exit_direction):
        """Симуляція точки виходу з зони пошуку до наступної точки маршруту"""
        import math
        import random

        # Напрямок до наступної точки маршруту
        exit_angle = math.atan2(exit_direction.y - op.position.y,
                                exit_direction.x - op.position.x)

        # Точка виходу на краю зони пошуку в напрямку наступної точки
        search_zone_radius = max(op.radius, self.spiral_calculator.camera_radius)

        # Невеликий випадковий відхил (±15°)
        deviation = random.uniform(-math.pi / 12, math.pi / 12)
        actual_exit_angle = exit_angle + deviation

        exit_x = op.position.x + search_zone_radius * math.cos(actual_exit_angle)
        exit_y = op.position.y + search_zone_radius * math.sin(actual_exit_angle)

        return Point(exit_x, exit_y)

    def _draw_spiral_search_trajectories(self, ax, op, route_ops_mapping):
        """Малювання траєкторій спірального пошуку для конкретного ОП"""
        import math

        # Знаходимо всі маршрути, що використовують цей ОП
        op_usage = []
        for route_idx, ops_info in route_ops_mapping.items():
            for info in ops_info:
                if (info['op'].position.x == op.position.x and
                        info['op'].position.y == op.position.y):
                    op_usage.append({
                        'route_idx': route_idx,
                        'approach_from': info['approach_from']
                    })

        # Візуалізуємо траєкторії для кожного використання
        colors = ['red', 'darkred', 'crimson']

        for i, usage in enumerate(op_usage):
            color = colors[i % len(colors)]
            approach_point = usage['approach_from']

            # 1. Симулюємо точку входу
            entry_point = self._simulate_entry_point_for_viz(op, approach_point)

            # Малюємо точку входу
            ax.plot(entry_point.x, entry_point.y, 'o',
                    color='green', markersize=8, alpha=0.8)
            ax.annotate(f'Вхід_{i + 1}',
                        (entry_point.x, entry_point.y),
                        xytext=(5, 5), textcoords='offset points',
                        fontsize=8, color='green', fontweight='bold')

            # 2. Лінія від точки входу до центру ОП
            ax.plot([entry_point.x, op.position.x],
                    [entry_point.y, op.position.y],
                    color=color, linewidth=2, alpha=0.7, linestyle='-')

            # 3. Малюємо спіральну траєкторію
            self._draw_spiral_trajectory(ax, op, entry_point, color, i + 1)

    def _simulate_entry_point_for_viz(self, op, approach_direction):
        """Симуляція точки входу для візуалізації"""
        # Розрахунок вектора напрямку
        dx = op.position.x - approach_direction.x
        dy = op.position.y - approach_direction.y
        distance = (dx ** 2 + dy ** 2) ** 0.5

        if distance == 0:
            # Випадковий напрямок
            import random
            angle = random.uniform(0, 2 * 3.14159)
            dx = math.cos(angle)
            dy = math.sin(angle)
        else:
            # Нормалізуємо вектор
            dx = dx / distance
            dy = dy / distance

        # Точка входу на краю зони пошуку
        search_zone_radius = max(op.radius, self.spiral_calculator.camera_radius * 1.5)
        entry_x = op.position.x - dx * search_zone_radius
        entry_y = op.position.y - dy * search_zone_radius

        return Point(entry_x, entry_y)

    def _draw_spiral_trajectory(self, ax, op, entry_point, color, trajectory_num):
        """Малювання спіральної траєкторії пошуку"""
        import math
        import numpy as np

        camera_radius = self.spiral_calculator.camera_radius  # Отримує радіус камери БпЛА з об'єкта-калькулятора.
        search_step = self.spiral_calculator.search_step  # Отримує крок збільшення радіуса спіралі.
        max_spirals = self.spiral_calculator.max_search_spirals  # Отримує максимальну кількість витків спіралі.

        # Параметри спіралі
        center_x, center_y = op.position.x, op.position.y  # Встановлює центр спіралі в координатах оперативного пункту (ОП).

        # Малюємо спіральні витки
        spiral_points_x = []  # Ініціалізує порожній список для зберігання X-координат точок спіралі.
        spiral_points_y = []  # Ініціалізує порожній список для зберігання Y-координат точок спіралі.

        for spiral in range(max_spirals):  # Починає цикл для кожного витка спіралі.
            # Радіус поточного витка
            spiral_radius = camera_radius + spiral * search_step  # Розраховує радіус поточного витка, додаючи крок до базового радіуса камери.

            # Генеруємо точки кола
            angles = np.linspace(0, 2 * np.pi,
                                 180)  # Створює масив з 20 рівномірно розподілених кутів від 0 до 2π радіан.

            for angle in angles:  # Цикл для кожної точки на поточному витку.
                x = center_x + spiral_radius * np.cos(angle)  # Розраховує X-координату точки на колі.
                y = center_y + spiral_radius * np.sin(angle)  # Розраховує Y-координату точки на колі.
                spiral_points_x.append(x)  # Додає розраховану X-координату до списку.
                spiral_points_y.append(y)  # Додає розраховану Y-координату до списку.

        # Малюємо спіральну траєкторію
        if spiral_points_x:  # Перевіряє, чи є точки для малювання.
            ax.plot(spiral_points_x, spiral_points_y,  # Малює лінію, що з'єднує всі точки спіралі.
                    color=color, linewidth=1.5, alpha=0.6,
                    linestyle='--', marker='.',
                    markersize=3)  # Встановлює колір, товщину, прозорість, стиль лінії та маркери точок.

        # Додаємо стрілки напрямку
        if len(spiral_points_x) >= 2:  # Перевіряє, чи достатньо точок для малювання стрілки.
            # Стрілка в середині траєкторії
            mid_idx = len(spiral_points_x) // 2  # Знаходить індекс середини списку точок.
            ax.annotate('',  # Створює анотацію (стрілку) без тексту.
                        xy=(spiral_points_x[mid_idx], spiral_points_y[mid_idx]),  # Встановлює кінцеву точку стрілки.
                        xytext=(spiral_points_x[mid_idx - 2], spiral_points_y[mid_idx - 2]),
                        # Встановлює початкову точку стрілки.
                        arrowprops=dict(arrowstyle='->', color=color, lw=1.5))  # Визначає стиль стрілки.

        # Підпис траєкторії
        if spiral_points_x:  # Знову перевіряє, чи є точки.
            label_x = spiral_points_x[
                          -1] + 0.5  # Розраховує X-координату для підпису, трохи відступаючи від останньої точки.
            label_y = spiral_points_y[
                          -1] + 0.5  # Розраховує Y-координату для підпису, трохи відступаючи від останньої точки.
            ax.annotate(f'Спіраль_{trajectory_num}',  # Створює анотацію з текстом.
                        (label_x, label_y),  # Встановлює позицію підпису.
                        fontsize=8, color=color, fontweight='bold')  # Встановлює стиль шрифту.

    # ЗАМІНИТИ ЦЕЙ МЕТОД ПОВНІСТЮ

    def plot_distance_comparison(self, save_path: str = "distance_comparison.png"):
        """
        ✅ ОНОВЛЕНА ВЕРСІЯ: Візуалізація порівняння відстаней,
        що використовує коректні дані з результатів симуляції.
        """
        if not self.original_routes or not self.spiral_results:
            print("❌ Немає даних для порівняння відстаней")
            return

        # Знаходимо спільні маршрути для коректного порівняння (топ-5, як ми налаштували)
        common_routes_info = self._find_common_routes_for_comparison(max_routes=5)

        if not common_routes_info:
            print("❌ Не знайдено спільних маршрутів для порівняння")
            return

        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15, 6))

        # --- Розрахунок відстаней для ТИХ САМИХ маршрутів ---
        orig_distances = []
        spiral_distances = []

        for route_data in common_routes_info:
            route = route_data['route']
            # 1. Оригінальна відстань (проста геометрія)
            orig_dist = sum(route[i].distance_to(route[i + 1]) for i in range(len(route) - 1))
            orig_distances.append(orig_dist)

            # 2. ✅ КОРЕКТНА ВІДСТАНЬ ЗІ СПІРАЛЛЮ з результатів симуляції
            spiral_index = route_data['spiral_index']
            simulated_dist = self.spiral_results[spiral_index]['dist']
            spiral_distances.append(simulated_dist)

        route_numbers = list(range(1, len(common_routes_info) + 1))

        # --- Графік 1: Порівняння відстаней ---
        width = 0.35
        x = np.arange(len(route_numbers))

        ax1.bar(x - width / 2, orig_distances, width, label='Базова відстань', alpha=0.8, color='blue')
        ax1.bar(x + width / 2, spiral_distances, width, label='З спіральним пошуком', alpha=0.8, color='red')

        ax1.set_xlabel('Номер маршруту')
        ax1.set_ylabel('Відстань (км)')
        ax1.set_title('Порівняння відстаней одних і тих же маршрутів')
        ax1.set_xticks(x)
        ax1.set_xticklabels(route_numbers)
        ax1.legend()
        ax1.grid(True, alpha=0.3)

        # --- Графік 2: Додаткова відстань ---
        additional_distances = [s - o for s, o in zip(spiral_distances, orig_distances)]

        ax2.bar(route_numbers, additional_distances, alpha=0.8, color='orange')
        ax2.set_xlabel('Номер маршруту')
        ax2.set_ylabel('Додаткова відстань (км)')
        ax2.set_title('Додаткова відстань від спірального пошуку')
        ax2.grid(True, alpha=0.3)

        for i, v in enumerate(additional_distances):
            ax2.text(i + 1, v + 0.5, f'{v:.1f}', ha='center', va='bottom')

        plt.tight_layout()
        plt.savefig(save_path, dpi=300, bbox_inches='tight')
        print(f"💾 Порівняння відстаней збережено: {save_path}")
        plt.show()

    def _find_common_routes_for_comparison(self, max_routes: int = 10) -> List[dict]:
        """Знаходження спільних маршрутів для коректного порівняння"""
        common_routes = []

        # Створюємо індекс оригінальних маршрутів за хешем
        original_index = {}
        for i, route in enumerate(self.original_routes):
            route_key = self._generate_route_hash(route)
            original_index[route_key] = {
                'route': route,
                'index': i
            }

        # Шукаємо відповідності у спіральних маршрутах
        for i, spiral_route in enumerate(self.spiral_routes):
            route_key = self._generate_route_hash(spiral_route)

            if route_key in original_index:
                common_routes.append({
                    'route': spiral_route,
                    'original_index': original_index[route_key]['index'],
                    'spiral_index': i
                })

                if len(common_routes) >= max_routes:
                    break

        return common_routes


    def create_comparison_visualization(self, save_path: str = "mine_comparison.png"):
        """Створення візуалізації порівняння методів"""
        if not self.original_probabilities or not self.spiral_probabilities:
            print("❌ Немає даних для візуалізації")
            return

        fig, axes = plt.subplots(2, 2, figsize=(15, 10))

        # 1. Порівняння розподілів ймовірностей (✅ ПРАВИЛЬНО)
        axes[0, 0].hist(self.original_probabilities, bins=15, alpha=0.7,
                        color='blue', label='Оригінальний')
        axes[0, 0].hist(self.spiral_probabilities, bins=15, alpha=0.7,
                        color='red', label='Спіральний пошук')
        axes[0, 0].set_xlabel('Ймовірність')
        axes[0, 0].set_ylabel('Кількість маршрутів')
        axes[0, 0].set_title('Розподіл ймовірностей')
        axes[0, 0].legend()
        axes[0, 0].grid(True, alpha=0.3)

        # 2. ✅ ВИПРАВЛЕНО: Порівняння ТИХ САМИХ маршрутів
        common_routes = self._find_common_routes_for_comparison(max_routes=5)

        if common_routes:
            positions = range(1, len(common_routes) + 1)
            original_probs = [self.original_probabilities[route['original_index']] for route in common_routes]
            spiral_probs = [self.spiral_probabilities[route['spiral_index']] for route in common_routes]

            axes[0, 1].bar([p - 0.2 for p in positions], original_probs,
                           width=0.4, color='blue', alpha=0.7, label='Оригінальний')
            axes[0, 1].bar([p + 0.2 for p in positions], spiral_probs,
                           width=0.4, color='red', alpha=0.7, label='Спіральний пошук')
            axes[0, 1].set_xlabel('Рейтинг маршруту')
            axes[0, 1].set_ylabel('Ймовірність')
            axes[0, 1].set_title(f'Порівняння тих самих маршрутів (топ-{len(common_routes)})')
            axes[0, 1].legend()
            axes[0, 1].grid(True, alpha=0.3)
        else:
            axes[0, 1].text(0.5, 0.5, 'Немає спільних\nмаршрутів для\nпорівняння',
                            ha='center', va='center', transform=axes[0, 1].transAxes)

        # 3. ✅ ВИПРАВЛЕНО: Різниця для тих самих маршрутів
        if common_routes:
            original_probs = [self.original_probabilities[route['original_index']] for route in common_routes]
            spiral_probs = [self.spiral_probabilities[route['spiral_index']] for route in common_routes]
            differences = [s - o for s, o in zip(spiral_probs, original_probs)]

            axes[1, 0].plot(differences, 'g-', marker='o', markersize=4)
            axes[1, 0].axhline(y=0, color='red', linestyle='--', alpha=0.7)
            axes[1, 0].set_xlabel('Номер маршруту')
            axes[1, 0].set_ylabel('Різниця ймовірностей')
            axes[1, 0].set_title('Різниця: Спіральний - Оригінальний (ті самі маршрути)')
            axes[1, 0].grid(True, alpha=0.3)
        else:
            axes[1, 0].text(0.5, 0.5, 'Немає спільних\nмаршрутів',
                            ha='center', va='center', transform=axes[1, 0].transAxes)

        # 4. Статистика (✅ ПРАВИЛЬНО)
        orig_max = max(self.original_probabilities)
        orig_avg = sum(self.original_probabilities) / len(self.original_probabilities)
        spiral_max = max(self.spiral_probabilities)
        spiral_avg = sum(self.spiral_probabilities) / len(self.spiral_probabilities)

        stats_text = f"""
    ПОРІВНЯННЯ МЕТОДІВ

    Оригінальний метод:
    - Маршрутів: {len(self.original_probabilities)}
    - Максимум: {orig_max:.6f}
    - Середнє: {orig_avg:.6f}

    Спіральний пошук:
    - Маршрутів: {len(self.spiral_probabilities)}
    - Максимум: {spiral_max:.6f}
    - Середнє: {spiral_avg:.6f}

    Покращення:
    - Максимум: {((spiral_max - orig_max) / orig_max * 100):+.2f}%
    - Середнє: {((spiral_avg - orig_avg) / orig_avg * 100):+.2f}%

    Спільних маршрутів: {len(common_routes) if common_routes else 0}
        """

        axes[1, 1].text(0.05, 0.95, stats_text, transform=axes[1, 1].transAxes,
                        fontsize=10, verticalalignment='top', fontfamily='monospace')
        axes[1, 1].axis('off')

        plt.tight_layout()
        plt.savefig(save_path, dpi=300, bbox_inches='tight')
        print(f"💾 Порівняння збережено: {save_path}")
        plt.show()

    def export_comparison_to_excel(self, filename: str = "mine_comparison.xlsx"):
        """
        Експорт з детальним аналізом, що використовує збережені результати симуляції.
        """
        if not self.original_probabilities or not self.spiral_results:
            print("❌ Немає даних для експорту в Excel. Можливо, не було згенеровано жодного маршруту.")
            return

        try:
            with pd.ExcelWriter(filename, engine='openpyxl') as writer:
                # --- Аркуш 1: Оригінальний метод ---
                orig_data = []
                for i, (route, prob) in enumerate(zip(self.original_routes, self.original_probabilities)):
                    # ✅ ПРАВИЛЬНО: Гарантує включення старту і цілі
                    standard_distance = self._calculate_base_distance_correct(route)
                    route_id = self._generate_route_hash(route)
                    orig_data.append({
                        'Номер': route_id,
                        'Ймовірність': prob,
                        'ОП': len(route) - 2,
                        'Відстань_км': standard_distance,
                        'Тип_розрахунку': 'Стандартний',
                        'Маршрут': ' → '.join(str(p) for p in route)
                    })
                orig_df = pd.DataFrame(orig_data)
                orig_df.to_excel(writer, sheet_name='Оригінальний_метод', index=False)

                # --- Аркуш 2: Спіральний пошук ---
                spiral_data = []
                for i, route in enumerate(self.spiral_routes):
                    result = self.spiral_results[i]  # Отримуємо результат симуляції

                    base_distance = self._calculate_base_distance_correct(route)
                    # ✅ Беремо точну симульовану відстань з результатів!
                    simulated_distance = result['dist']
                    route_id = self._generate_route_hash(route)

                    spiral_data.append({
                        'Номер': route_id,
                        'Ймовірність': result['prob'],
                        'ОП': len(route) - 2,
                        'Базова_відстань_км': base_distance,
                        'Симульована_відстань_км': simulated_distance,  # <-- Використовуємо точне значення
                        'Додаткова_відстань_км': simulated_distance - base_distance,
                        'Збільшення_%': ((
                                                     simulated_distance - base_distance) / base_distance * 100) if base_distance > 0 else 0,
                        'Тип_розрахунку': 'Спіральний',
                        'Маршрут': ' → '.join(str(p) for p in route)
                    })
                spiral_df = pd.DataFrame(spiral_data)
                spiral_df.to_excel(writer, sheet_name='Спіральний_пошук', index=False)

                # --- Додаткові аналітичні аркуші ---
                self._create_synchronized_comparison(writer, orig_df, spiral_df)
                self._create_spiral_impact_analysis(writer, spiral_df)

            print(f"📊 Детальний звіт експортовано в {filename} з коректними даними.")

        except Exception as e:
            print(f"❌ Помилка експорту в Excel: {e}")

    def _generate_route_hash(self, route: List[Point]) -> str:
        """Генерація унікального ідентифікатора маршруту"""
        route_string = "->".join([f"({p.x:.1f},{p.y:.1f})" for p in route])
        return hashlib.md5(route_string.encode()).hexdigest()[:8]

    def _get_stable_route_id(self, route: List[Point]) -> str:
        """
        Генерація стабільного ідентифікатора маршруту

        Args:
            route: Список точок маршруту

        Returns:
            Стабільний ідентифікатор маршруту
        """
        route_hash = self._generate_route_hash(route)
        return f"R{route_hash}"

    def create_detailed_comparison_report(self, save_path: str = "detailed_comparison.png"):
        """Створення детального звіту порівняння з правильними розрахунками"""
        if not self.original_probabilities or not self.spiral_probabilities:
            print("❌ Немає даних для звіту")
            return

        fig, axes = plt.subplots(2, 3, figsize=(18, 12))

        # 1. Порівняння ймовірностей
        axes[0, 0].hist(self.original_probabilities, bins=15, alpha=0.7,
                        color='blue', label='Оригінальний')
        axes[0, 0].hist(self.spiral_probabilities, bins=15, alpha=0.7,
                        color='red', label='Спіральний')
        axes[0, 0].set_title('Розподіл ймовірностей')
        axes[0, 0].legend()
        axes[0, 0].grid(True, alpha=0.3)

        # 2. Порівняння відстаней
        orig_distances = [self._calculate_base_distance_correct(route)
                          for route in self.original_routes]
        spiral_distances = [self._calculate_route_distance_with_spiral(route)
                            for route in self.spiral_routes]

        axes[0, 1].boxplot([orig_distances, spiral_distances],
                           labels=['Оригінальний', 'Спіральний'])
        axes[0, 1].set_title('Розподіл відстаней')
        axes[0, 1].set_ylabel('Відстань (км)')
        axes[0, 1].grid(True, alpha=0.3)

        # 3. Додаткова відстань від спіралей
        additional_distances = [s - o for s, o in zip(spiral_distances, orig_distances[:len(spiral_distances)])]
        axes[0, 2].hist(additional_distances, bins=15, alpha=0.7, color='orange')
        axes[0, 2].set_title('Додаткова відстань від спіралей')
        axes[0, 2].set_xlabel('Додаткова відстань (км)')
        axes[0, 2].grid(True, alpha=0.3)

        # 4. Кореляція ОП vs додаткова відстань
        op_counts = [len(route) - 2 for route in self.spiral_routes]
        axes[1, 0].scatter(op_counts, additional_distances, alpha=0.6, color='green')
        axes[1, 0].set_title('ОП vs Додаткова відстань')
        axes[1, 0].set_xlabel('Кількість ОП')
        axes[1, 0].set_ylabel('Додаткова відстань (км)')
        axes[1, 0].grid(True, alpha=0.3)

        # 5. Ефективність: ймовірність/відстань
        orig_efficiency = [p / d if d > 0 else 0 for p, d in zip(self.original_probabilities, orig_distances)]
        spiral_efficiency = [p / d if d > 0 else 0 for p, d in zip(self.spiral_probabilities, spiral_distances)]

        axes[1, 1].scatter(orig_efficiency, spiral_efficiency, alpha=0.6, color='purple')
        axes[1, 1].plot([0, max(max(orig_efficiency), max(spiral_efficiency))],
                        [0, max(max(orig_efficiency), max(spiral_efficiency))], 'r--', alpha=0.5)
        axes[1, 1].set_title('Ефективність: Спіральний vs Оригінальний')
        axes[1, 1].set_xlabel('Оригінальна ефективність')
        axes[1, 1].set_ylabel('Спіральна ефективність')
        axes[1, 1].grid(True, alpha=0.3)

        # 6. Статистика
        stats_text = self._generate_detailed_stats(orig_distances, spiral_distances, additional_distances)
        axes[1, 2].text(0.05, 0.95, stats_text, transform=axes[1, 2].transAxes,
                        fontsize=9, verticalalignment='top', fontfamily='monospace')
        axes[1, 2].axis('off')
        axes[1, 2].set_title('Детальна статистика')

        plt.tight_layout()
        plt.savefig(save_path, dpi=300, bbox_inches='tight')
        print(f"💾 Детальний звіт збережено: {save_path}")
        plt.show()

    def _generate_detailed_stats(self, orig_distances, spiral_distances, additional_distances):
        """Генерація детальної статистики"""
        return f"""
    ДЕТАЛЬНА СТАТИСТИКА:

    Ймовірності:
      Оригінальні: {np.mean(self.original_probabilities):.4f} ± {np.std(self.original_probabilities):.4f}
      Спіральні:   {np.mean(self.spiral_probabilities):.4f} ± {np.std(self.spiral_probabilities):.4f}

    Відстані (км):
      Оригінальні: {np.mean(orig_distances):.2f} ± {np.std(orig_distances):.2f}
      Спіральні:   {np.mean(spiral_distances):.2f} ± {np.std(spiral_distances):.2f}

    Додаткова відстань:
      Середня:     {np.mean(additional_distances):.2f} км
      Максимальна: {np.max(additional_distances):.2f} км
      Мінімальна:  {np.min(additional_distances):.2f} км

    Збільшення відстані:
      Середнє:     {(np.mean(spiral_distances) / np.mean(orig_distances) - 1) * 100:.1f}%
      Діапазон:    {(np.min(spiral_distances) / np.mean(orig_distances) - 1) * 100:.1f}% - {(np.max(spiral_distances) / np.mean(orig_distances) - 1) * 100:.1f}%
    """

    def _should_visualize_spiral_for_op(self, route: List[Point], op_index_in_route: int) -> bool:
        """
        Перевіряє, чи потрібно візуалізувати спіральний пошук для конкретного ОП.
        Ця логіка повністю повторює умову 'needs_spiral_search' з калькулятора.
        """
        if not self.spiral_calculator:
            return False

        # 1. Перевіряємо ймовірність розпізнавання
        recognition_prob = getattr(self.spiral_calculator, 'op_recognition_probability', 1.0)
        if recognition_prob < 0.8:
            return True  # Якщо розпізнавання не ідеальне, спіраль потрібна завжди

        # 2. Розраховуємо накопичену відстань для P(прильоту)
        # Знаходимо індекс попередньої "точки скидання" помилки (старт або попередній ОП)
        prev_reset_point_index = 0
        for i in range(op_index_in_route - 1, 0, -1):
            # Перевіряємо, чи є точка i - ОП
            point_is_op = any(op.position.distance_to(route[i])  for op in self.operating_points)
            if point_is_op:
                prev_reset_point_index = i
                break

        # Сумуємо відстань від останньої точки скидання до поточного ОП
        cumulative_error_distance = 0.0
        for i in range(prev_reset_point_index, op_index_in_route):
            cumulative_error_distance += route[i].distance_to(route[i + 1])

        # Знаходимо сам об'єкт ОП
        current_op_point = route[op_index_in_route]
        current_op = next((op for op in self.operating_points if op.position.distance_to(current_op_point) < 0.1), None)

        if not current_op:
            return False

        # 3. Розраховуємо P(прильоту)
        flight_prob = self.spiral_calculator._calculate_flight_to_op_probability(current_op, cumulative_error_distance)

        # 4. Повертаємо фінальне рішення
        return flight_prob < 1.0

    def _create_synchronized_comparison(self, writer, orig_df, spiral_df):
        """Створення синхронізованого порівняння маршрутів на основі їх хешу"""
        # Об'єднуємо два DataFrame по колонці 'Номер' (яка є хешем)
        comparison_df = pd.merge(
            orig_df,
            spiral_df,
            on="Номер",
            suffixes=('_оригінал', '_спіраль'),
            how='inner'  # Беремо тільки ті маршрути, що є в обох списках
        )

        # Розраховуємо різницю та зміну у відсотках
        comparison_df['Різниця_ймовірності'] = comparison_df['Ймовірність_спіраль'] - comparison_df[
            'Ймовірність_оригінал']
        comparison_df['Зміна_ймовірності_%'] = (
                    comparison_df['Різниця_ймовірності'] / comparison_df['Ймовірність_оригінал'] * 100).fillna(0)

        # Вибираємо та перейменовуємо потрібні колонки для звіту
        final_df = comparison_df[[
            'Номер', 'ОП_оригінал', 'Ймовірність_оригінал', 'Ймовірність_спіраль',
            'Різниця_ймовірності', 'Зміна_ймовірності_%', 'Відстань_км',
            'Симульована_відстань_км', 'Додаткова_відстань_км', 'Збільшення_%'
        ]].rename(columns={'ОП_оригінал': 'ОП'})

        final_df.to_excel(writer, sheet_name='Синхронізоване_порівняння', index=False)

    def _create_spiral_impact_analysis(self, writer, spiral_df):
        """Створення аналізу впливу спірального пошуку на основі кількості ОП"""
        if spiral_df.empty:
            return

        analysis_data = []
        # Групуємо дані по кількості ОП
        for op_count, group in spiral_df.groupby('ОП'):
            analysis_data.append({
                'Кількість_ОП': op_count,
                'Кількість_маршрутів': len(group),
                'Середня_ймовірність': group['Ймовірність'].mean(),
                'Середня_додаткова_відстань_км': group['Додаткова_відстань_км'].mean(),
                'Середнє_збільшення_відстані_%': group['Збільшення_%'].mean()
            })

        analysis_df = pd.DataFrame(analysis_data)
        analysis_df.to_excel(writer, sheet_name='Аналіз_впливу_спіралі', index=False)

    def _create_spiral_impact_analysis(self, writer, spiral_df):
        """Створення аналізу впливу спірального пошуку на основі кількості ОП"""
        if spiral_df.empty:
            return

        analysis_data = []
        # Групуємо дані по кількості ОП
        for op_count, group in spiral_df.groupby('ОП'):
            analysis_data.append({
                'Кількість_ОП': op_count,
                'Кількість_маршрутів': len(group),
                'Середня_ймовірність': group['Ймовірність'].mean(),
                'Середня_додаткова_відстань_км': group['Додаткова_відстань_км'].mean(),
                'Середнє_збільшення_відстані_%': group['Збільшення_%'].mean()
            })

        analysis_df = pd.DataFrame(analysis_data)
        analysis_df.to_excel(writer, sheet_name='Аналіз_впливу_спіралі', index=False)



def main():
    """Головна функція MINE"""
    print("🔍 MINE - Модифікований Інтелектуальний Навігатор з Ефективним пошуком")
    print("=" * 80)

    # Параметри маршруту\\\\\\\\\\\\\\\\\\\\КОРДИНАТИ СТАРТУ ТА ЦІЛІ\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\
    start_point = Point(10, 10)
    target_point = Point(250, 40)
    #\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\

    print(f"📍 Початок: {start_point}")
    print(f"🎯 Ціль: {target_point}")
    print(f"📏 Пряма відстань: {start_point.distance_to(target_point):.1f} км")

    try:
        # Завантаження даних
        print(f"\n📊 Завантаження даних...")
        loader = DataLoader()

        uavs = loader.load_uav_data()
        threats = loader.load_threat_data()
        operating_points = loader.load_operating_points()

        if not uavs or not operating_points:
            print("❌ Критичні дані не завантажені!")
            return

        # Створення генератора з порівнянням
        generator = MineRouteGenerator(start_point, target_point)
        generator.uav = list(uavs.values())[0]
        generator.operating_points = operating_points
        generator.threat_zones = threats

        print(f"✅ Використовуємо БпЛА: {generator.uav.name}")
        print(f"🎯 ОП доступно: {len(operating_points)}")
        print(f"⚠️ Загроз: {len(threats)}")

        # Налаштування спірального пошуку з зниженою ймовірністю розпізнавання
        generator.setup_spiral_calculator(op_recognition_prob=1)
        # \\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\Налаштування генератора подій\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\
        # Генерація та порівняння маршрутів
        # Генерація та порівняння маршрутів з мінімальними обмеженнями
        generator.generate_comparison_routes(
            max_ops=25,  # Збільшимо діапазон для демонстрації
            min_ops=10,
            max_distance_to_target=15.0,
            min_segment_len=5.0,
            max_segment_len=30.0,
            fuel_capacity=1000.0,
            fuel_consumption=0.5,
            # <<< НОВЕ >>> Приклад використання нових обмежень
            max_routes_per_op_count=1000,  # Брати не більше 100 найкращих маршрутів для кожного рівня ОП
            min_probability=0.01  # Відкидати маршрути з ймовірністю менше 75%
        )
        #\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\\

        # Візуалізація порівняння
        generator.create_comparison_visualization("mine_comparison.png")

        # Детальні карти спірального пошуку
        generator.plot_spiral_search_routes(top_routes=5, save_path="mine_spiral_routes.png")
        generator.plot_distance_comparison("mine_distance_comparison.png")

        # Експорт результатів
        generator.export_comparison_to_excel("mine_comparison.xlsx")

        print(f"\n✅ MINE ЗАВЕРШЕНО УСПІШНО!")
        print(f"📁 Створені файли:")
        print(f"   🗺️ mine_comparison.png - базове порівняння")
        print(f"   🗺️ mine_spiral_routes.png - карти спірального пошуку з траєкторіями")
        print(f"   📊 mine_distance_comparison.png - порівняння відстаней")
        print(f"   📊 mine_comparison.xlsx - детальні результати")

    except Exception as e:
        print(f"❌ Критична помилка MINE: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()