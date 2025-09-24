import pandas as pd  # Імпорт бібліотеки pandas для роботи з даними у табличному форматі
from typing import List, Dict, Any  # Імпорт типів для анотації функцій
from models import Point  # Імпорт класу Point для роботи з координатами
from route_generator import RouteGenerator  # Імпорт класу генератора маршрутів


class RouteAnalyzer:  # Оголошення класу для аналізу маршрутів БпЛА
    """Аналізатор маршрутів БпЛА"""  # Документація класу

    def __init__(self, generator: RouteGenerator):  # Конструктор класу, приймає генератор маршрутів
        self.generator = generator  # Збереження генератора маршрутів як атрибут класу

    def analyze_routes(self) -> Dict[str, Any]:  # Метод комплексного аналізу всіх маршрутів
        """Комплексний аналіз всіх маршрутів"""  # Документація методу
        if not self.generator.all_routes:  # Перевірка чи є маршрути для аналізу
            return {"error": "Немає маршрутів для аналізу"}  # Повернення помилки якщо маршрутів немає

        routes = self.generator.all_routes  # Отримання всіх згенерованих маршрутів
        probs = self.generator.route_probabilities  # Отримання ймовірностей для всіх маршрутів

        # Основна статистика  # Коментар про розрахунок основної статистики
        distances = [self._calculate_distance(route) for route in routes]  # Обчислення відстані для кожного маршруту
        ops_counts = [len(route) - 2 for route in routes]  # мінус старт і ціль  # Підрахунок кількості ОП для кожного маршруту

        analysis = {  # Створення словника з результатами аналізу
            "total_routes": len(routes),  # Загальна кількість маршрутів
            "probability_stats": {  # Статистика по ймовірностям
                "max": max(probs),  # Максимальна ймовірність серед усіх маршрутів
                "min": min(probs),  # Мінімальна ймовірність серед усіх маршрутів
                "avg": sum(probs) / len(probs),  # Середня ймовірність всіх маршрутів
                "median": sorted(probs)[len(probs) // 2]  # Медіанна ймовірність (середнє значення у відсортованому списку)
            },
            "distance_stats": {  # Статистика по відстаням
                "max": max(distances),  # Максимальна відстань серед усіх маршрутів
                "min": min(distances),  # Мінімальна відстань серед усіх маршрутів
                "avg": sum(distances) / len(distances)  # Середня відстань всіх маршрутів
            },
            "ops_stats": {  # Статистика по кількості операційних пунктів
                "max_ops": max(ops_counts),  # Максимальна кількість ОП на маршрут
                "min_ops": min(ops_counts),  # Мінімальна кількість ОП на маршрут
                "avg_ops": sum(ops_counts) / len(ops_counts)  # Середня кількість ОП на маршрут
            },
            "direct_distance": self.generator.start.distance_to(self.generator.target),  # Пряма відстань від старту до цілі
            "uav_max_range": self.generator.uav.max_range  # Максимальна дальність БпЛА
        }

        return analysis  # Повернення словника з результатами аналізу

    def find_optimal_routes(self, criteria: str = "probability") -> List[int]:  # Оголошуємо метод для пошуку оптимальних маршрутів за певним критерієм.
        """Знаходження оптимальних маршрутів за критерієм"""  # Докстрінг, що описує призначення методу.
        if not self.generator.all_routes:  # Перевіряємо, чи були згенеровані хоч якісь маршрути.
            return []  # Якщо маршрутів немає, повертаємо порожній список.

        routes_data = []  # Створюємо порожній список для зберігання даних про кожен маршрут.
        for i, route in enumerate(self.generator.all_routes):  # Ітеруємо по кожному згенерованому маршруту, отримуючи його індекс та дані.
            data = {  # Створюємо словник для збереження характеристик поточного маршруту.
                "index": i,  # Зберігаємо оригінальний індекс маршруту.
                "probability": self.generator.route_probabilities[i],  # Отримуємо ймовірність успішності для цього маршруту.
                "distance": self._calculate_distance(route),  # Розраховуємо та зберігаємо загальну довжину маршруту.
                "ops_count": len(route) - 2  # Рахуємо кількість операційних точок (всі точки мінус старт і ціль).
            }  # Завершуємо створення словника.
            routes_data.append(data)  # Додаємо словник з даними про маршрут до загального списку.

        # Сортування за критерієм  # Коментар, що описує наступний блок коду.
        if criteria == "probability":  # Перевіряємо, чи потрібно сортувати за ймовірністю.
            routes_data.sort(key=lambda x: x["probability"], reverse=True)  # Сортуємо список маршрутів за спаданням ймовірності.
        elif criteria == "distance":  # Інакше, перевіряємо, чи потрібно сортувати за відстанню.
            routes_data.sort(key=lambda x: x["distance"])  # Сортуємо список маршрутів за зростанням відстані.
        elif criteria == "ops_count":  # Інакше, перевіряємо, чи потрібно сортувати за кількістю ОП.
            routes_data.sort(key=lambda x: x["ops_count"])  # Сортуємо список маршрутів за зростанням кількості операційних точок.
        elif criteria == "efficiency":  # Інакше, перевіряємо, чи потрібно сортувати за ефективністю.
            # Ефективність = ймовірність / відстань  # Коментар, що пояснює формулу ефективності.
            routes_data.sort(key=lambda x: x["probability"] / x["distance"], reverse=True)  # Сортуємо за спаданням розрахованої ефективності (ймовірність / відстань).

        return [data["index"] for data in routes_data[:10]]  # Повертаємо список індексів перших 10 маршрутів після сортування.

    def compare_routes(self, route_indices: List[int]) -> pd.DataFrame:  # Метод для порівняння маршрутів за їх індексами
        """Порівняння маршрутів"""  # Документація методу
        comparison_data = []  # Список для збереження даних порівняння

        for idx in route_indices:  # Перебір кожного індексу маршруту
            if idx < len(self.generator.all_routes):  # Перевірка чи індекс не виходить за межі списку
                route = self.generator.all_routes[idx]  # Отримання маршруту за індексом
                prob = self.generator.route_probabilities[idx]  # Отримання ймовірності маршруту

                comparison_data.append({  # Додавання інформації про маршрут до списку
                    "Маршрут": f"#{idx + 1}",  # Номер маршруту (індекс + 1)
                    "Ймовірність": f"{prob:.6f}",  # Форматована ймовірність з 6 знаками після коми
                    "Відстань_км": f"{self._calculate_distance(route):.1f}",  # Форматована відстань з 1 знаком після коми
                    "ОП_кількість": len(route) - 2,  # Кількість ОП (всі точки мінус старт і ціль)
                    "Сегментів": len(route) - 1,  # Кількість сегментів маршруту
                    "Ефективність": f"{prob / self._calculate_distance(route):.6f}"  # Ефективність (ймовірність/відстань)
                })

        return pd.DataFrame(comparison_data)  # Повернення DataFrame з даними порівняння

    def analyze_threats_impact(self) -> Dict[str, Any]:  # Метод аналізу впливу загроз на маршрути
        """Аналіз впливу загроз на маршрути"""  # Документація методу
        if not self.generator.threat_zones or not self.generator.all_routes:  # Перевірка наявності загроз та маршрутів
            return {"error": "Немає даних для аналізу загроз"}  # Повернення помилки якщо даних немає

        threat_impact = {}  # Словник для збереження впливу кожної загрози

        for threat in self.generator.threat_zones:  # Перебір кожної зони загрози
            affected_routes = 0  # Лічильник маршрутів, які зачіпає загроза
            total_impact = 0.0  # Загальний вплив загрози

            for route in self.generator.all_routes:  # Перебір кожного маршруту
                route_affected = self._is_route_affected_by_threat(route, threat)  # Перевірка чи впливає загроза на маршрут
                if route_affected:  # Якщо маршрут зачіпається загрозою
                    affected_routes += 1  # Збільшуємо лічильник зачеплених маршрутів
                    # Розрахунок впливу (простий: чим ближче, тим більший вплив)  # Коментар про розрахунок впливу
                    min_distance = min(point.distance_to(threat.position) for point in route)  # Знаходження мінімальної відстані від загрози до маршруту
                    impact = max(0, threat.range_km - min_distance) / threat.range_km  # Розрахунок впливу на основі відстані
                    total_impact += impact  # Додавання впливу до загального

            threat_impact[threat.name] = {  # Збереження статистики для поточної загрози
                "affected_routes": affected_routes,  # Кількість зачеплених маршрутів
                "total_routes": len(self.generator.all_routes),  # Загальна кількість маршрутів
                "impact_percentage": (affected_routes / len(self.generator.all_routes)) * 100,  # Відсоток зачеплених маршрутів
                "avg_impact": total_impact / len(self.generator.all_routes) if self.generator.all_routes else 0  # Середній вплив на маршрут
            }

        return threat_impact  # Повернення словника з впливом всіх загроз

    def export_analysis_to_excel(self, filename: str = "route_analysis.xlsx"):  # Метод експорту аналізу в Excel файл
        """Експорт аналізу в Excel"""  # Документація методу
        try:  # Блок обробки винятків
            with pd.ExcelWriter(filename, engine='openpyxl') as writer:  # Створення Excel writer з використанням openpyxl
                # Основна статистика  # Коментар про експорт основної статистики
                analysis = self.analyze_routes()  # Отримання результатів аналізу маршрутів
                stats_df = pd.DataFrame([analysis["probability_stats"],  # Створення DataFrame зі статистики ймовірностей
                                         analysis["distance_stats"],  # Статистика відстаней
                                         analysis["ops_stats"]],  # Статистика ОП
                                        index=["Ймовірність", "Відстань", "ОП"])  # Встановлення індексів рядків
                stats_df.to_excel(writer, sheet_name='Статистика')  # Експорт статистики на аркуш 'Статистика'

                # Топ-10 маршрутів  # Коментар про експорт топових маршрутів
                top_routes = self.find_optimal_routes("probability")  # Знаходження оптимальних маршрутів за ймовірністю
                top_df = self.compare_routes(top_routes)  # Порівняння топових маршрутів
                top_df.to_excel(writer, sheet_name='Топ_маршрути', index=False)  # Експорт топових маршрутів без індексів рядків

                # Аналіз загроз  # Коментар про експорт аналізу загроз
                threats_analysis = self.analyze_threats_impact()  # Отримання аналізу впливу загроз
                if "error" not in threats_analysis:  # Перевірка чи немає помилок в аналізі загроз
                    threats_df = pd.DataFrame.from_dict(threats_analysis, orient='index')  # Створення DataFrame з аналізу загроз
                    threats_df.to_excel(writer, sheet_name='Аналіз_загроз')  # Експорт аналізу загроз

                # ⭐ ПОКРАЩЕНИЙ КОД для детальних даних всіх маршрутів  # Коментар про покращену обробку всіх маршрутів
                all_routes_data = []  # Список для збереження детальних даних всіх маршрутів
                for i, route in enumerate(self.generator.all_routes):  # Перебір всіх маршрутів з індексами
                    # Обчислення додаткових метрик  # Коментар про обчислення метрик
                    distance = self._calculate_distance(route)  # Розрахунок відстані маршруту
                    num_ops = len(route) - 2  # Підрахунок кількості ОП
                    probability = self.generator.route_probabilities[i]  # Отримання ймовірності маршруту

                    # Додаткові показники  # Коментар про розрахунок додаткових показників
                    risk_factor = 1 - probability  # Фактор ризику  # Розрахунок фактору ризику (1 - ймовірність)
                    efficiency = probability / distance if distance > 0 else 0  # Ефективність (ймовірність/км)  # Розрахунок ефективності

                    # Генеруємо стабільний ідентифікатор маршруту
                    route_hash = self._generate_route_hash(route)
                    stable_id = f"R{route_hash}"  # Наприклад: "R1a2b3c4d"

                    all_routes_data.append({
                        "Номер": stable_id,  # ✅ ВИПРАВЛЕНИЙ КОД - стабільний ідентифікатор
                        "Ймовірність": probability,
                        "Відстань_км": distance,
                        "ОП": num_ops,
                        "Фактор_ризику": risk_factor,
                        "Ефективність": efficiency,
                        "Тип_маршруту": "Прямий" if num_ops == 0 else f"Через {num_ops} ОП",
                        "Маршрут": " → ".join(str(p) for p in route)
                    })

                # Створюємо DataFrame та сортуємо за ймовірністю  # Коментар про створення та сортування DataFrame
                all_df = pd.DataFrame(all_routes_data)  # Створення DataFrame з даних всіх маршрутів
                all_df = all_df.sort_values('Ймовірність', ascending=False)  # Сортування за ймовірністю у спадному порядку

                # Форматування числових колонок  # Коментар про форматування числових даних
                all_df['Ймовірність'] = all_df['Ймовірність'].round(6)  # Округлення ймовірності до 6 знаків після коми
                all_df['Відстань_км'] = all_df['Відстань_км'].round(2)  # Округлення відстані до 2 знаків після коми
                all_df['Фактор_ризику'] = all_df['Фактор_ризику'].round(6)  # Округлення фактору ризику до 6 знаків після коми
                all_df['Ефективність'] = all_df['Ефективність'].round(8)  # Округлення ефективності до 8 знаків після коми

                all_df.to_excel(writer, sheet_name='Всі_маршрути', index=False)  # Експорт всіх маршрутів без індексів рядків

                # ⭐ НОВИЙ АРКУШ: Аналіз по кількості ОП  # Коментар про створення аналізу по ОП
                ops_analysis_data = []  # Список для збереження аналізу по кількості ОП
                for ops_count in sorted(all_df['ОП'].unique()):  # Перебір унікальних значень кількості ОП у відсортованому порядку
                    group = all_df[all_df['ОП'] == ops_count]  # Фільтрація маршрутів за кількістю ОП
                    ops_analysis_data.append({  # Додавання статистики для поточної кількості ОП
                        "Кількість_ОП": ops_count,  # Кількість ОП
                        "Всього_маршрутів": len(group),  # Кількість маршрутів з такою кількістю ОП
                        "Відсоток_від_загальної": (len(group) / len(all_df) * 100),  # Відсоток від загальної кількості маршрутів
                        "Середня_ймовірність": group['Ймовірність'].mean(),  # Середня ймовірність для групи
                        "Максимальна_ймовірність": group['Ймовірність'].max(),  # Максимальна ймовірність в групі
                        "Мінімальна_ймовірність": group['Ймовірність'].min(),  # Мінімальна ймовірність в групі
                        "Середня_відстань": group['Відстань_км'].mean(),  # Середня відстань для групи
                        "Мінімальна_відстань": group['Відстань_км'].min(),  # Мінімальна відстань в групі
                        "Максимальна_відстань": group['Відстань_км'].max(),  # Максимальна відстань в групі
                        "Середня_ефективність": group['Ефективність'].mean()  # Середня ефективність для групи
                    })

                ops_df = pd.DataFrame(ops_analysis_data)  # Створення DataFrame з аналізу по ОП
                # Форматування  # Коментар про форматування даних аналізу по ОП
                ops_df['Відсоток_від_загальної'] = ops_df['Відсоток_від_загальної'].round(2)  # Округлення відсотків
                ops_df['Середня_ймовірність'] = ops_df['Середня_ймовірність'].round(6)  # Округлення середньої ймовірності
                ops_df['Максимальна_ймовірність'] = ops_df['Максимальна_ймовірність'].round(6)  # Округлення максимальної ймовірності
                ops_df['Мінімальна_ймовірність'] = ops_df['Мінімальна_ймовірність'].round(6)  # Округлення мінімальної ймовірності
                ops_df['Середня_відстань'] = ops_df['Середня_відстань'].round(2)  # Округлення середньої відстані
                ops_df['Мінімальна_відстань'] = ops_df['Мінімальна_відстань'].round(2)  # Округлення мінімальної відстані
                ops_df['Максимальна_відстань'] = ops_df['Максимальна_відстань'].round(2)  # Округлення максимальної відстані
                ops_df['Середня_ефективність'] = ops_df['Середня_ефективність'].round(8)  # Округлення середньої ефективності

                ops_df.to_excel(writer, sheet_name='Аналіз_по_ОП', index=False)  # Експорт аналізу по ОП без індексів

                # ⭐ НОВИЙ АРКУШ: Фільтри за кількістю ОП  # Коментар про створення фільтрованих аркушів
                if len(all_df) > 0:  # Перевірка чи є дані для фільтрації
                    # Маршрути без ОП (прямі)  # Коментар про прямі маршрути
                    direct_routes = all_df[all_df['ОП'] == 0]  # Фільтрація маршрутів без ОП
                    if not direct_routes.empty:  # Перевірка чи є прямі маршрути
                        direct_routes.to_excel(writer, sheet_name='Прямі_маршрути', index=False)  # Експорт прямих маршрутів

                    # Маршрути з 1 ОП  # Коментар про маршрути з одним ОП
                    one_op_routes = all_df[all_df['ОП'] == 1]  # Фільтрація маршрутів з 1 ОП
                    if not one_op_routes.empty:  # Перевірка чи є маршрути з 1 ОП
                        one_op_routes.to_excel(writer, sheet_name='1_ОП', index=False)  # Експорт маршрутів з 1 ОП

                    # Маршрути з 2 ОП  # Коментар про маршрути з двома ОП
                    two_op_routes = all_df[all_df['ОП'] == 2]  # Фільтрація маршрутів з 2 ОП
                    if not two_op_routes.empty:  # Перевірка чи є маршрути з 2 ОП
                        two_op_routes.to_excel(writer, sheet_name='2_ОП', index=False)  # Експорт маршрутів з 2 ОП

                    # Маршрути з 3+ ОП  # Коментар про маршрути з трьома або більше ОП
                    three_plus_op_routes = all_df[all_df['ОП'] >= 3]  # Фільтрація маршрутів з 3 або більше ОП
                    if not three_plus_op_routes.empty:  # Перевірка чи є маршрути з 3+ ОП
                        three_plus_op_routes.to_excel(writer, sheet_name='3+_ОП', index=False)  # Експорт маршрутів з 3+ ОП

                # ⭐ АВТОМАТИЧНЕ ФОРМАТУВАННЯ  # Коментар про автоматичне форматування Excel
                workbook = writer.book  # Отримання об'єкта робочої книги Excel

                # Форматування аркуша "Всі_маршрути"  # Коментар про форматування основного аркуша
                if 'Всі_маршрути' in writer.sheets:  # Перевірка чи існує аркуш з усіма маршрутами
                    worksheet = writer.sheets['Всі_маршрути']  # Отримання посилання на аркуш

                    # Автоматична ширина колонок  # Коментар про налаштування ширини колонок
                    for column in worksheet.columns:  # Перебір всіх колонок аркуша
                        max_length = 0  # Змінна для збереження максимальної довжини вмісту колонки
                        column_letter = column[0].column_letter  # Отримання букви колонки
                        for cell in column:  # Перебір всіх комірок у колонці
                            try:  # Блок обробки винятків
                                if len(str(cell.value)) > max_length:  # Перевірка чи довжина вмісту більша за поточну максимальну
                                    max_length = len(str(cell.value))  # Оновлення максимальної довжини
                            except:  # Обробка винятків
                                pass  # Пропуск помилок
                        adjusted_width = min(max_length + 2, 50)  # Розрахунок оптимальної ширини з обмеженням
                        worksheet.column_dimensions[column_letter].width = adjusted_width  # Встановлення ширини колонки

            print(f"📊 Аналіз експортовано: {filename}")  # Повідомлення про успішний експорт
            print(f"📈 Всього маршрутів: {len(all_df)}")  # Виведення загальної кількості маршрутів

            # Статистика по ОП  # Коментар про виведення статистики по ОП
            ops_stats = all_df['ОП'].value_counts().sort_index()  # Підрахунок кількості маршрутів по ОП і сортування
            print(f"📋 Розподіл маршрутів по ОП:")  # Заголовок статистики
            for ops, count in ops_stats.items():  # Перебір статистики по кількості ОП
                percentage = (count / len(all_df)) * 100  # Розрахунок відсотка від загальної кількості
                print(f"   {ops} ОП: {count} маршрутів ({percentage:.1f}%)")  # Виведення статистики для кожної кількості ОП

            return filename  # Повернення назви файлу при успішному експорті

        except Exception as e:  # Блок обробки винятків
            print(f"❌ Помилка експорту: {e}")  # Виведення повідомлення про помилку
            return None  # Повернення None при помилці

    def _calculate_distance(self, route: List[Point]) -> float:
        """Розрахунок загальної відстані маршруту з гарантованим включенням старту і цілі"""
        if not route:
            return 0.0

        # Копія для уникнення мутації
        points = list(route)
        tol = 0.1  # км

        # Отримуємо старт і ціль з генератора
        start = self.generator.start
        target = self.generator.target

        # Гарантуємо наявність старту
        if start and (not points or points[0].distance_to(start) > tol):
            points.insert(0, start)

        # Гарантуємо наявність цілі
        if target and (not points or points[-1].distance_to(target) > tol):
            points.append(target)

        if len(points) < 2:
            return 0.0

        return sum(points[i].distance_to(points[i + 1]) for i in range(len(points) - 1))

    def _is_route_affected_by_threat(self, route: List[Point], threat) -> bool:  # Приватний метод перевірки впливу загрози на маршрут
        """Чи впливає загроза на маршрут"""  # Документація методу
        for point in route:  # Перебір кожної точки маршруту
            if point.distance_to(threat.position) <= threat.range_km:  # Перевірка чи знаходиться точка в зоні дії загрози
                return True  # Повернення True якщо хоча б одна точка в зоні загрози
        return False  # Повернення False якщо жодна точка не зачеплена загрозою

    def print_summary(self):  # Метод виведення короткого резюме аналізу
        """Вивід короткого резюме"""  # Документація методу
        analysis = self.analyze_routes()  # Отримання результатів аналізу маршрутів

        print("\n📊 РЕЗЮМЕ АНАЛІЗУ:")  # Заголовок резюме
        print("=" * 40)  # Роздільник з рівняків
        print(f"Всього маршрутів: {analysis['total_routes']}")  # Виведення загальної кількості маршрутів
        print(f"Найкраща ймовірність: {analysis['probability_stats']['max']:.6f}")  # Виведення найкращої ймовірності
        print(f"Середня ймовірність: {analysis['probability_stats']['avg']:.6f}")  # Виведення середньої ймовірності
        print(f"Найкоротша відстань: {analysis['distance_stats']['min']:.1f} км")  # Виведення найкоротшої відстані
        print(f"Пряма відстань: {analysis['direct_distance']:.1f} км")  # Виведення прямої відстані до цілі
        print(f"Максимум ОП на маршрут: {analysis['ops_stats']['max_ops']}")  # Виведення максимальної кількості ОП

        # Аналіз загроз  # Коментар про аналіз загроз
        threats_analysis = self.analyze_threats_impact()  # Отримання аналізу впливу загроз
        if "error" not in threats_analysis:  # Перевірка чи немає помилок в аналізі
            print(f"\n⚠️ АНАЛІЗ ЗАГРОЗ:")  # Заголовок аналізу загроз
            for threat_name, data in threats_analysis.items():  # Перебір кожної загрози та її даних
                print(f"  {threat_name}: впливає на {data['impact_percentage']:.1f}% маршрутів")  # Виведення впливу загрози


if __name__ == "__main__":  # Перевірка чи скрипт запускається напряму
    # Тест аналізатора  # Коментар про тестування
    from route_generator import RouteGenerator  # Імпорт генератора маршрутів для тесту

    generator = RouteGenerator(Point(0, 0), Point(100, 50))  # Створення генератора з початковою та кінцевою точками
    generator.load_data()  # Завантаження даних ОП та загроз
    generator.generate_all_routes()  # Генерація всіх можливих маршрутів

    if generator.all_routes:  # Перевірка чи згенеровані маршрути
        analyzer = RouteAnalyzer(generator)  # Створення аналізатора з генератором
        analyzer.print_summary()  # Виведення короткого резюме

        # Експорт в Excel  # Коментар про експорт
        analyzer.export_analysis_to_excel("test_analysis.xlsx")  # Експорт аналізу в Excel файл

        # Порівняння топ-5 маршрутів  # Коментар про порівняння топових маршрутів
        top_5 = analyzer.find_optimal_routes("probability")[:5]  # Знаходження топ-5 маршрутів за ймовірністю
        comparison = analyzer.compare_routes(top_5)  # Порівняння топ-5 маршрутів
        print("\n🏆 ТОП-5 МАРШРУТІВ:")  # Заголовок для топ-5
        print(comparison.to_string(index=False))  # Виведення таблиці порівняння без індексів