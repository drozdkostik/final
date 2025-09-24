#!/usr/bin/env python3
"""
🎯 Головний файл запуску симулятора маршрутів БпЛА з накопичувальною логікою

Використання:
    python main.py

Автор: Python Expert
"""

from models import Point
from data_loader import DataLoader, quick_load
from probability_calculator import ProbabilityCalculator
from route_generator import RouteGenerator
from visualizer import Visualizer
from analyzer import RouteAnalyzer


def main():
    """Головна функція програми з накопичувальною логікою ОП"""
    print("🚁 СИМУЛЯТОР МАРШРУТІВ БпЛА З НАКОПИЧУВАЛЬНОЮ ЛОГІКОЮ")
    print("=" * 60)

    # Задання початкових параметрів
    start_point = Point(10, 10)  # Початкова точка
    target_point = Point(60, 35)  # Цільова точка

    print(f"📍 Початок: {start_point}")
    print(f"🎯 Ціль: {target_point}")
    print(f"📏 Пряма відстань: {start_point.distance_to(target_point):.1f} км")
    print(f"🔗 Активна накопичувальна логіка ОП (правило 80%)")

    try:
        # Завантаження даних з файлів
        print(f"\n📊 Завантаження даних...")
        loader = DataLoader()

        # Завантажуємо дані окремо
        uavs = loader.load_uav_data()
        threats = loader.load_threat_data()
        operating_points = loader.load_operating_points()

        if not uavs:
            print("❌ БпЛА не завантажені! Перевір файл data/uav_params.xlsx")
            return

        if not operating_points:
            print("❌ ОП не завантажені! Перевір файл data/op_circles.csv")
            return

        # Вибираємо першого БпЛА
        uav_name = list(uavs.keys())[0]
        uav = uavs[uav_name]
        print(f"✅ Використовуємо БпЛА: {uav}")

        # Створення калькулятора ймовірностей з накопичувальною логікою
        print(f"🎲 Ініціалізація калькулятора ймовірностей з накопичувальною логікою...")
        probability_calculator = ProbabilityCalculator(
            uav=uav,
            threats=threats,
            op_recognition_probability=0.99
        )

        # Передаємо ОП для накопичувальної логіки
        probability_calculator.set_operating_points(operating_points)
        print(f"🔗 Калькулятор налаштовано для правила 80%")

        # Створення генератора маршрутів
        print(f"🔄 Ініціалізація генератора маршрутів...")
        generator = RouteGenerator(start_point, target_point)

        # Передаємо дані в генератор
        generator.uav = uav
        generator.operating_points = operating_points
        generator.threat_zones = threats
        generator.probability_calculator = probability_calculator

        # Генерація маршрутів з накопичувальною логікою
        print(f"🚀 Генерація маршрутів з накопичувальною логікою...")
        generator.generate_all_routes(max_ops=10, min_ops=6, max_distance_to_target=10.0)#///////////////////////////////////////////
        if not generator.all_routes:
            print("❌ Жодного валідного маршруту не знайдено!")
            print("💡 Спробуйте:")
            print("   - Збільшити дальність БпЛА")
            print("   - Змінити координати старту/цілі")
            print("   - Зменшити кількість ОП на маршрут")
            return

        # Виведення результатів з накопичувальною логікою
        print(f"\n📊 РЕЗУЛЬТАТИ З НАКОПИЧУВАЛЬНОЮ ЛОГІКОЮ:")
        generator.print_results(top_count=10)

        # Тестування накопичувальної логіки
        print(f"\n🧪 ТЕСТУВАННЯ НАКОПИЧУВАЛЬНОЇ ЛОГІКИ:")
        generator.test_cumulative_logic()

        # Створення візуалізації
        print(f"\n🎨 Створення візуалізації...")
        visualizer = Visualizer(generator)

        # Карта маршрутів
        visualizer.plot_routes(top_routes=5, save_path="routes_map_cumulative.png")

        # Розподіл ймовірностей
        visualizer.plot_probability_distribution(save_path="probability_distribution_cumulative.png")

        # Комплексний звіт
        visualizer.create_report(save_path="full_report_cumulative.png")

        # Детальний аналіз найкращого маршруту
        if generator.all_routes:
            visualizer.plot_route_details(route_index=0, save_path="best_route_details_cumulative.png")

        # Створення аналізатора та експорт в Excel
        print(f"\n📊 Створення детального аналізу...")
        analyzer = RouteAnalyzer(generator)
        analyzer.export_analysis_to_excel("route_analysis_cumulative.xlsx")
        analyzer.print_summary()

        print(f"\n✅ АНАЛІЗ ЗАВЕРШЕНО З НАКОПИЧУВАЛЬНОЮ ЛОГІКОЮ!")
        print(f"📁 Створені файли:")
        print(f"   🗺️ routes_map_cumulative.png")
        print(f"   📊 probability_distribution_cumulative.png")
        print(f"   📋 full_report_cumulative.png")
        print(f"   🔍 best_route_details_cumulative.png")
        print(f"   📈 route_analysis_cumulative.xlsx")

        # Додаткова інформація
        # про найкращий маршрут
        if generator.all_routes:
            best_route = generator.all_routes[0]
            best_prob = generator.route_probabilities[0]
            best_distance = (
                    start_point.distance_to(best_route[0]) +
                    sum(best_route[i].distance_to(best_route[i + 1]) for i in range(len(best_route) - 1)) +
                    best_route[-1].distance_to(target_point)
            )

            print(f"\n🏆 НАЙКРАЩИЙ МАРШРУТ (З НАКОПИЧУВАЛЬНОЮ ЛОГІКОЮ):")
            print(f"   Ймовірність успіху: {best_prob:.6f}")
            print(f"   Загальна відстань: {best_distance:.1f} км")
            print(f"   Кількість ОП: {len(best_route) - 2}")
            print(f"   Маршрут: {' → '.join(str(p) for p in best_route)}")

            # Аналіз накопичувального ефекту
            ops_count = len(best_route) - 2
            if ops_count > 0:
                print(f"   🔗 Використано накопичувальну логіку для {ops_count} ОП")
                print(f"   📉 Ефект правила 80% враховано в розрахунку")
            else:
                print(f"   ➡️ Пряма трасса без накопичувального ефекту")

            # Детальне тестування коефіцієнтів ОП з накопичувальною логікою
            # Детальне тестування нової рекурентної моделі
            print(f"\n🧪 ДЕТАЛЬНЕ ТЕСТУВАННЯ РЕКУРЕНТНОЇ МОДЕЛІ:")
            if generator.all_routes:
                # Тестуємо на найкращому маршруті
                test_route = generator.all_routes[0]
                if len(test_route) > 2:  # Якщо маршрут має ОП
                    print(f"   Тестовий маршрут: {' → '.join(str(p) for p in test_route)}")

                    # Показуємо як працює збирання даних
                    distances, ops_in_route = probability_calculator._collect_leg_distances_and_ops(test_route)
                    print(f"   📏 Відстані сегментів: {[f'{d:.1f}км' for d in distances]}")
                    print(f"   🎯 ОП в маршруті: {len(ops_in_route)}")

                    # Показуємо фінальну ймовірність
                    final_prob = probability_calculator.calculate_route_probability(test_route)
                    print(f"   🎯 Фінальна ймовірність: {final_prob:.6f}")
                else:
                    print(f"   ➡️ Найкращий маршрут - пряма трасса без ОП")

    except Exception as e:
        print(f"❌ Критична помилка: {e}")
        import traceback
        traceback.print_exc()


def demo_with_quick_load():
    """Демонстрація з швидким завантаженням даних та накопичувальною логікою"""
    print("\n" + "=" * 60)
    print("⚡ ДЕМО З ШВИДКИМ ЗАВАНТАЖЕННЯМ ТА НАКОПИЧУВАЛЬНОЮ ЛОГІКОЮ")
    print("=" * 60)

    try:
        # Використовуємо швидке завантаження
        uavs, threats, ops = quick_load()

        print(f"✅ Швидко завантажено:")
        print(f"   🚁 БпЛА: {len(uavs)}")
        print(f"   ⚠️ Загрози: {len(threats)}")
        print(f"   🎯 ОП: {len(ops)}")

        if uavs and ops:
            # Інші координати для демо
            start = Point(20, 30)
            target = Point(45, 50)

            generator = RouteGenerator(start, target)

            # Налаштовуємо генератор з накопичувальною логікою
            uav = list(uavs.values())[0]
            generator.uav = uav
            generator.operating_points = ops
            generator.threat_zones = threats

            # Створюємо калькулятор з накопичувальною логікою
            probability_calculator = ProbabilityCalculator(uav, threats)
            probability_calculator.set_operating_points(ops)
            generator.probability_calculator = probability_calculator

            print(f"🔗 Демо з накопичувальною логікою налаштовано")

            generator.generate_all_routes(max_ops=2)

            if generator.all_routes:
                generator.print_results(top_count=5)
                generator.test_cumulative_logic()

                visualizer = Visualizer(generator)
                visualizer.plot_routes(top_routes=3, save_path="demo_routes_cumulative.png")
                print("✅ Створено demo_routes_cumulative.png з накопичувальною логікою")
            else:
                print("❌ Маршрутів не знайдено в демо")

    except Exception as e:
        print(f"❌ Помилка в демо: {e}")


def validate_data_files():
    """Валідація файлів даних"""
    print("\n" + "=" * 50)
    print("✅ ВАЛІДАЦІЯ ФАЙЛІВ ДАНИХ")
    print("=" * 50)

    loader = DataLoader()
    validation = loader.validate_data()

    print("📋 Результати валідації:")
    for key, value in validation.items():
        if key == 'data_valid':
            status = "✅ ВАЛІДНІ" if value else "❌ НЕВАЛІДНІ"
            print(f"   {key}: {status}")
        else:
            print(f"   {key}: {value}")

    return validation['data_valid']


def run_quick_test():
    """Швидкий тест накопичувальної логіки без візуалізації"""
    print("\n" + "=" * 50)
    print("⚡ ШВИДКИЙ ТЕСТ НАКОПИЧУВАЛЬНОЇ ЛОГІКИ")
    print("=" * 50)

    try:
        uavs, threats, ops = quick_load()

        if not uavs or not ops:
            print("❌ Недостатньо даних для тесту")
            return

        generator = RouteGenerator(Point(0, 0), Point(40, 30))

        # Налаштовуємо генератор з накопичувальною логікою
        uav = list(uavs.values())[0]
        generator.uav = uav
        generator.operating_points = ops
        generator.threat_zones = threats

        # Створюємо калькулятор з накопичувальною логікою
        probability_calculator = ProbabilityCalculator(uav, threats)
        probability_calculator.set_operating_points(ops)
        generator.probability_calculator = probability_calculator

        generator.generate_all_routes(max_ops=2)

        print(f"📊 Результати тесту накопичувальної логіки:")
        print(f"   Знайдено маршрутів: {len(generator.all_routes)}")
        if generator.all_routes:
            best_prob = max(generator.route_probabilities)
            cumulative_routes = len([r for r in generator.all_routes if len(r) > 2])
            print(f"   Найкраща ймовірність: {best_prob:.6f}")
            print(f"   БпЛА дальність: {uav.max_range} км")
            print(f"   ОП доступно: {len(ops)}")
            print(f"   🔗 Маршрутів з накопичувальною логікою: {cumulative_routes}")

        # Швидкий тест накопичувальної логіки
        if len(ops) >= 2:
            generator.test_cumulative_logic()

    except Exception as e:
        print(f"❌ Помилка в тесті: {e}")


def compare_cumulative_vs_standard():
    """Порівняння результатів з накопичувальною логікою та без неї"""
    print("\n" + "=" * 60)
    print("🔄 ПОРІВНЯННЯ: НАКОПИЧУВАЛЬНА ЛОГІКА VS СТАНДАРТНА")
    print("=" * 60)

    try:
        uavs, threats, ops = quick_load()

        if not uavs or not ops:
            print("❌ Недостатньо даних для порівняння")
            return

        start = Point(15, 20)
        target = Point(50, 45)
        uav = list(uavs.values())[0]

        print(f"📊 Порівняння на маршруті {start} → {target}")
        print(f"БпЛА: {uav.name} (дальність: {uav.max_range}км)")

        # 1. Генератор з накопичувальною логікою
        print(f"\n🔗 1. З НАКОПИЧУВАЛЬНОЮ ЛОГІКОЮ:")
        gen_cumulative = RouteGenerator(start, target)
        gen_cumulative.uav = uav
        gen_cumulative.operating_points = ops
        gen_cumulative.threat_zones = threats

        calc_cumulative = ProbabilityCalculator(uav, threats)
        calc_cumulative.set_operating_points(ops)
        gen_cumulative.probability_calculator = calc_cumulative

        gen_cumulative.generate_all_routes(max_ops=2)

        # 2. Генератор без накопичувальної логіки (стандартний)
        print(f"\n➡️ 2. СТАНДАРТНА ЛОГІКА (БЕЗ НАКОПИЧЕННЯ):")
        gen_standard = RouteGenerator(start, target)
        gen_standard.uav = uav
        gen_standard.operating_points = ops
        gen_standard.threat_zones = threats

        calc_standard = ProbabilityCalculator(uav, threats)
        # НЕ викликаємо set_operating_points для стандартної логіки
        gen_standard.probability_calculator = calc_standard

        gen_standard.generate_all_routes(max_ops=2)

        # 3. Порівняння результатів
        print(f"\n📈 ПОРІВНЯННЯ РЕЗУЛЬТАТІВ:")
        print(f"{'Логіка':<20} {'Маршрутів':<10} {'Найкраща P':<12} {'Середня P':<12}")
        print("-" * 54)

        if gen_cumulative.all_routes:
            cum_best = max(gen_cumulative.route_probabilities)
            cum_avg = sum(gen_cumulative.route_probabilities) / len(gen_cumulative.route_probabilities)
        else:
            cum_best = cum_avg = 0.0

        if gen_standard.all_routes:
            std_best = max(gen_standard.route_probabilities)
            std_avg = sum(gen_standard.route_probabilities) / len(gen_standard.route_probabilities)
        else:
            std_best = std_avg = 0.0

        print(f"{'🔗 Накопичувальна':<20} {len(gen_cumulative.all_routes):<10} {cum_best:<12.6f} {cum_avg:<12.6f}")
        print(f"{'➡️ Стандартна':<20} {len(gen_standard.all_routes):<10} {std_best:<12.6f} {std_avg:<12.6f}")

        # Висновки
        if cum_best != std_best:
            diff_percent = ((cum_best - std_best) / std_best * 100) if std_best > 0 else 0
            print(f"\n💡 ВИСНОВОК:")
            if diff_percent < 0:
                print(f"   📉 Накопичувальна логіка знизила найкращу ймовірність на {abs(diff_percent):.1f}%")
                print(f"   🔗 Це очікувано: накопичення невпевненості через ОП")
            else:
                print(f"   📈 Різниці немає або накопичувальна логіка показала кращий результат")
        else:
            print(f"\n💡 ВИСНОВОК: Результати ідентичні (немає маршрутів через ОП)")

    except Exception as e:
        print(f"❌ Помилка в порівнянні: {e}")


if __name__ == "__main__":
    # Спочатку валідуємо файли
    if not validate_data_files():
        print("\n❌ Файли даних невалідні! Перевір:")
        print("   📁 data/uav_params.xlsx")
        print("   📁 data/ppo_import.xlsx")
        print("   📁 data/op_circles.csv")
        print("\n💡 Запусти 'python data_loader.py' для детальної діагностики")
        exit(1)

    # Основний запуск з накопичувальною логікою
    main()

    # Додаткові демо та тести (розкоментуй якщо потрібно)
    # demo_with_quick_load()
    # run_quick_test()
    # compare_cumulative_vs_standard()

    print(f"\n🎉 Програма з накопичувальною логікою завершена!")