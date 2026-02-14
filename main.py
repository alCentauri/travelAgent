import json
from datetime import datetime, timedelta
from typing import List, Dict, Any


# =========================
# 1) IO: загрузка/сохранение
# =========================
def load_trip_request(filename: str) -> dict:
    """Читает trip_request.json и возвращает dict."""
    with open(filename, "r", encoding="utf-8") as f:
        return json.load(f)


def save_plan(plan: dict, filename: str = "trip_plan.json") -> None:
    """Сохраняет итоговый план в JSON."""
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(plan, f, indent=2, ensure_ascii=False)


def save_trip_request(req: dict, filename: str = "trip_request.json") -> None:
    """Сохраняет обновлённый запрос (после интерактивных ответов)."""
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(req, f, indent=2, ensure_ascii=False)


# =========================
# 2) Утилиты для двуязычных полей
# =========================
def bi(ru: str, en: str) -> dict:
    return {"ru": ru, "en": en}


def link_bi(ru_title: str, en_title: str, url: str) -> dict:
    return {"title": bi(ru_title, en_title), "url": url}


# =========================
# 3) Валидация входа
#    Возвращает список "требований" (requirements)
# =========================
def validate_request(req: dict) -> List[str]:
    """
    Возвращает список кодов требований, которых не хватает.
    (Мы не возвращаем тексты вопросов — тексты и примеры централизованы ниже.)
    """
    missing: List[str] = []

    # country
    if not req.get("country"):
        missing.append("country")

    # dates
    ds = req.get("date_start")
    de = req.get("date_end")
    if not ds or not de:
        missing.append("dates")
    else:
        # формат дат
        try:
            start = datetime.fromisoformat(ds).date()
            end = datetime.fromisoformat(de).date()
            if end <= start:
                missing.append("dates_invalid_order")
        except ValueError:
            missing.append("dates_invalid_format")

    # cities
    cities = req.get("cities") or req.get("cities_or_regions") or []
    if not isinstance(cities, list) or len(cities) == 0:
        missing.append("cities")

    # style
    if not req.get("style"):
        missing.append("style")

    # must_do
    if not req.get("must_do"):
        missing.append("must_do")

    # dont_want
    if not req.get("dont_want"):
        missing.append("dont_want")

    return missing


# =========================
# 4) Интерактивные вопросы
# =========================
def prompt(text: str) -> str:
    """Единая точка ввода: печатает текст и читает ответ."""
    return input(text).strip()


def parse_csv(answer: str) -> List[str]:
    """Парсит строку 'a, b, c' -> ['a','b','c']."""
    return [x.strip() for x in answer.split(",") if x.strip()]


def ask_for_country(req: dict) -> None:
    print("\n[Нужно: страна]")
    print("Пример: Spain")
    req["country"] = prompt("> Страна: ")


def ask_for_dates(req: dict) -> None:
    print("\n[Нужно: даты поездки]")
    print("Формат: YYYY-MM-DD")
    print("Пример start: 2026-10-21")
    print("Пример end:   2026-10-25")
    req["date_start"] = prompt("> Дата START: ")
    req["date_end"] = prompt("> Дата END:   ")


def ask_for_cities(req: dict) -> None:
    print("\n[Нужно: города/регионы]")
    print("Можно один или несколько через запятую.")
    print("Пример: Bilbao, San Sebastian")
    req["cities"] = parse_csv(prompt("> Города/регионы: "))


def ask_for_style(req: dict) -> None:
    print("\n[Нужно: стиль поездки]")
    print("Варианты (пример): active / mixed / chill")
    req["style"] = prompt("> Стиль: ")


def ask_for_must_do(req: dict) -> None:
    print("\n[Нужно: must_do (что важно)]")
    print("Можно несколько через запятую.")
    print("Пример: ocean views, hike, local food")
    req["must_do"] = parse_csv(prompt("> must_do: "))


def ask_for_dont_want(req: dict) -> None:
    print("\n[Нужно: dont_want (чего не хочется)]")
    print("Можно несколько через запятую.")
    print("Пример: overpacked schedule, early mornings, museums")
    req["dont_want"] = parse_csv(prompt("> dont_want: "))


def ask_user_questions(req: dict, missing_codes: List[str], batch_limit: int = 3) -> None:
    """
    Спрашивает у пользователя недостающие данные.
    Важно: спрашиваем пачками по batch_limit (по умолчанию 3),
    но снаружи main() будет крутить цикл, пока missing не опустеет.
    """

    # Чуть умнее: если проблемы именно с датами — всегда задаём даты
    # (dates / dates_invalid_format / dates_invalid_order)
    date_related = {"dates", "dates_invalid_format", "dates_invalid_order"}

    asked = 0
    for code in missing_codes:
        if asked >= batch_limit:
            return

        if code == "country":
            ask_for_country(req)
            asked += 1

        elif code in date_related:
            ask_for_dates(req)
            asked += 1

        elif code == "cities":
            ask_for_cities(req)
            asked += 1

        elif code == "style":
            ask_for_style(req)
            asked += 1

        elif code == "must_do":
            ask_for_must_do(req)
            asked += 1

        elif code == "dont_want":
            ask_for_dont_want(req)
            asked += 1


# =========================
# 5) Генерация "места" и ссылок
# =========================
def create_place(
    ru_name: str,
    en_name: str,
    ru_why: str,
    en_why: str,
    links: List[dict] | None = None,
    image_queries: List[str] | None = None,
) -> dict:
    return {
        "name": bi(ru_name, en_name),
        "why": bi(ru_why, en_why),
        "links": links if links else [],
        "image_queries": image_queries if image_queries else [],
    }


def reading_links_for_city(city: str) -> List[dict]:
    city_encoded = city.replace(" ", "%20")
    return [
        link_bi("Википедия", "Wikipedia", f"https://en.wikipedia.org/wiki/{city.replace(' ', '_')}"),
        link_bi("Поиск на картах", "Search on Maps", f"https://www.google.com/maps/search/?api=1&query={city_encoded}"),
        link_bi("Что посмотреть (поиск)", "Things to do (search)", f"https://www.google.com/search?q=things+to+do+in+{city_encoded}"),
    ]


# =========================
# 6) Генерация плана по правилам (без ИИ)
# =========================
def generate_plan(req: dict) -> dict:
    start_date = datetime.fromisoformat(req["date_start"]).date()
    end_date = datetime.fromisoformat(req["date_end"]).date()
    total_days = (end_date - start_date).days  # end exclusive

    cities = req.get("cities") or req.get("cities_or_regions") or []
    city_a = cities[0] if len(cities) > 0 else "City A"
    city_b = cities[1] if len(cities) > 1 else city_a

    must_do = [str(x).lower() for x in (req.get("must_do") or [])]
    wants_ocean = any(("ocean" in x) or ("coast" in x) or ("sea" in x) for x in must_do)
    wants_hike = any(("hike" in x) or ("trail" in x) for x in must_do)
    wants_food = any(("food" in x) or ("pintxos" in x) for x in must_do)

    constraints = req.get("constraints", {})
    max_anchor = constraints.get("anchor_activities_per_day_max", 2)
    if not isinstance(max_anchor, int) or max_anchor < 1:
        max_anchor = 2

    days = []
    for i in range(total_days):
        d = start_date + timedelta(days=i)
        morning, afternoon, evening = [], [], []
        transit = []

        if i == 0:
            morning.append(
                create_place(
                    f"Ориентационная прогулка по центру {city_a}",
                    f"Orientation walk in {city_a} center",
                    "Мягкий старт, без перегруза. Поймаешь атмосферу.",
                    "Soft start without overload. Get the vibe.",
                    links=reading_links_for_city(city_a),
                    image_queries=[f"{city_a} old town streets", f"{city_a} main square"],
                )
            )
            if wants_food and max_anchor >= 2:
                evening.append(
                    create_place(
                        "Лёгкий гастро-вечер (местная кухня)",
                        "Easy local food evening (local cuisine)",
                        "Удовольствие без забора сил.",
                        "Low-effort, high-reward.",
                        links=[],
                        image_queries=[f"{city_a} local food", f"{city_a} pintxos bars"],
                    )
                )

        elif i == 1:
            if wants_ocean or wants_hike:
                afternoon.append(
                    create_place(
                        "Побережье + смотровые точки (по погоде — лёгкий хайк)",
                        "Coast viewpoints (optional light hike depending on weather)",
                        "Якорный день: красиво и активно, но в разумных рамках.",
                        "Anchor day: scenic + active, still reasonable.",
                        links=[],
                        image_queries=[f"{city_a} coast viewpoint", f"hike near {city_a} coast"],
                    )
                )
            else:
                afternoon.append(
                    create_place(
                        "Самая красивая прогулка дня + атмосферный район",
                        "Best scenic walk + atmospheric neighborhood",
                        "Если must_do не про активность — держим просто красиво и легко.",
                        "If must_do isn't about activity—keep it scenic and easy.",
                        links=[],
                        image_queries=[f"{city_a} scenic walk"],
                    )
                )

            if wants_food and max_anchor >= 2:
                evening.append(
                    create_place(
                        "Спокойный вечер: еда + короткая прогулка",
                        "Calm evening: food + short walk",
                        "Закрываем день без гонки.",
                        "Close the day without rushing.",
                        links=[],
                        image_queries=[f"{city_a} evening streets", f"{city_a} local dinner"],
                    )
                )

        else:
            target = city_b if len(cities) > 1 else city_a
            morning.append(
                create_place(
                    f"Прогулка по ключевым точкам {target}",
                    f"Key walk in {target}",
                    "Лёгкое ядро дня: гуляем и смотрим без выжимания.",
                    "Light core: explore without pushing yourself.",
                    links=reading_links_for_city(target),
                    image_queries=[f"{target} waterfront", f"{target} old town"],
                )
            )

            if target != city_a:
                transit.append({"from": city_a, "to": city_b, "mode": "train/bus", "duration_min": 80})

            if wants_food and max_anchor >= 2:
                evening.append(
                    create_place(
                        "Локальная еда (без гонки, 1–2 места максимум)",
                        "Local food (no rush, 1–2 spots max)",
                        "Оставляем место для удовольствия, не превращаем в марафон.",
                        "Make room for pleasure, not a marathon.",
                        links=[],
                        image_queries=[f"{target} local food", f"{target} pintxos"],
                    )
                )

        plan_b = [
            {
                "name": bi("Крытый рынок/кафе + короткая прогулка", "Indoor market/café + short walk"),
                "when": bi("дождь / мало сил", "rain / low energy"),
                "links": [],
                "image_queries": [f"{city_a} indoor market", "cozy cafe interior"],
            }
        ]

        anchors = len(morning) + len(afternoon) + len(evening)
        load = "low" if anchors <= 1 else ("medium" if anchors == 2 else "high")

        days.append(
            {
                "date": d.isoformat(),
                "load": load,
                "morning": morning,
                "afternoon": afternoon,
                "evening": evening,
                "transit": transit,
                "plan_b": plan_b,
                "notes": [],
            }
        )

    return {
        "title": bi(
            f"{req['country']}: {city_a}" + (f" → {city_b}" if len(cities) > 1 else ""),
            f"{req['country']}: {city_a}" + (f" → {city_b}" if len(cities) > 1 else ""),
        ),
        "missing_info_questions": [],
        "warnings": [
            bi(
                "Это не точное расписание. Часы работы/сезонность/расписания транспорта нужно проверить по источникам.",
                "This is not an exact timetable. Verify opening hours/seasonality/transport schedules via sources.",
            )
        ],
        "days": days,
        "book_ahead": [
            {
                "item": bi("Переезд между городами (если актуально)", "Intercity transfer (if applicable)"),
                "why": bi("Иногда дешевле/удобнее заранее.", "Sometimes cheaper/more convenient in advance."),
                "deadline_hint": bi("за 1–2 недели", "1–2 weeks ahead"),
                "links": [],
            }
        ],
        "assumptions": [
            bi("Темп: средний, 1–2 якорные активности в день.", "Pace: medium, 1–2 anchor activities per day.")
        ],
    }


# =========================
# 7) main: цикл "пока не хватает данных"
# =========================
def main():
    req = load_trip_request("trip_request.json")

    batch_limit = req.get("questions_allowed", 3)
    if not isinstance(batch_limit, int) or batch_limit < 1:
        batch_limit = 3

    # Цикл: спрашиваем, пока validate_request не вернёт пусто
    while True:
        missing = validate_request(req)
        if not missing:
            break

        # Пояснение пользователю (на русском)
        print("\n=== Не хватает данных для маршрута ===")
        # Покажем кратко, что именно не хватает (для дебага и ясности)
        print("Missing:", ", ".join(missing))

        # Спрашиваем пачку вопросов (до 3), но цикл продолжится, пока не заполнится всё
        ask_user_questions(req, missing, batch_limit=batch_limit)

        # Сохраняем промежуточно, чтобы не потерять ответы
        save_trip_request(req)

    # Теперь данных достаточно — строим план
    plan = generate_plan(req)
    save_plan(plan)
    print("\n✅ Trip plan generated: trip_plan.json")
    print("✅ Updated request saved: trip_request.json")


if __name__ == "__main__":
    main()
