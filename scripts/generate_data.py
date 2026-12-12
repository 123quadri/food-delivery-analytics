"""
Generate fake raw data for the Food Delivery Analytics project.

Creates three CSV files in ../data/:
  restaurants.csv, customers.csv, orders.csv

The data is deliberately a bit messy (cents instead of euros, UTC times,
inconsistent spelling, test orders, duplicates, missing values) so the dbt
staging layer has real cleaning work to do.

Run:  python scripts/generate_data.py
Same seed = same data every time.
"""

import csv
import random
from datetime import date, datetime, timedelta
from pathlib import Path

random.seed(42)

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
DATA_DIR.mkdir(exist_ok=True)

START = datetime(2026, 6, 1)
END = datetime(2026, 11, 30, 23, 59, 59)

# ---------------------------------------------------------------- restaurants

CITIES = {
    # clean name: (weight, messy variants that also appear in the raw data)
    "Berlin": (0.30, [" Berlin", "berlin"]),
    "Hamburg": (0.22, ["hamburg"]),
    "Frankfurt": (0.20, ["Frankfurt am Main", "frankfurt"]),
    "Munich": (0.16, ["München", "munich"]),
    "Cologne": (0.12, ["Köln"]),
}

RESTAURANTS = [
    ("Pizza Roma", "Italian"), ("Trattoria Bella", "Italian"),
    ("Pasta Fresca", "Italian"), ("Napoli Express", "Italian"),
    ("Sakura Sushi", "Japanese"), ("Tokyo Ramen Bar", "Japanese"),
    ("Kyoto Kitchen", "Japanese"),
    ("Curry House", "Indian"), ("Spice of Delhi", "Indian"),
    ("Taj Mahal", "Indian"), ("Bombay Bites", "Indian"),
    ("Burger Brothers", "American"), ("Smash Burger Co", "American"),
    ("Brooklyn Diner", "American"),
    ("Döner King", "Turkish"), ("Istanbul Grill", "Turkish"),
    ("Anatolia Kebab", "Turkish"),
    ("Pho Saigon", "Vietnamese"), ("Hanoi Street Food", "Vietnamese"),
    ("Bangkok Wok", "Thai"), ("Thai Orchid", "Thai"),
    ("Green Bowl", "Vegan"), ("Plant Power Kitchen", "Vegan"),
    ("Taco Loco", "Mexican"), ("El Burrito", "Mexican"),
    ("Mezze & More", "Lebanese"), ("Beirut Nights", "Lebanese"),
    ("Schnitzel Haus", "German"), ("Bratwurst Bude", "German"),
    ("Biergarten Kitchen", "German"),
]

# typical order value per cuisine in euros (min, max)
PRICE_RANGE = {
    "Italian": (14, 38), "Japanese": (18, 55), "Indian": (15, 40),
    "American": (12, 32), "Turkish": (8, 24), "Vietnamese": (12, 30),
    "Thai": (13, 32), "Vegan": (12, 30), "Mexican": (11, 28),
    "Lebanese": (13, 34), "German": (12, 30),
}


def weighted_city():
    names = list(CITIES)
    weights = [CITIES[c][0] for c in names]
    return random.choices(names, weights=weights)[0]


def messy_city(clean):
    """Return the clean city name most of the time, a messy variant sometimes."""
    variants = CITIES[clean][1]
    return random.choice(variants) if random.random() < 0.25 else clean


def messy_case(text):
    """Sometimes lower-case or upper-case a value."""
    r = random.random()
    if r < 0.08:
        return text.lower()
    if r < 0.12:
        return text.upper()
    return text


restaurants = []
for i, (name, cuisine) in enumerate(RESTAURANTS, start=1):
    city = weighted_city()
    opened = date(2024, 1, 1) + timedelta(days=random.randint(0, 800))
    plan = random.choices(["Basic", "Premium"], weights=[0.65, 0.35])[0]
    restaurants.append({
        "restaurant_id": i,
        "restaurant_name": name,
        "city": messy_city(city),
        "cuisine": messy_case(cuisine),
        "plan": plan,
        "rating": round(random.uniform(3.4, 4.9), 1),
        "opened_date": opened.isoformat(),
        "updated_at": "2026-06-01 00:00:00",
        # not written to the CSV, used to generate orders
        "_city": city,
        "_cuisine": cuisine,
        "_popularity": random.uniform(0.4, 1.6),
    })

# ------------------------------------------------------------------ customers

FIRST_NAMES = [
    "Lukas", "Leon", "Finn", "Jonas", "Paul", "Elias", "Noah", "Felix",
    "Emma", "Mia", "Hannah", "Lea", "Sophie", "Anna", "Lena", "Marie",
    "Mohammed", "Ali", "Omar", "Aisha", "Fatima", "Priya", "Arjun", "Rahul",
    "Mehmet", "Elif", "Can", "Zeynep", "Luca", "Giulia", "Mateo", "Sofia",
    "Chen", "Mei", "Yuki", "Kenji", "Olga", "Ivan", "Anja", "Tobias",
]
LAST_NAMES = [
    "Müller", "Schmidt", "Schneider", "Fischer", "Weber", "Meyer", "Wagner",
    "Becker", "Schulz", "Hoffmann", "Koch", "Richter", "Klein", "Wolf",
    "Yilmaz", "Kaya", "Demir", "Khan", "Ahmed", "Sharma", "Patel", "Rossi",
    "Bianchi", "Garcia", "Nguyen", "Tanaka", "Kowalski", "Novak", "Ivanova",
]

customers = []
for i in range(1, 501):
    first = random.choice(FIRST_NAMES)
    last = random.choice(LAST_NAMES)
    email = (f"{first}.{last}{i}@example.com".lower()
             .replace("ü", "ue").replace("ö", "oe").replace("ä", "ae"))
    if random.random() < 0.05:
        email = email.upper()                 # mess: upper-case email
    if random.random() < 0.03:
        email = f" {email} "                  # mess: spaces around email
    city = weighted_city()
    signup = date(2025, 1, 1) + timedelta(days=random.randint(0, 690))
    customers.append({
        "customer_id": i,
        "first_name": first,
        "last_name": last,
        "email": email,
        # mess: some customers never filled in their city
        "city": "" if random.random() < 0.04 else messy_city(city),
        "signup_date": signup.isoformat(),
        "_city": city,
        "_activity": random.paretovariate(1.6),  # a few customers order a lot
    })

# --------------------------------------------------------------------- orders

# share of orders by hour of day (lunch and dinner peaks)
HOUR_WEIGHTS = [
    0.2, 0.1, 0.05, 0.02, 0.02, 0.05, 0.2, 0.5, 0.8, 1.0, 1.5, 3.5,
    5.0, 4.0, 2.0, 1.5, 2.0, 3.5, 6.0, 7.0, 6.0, 4.0, 2.0, 0.8,
]
# Mon..Sun, weekends are busier
WEEKDAY_WEIGHTS = [0.85, 0.85, 0.9, 1.0, 1.25, 1.35, 1.2]

# business grows a little every month (Jun..Nov)
MONTH_GROWTH = {6: 1.0, 7: 1.08, 8: 1.12, 9: 1.2, 10: 1.3, 11: 1.42}

days = []
d = START.date()
while d <= END.date():
    days.append(d)
    d += timedelta(days=1)
day_weights = [WEEKDAY_WEIGHTS[x.weekday()] * MONTH_GROWTH[x.month] for x in days]

rest_by_city = {}
for r in restaurants:
    rest_by_city.setdefault(r["_city"], []).append(r)

customer_weights = [c["_activity"] for c in customers]

N_ORDERS = 5000
rows = []

for n in range(N_ORDERS):
    cust = random.choices(customers, weights=customer_weights)[0]
    # customers mostly order from restaurants in their own city
    pool = rest_by_city.get(cust["_city"]) or restaurants
    if random.random() < 0.05:
        pool = restaurants
    rest = random.choices(pool, weights=[r["_popularity"] for r in pool])[0]

    day = random.choices(days, weights=day_weights)[0]
    hour = random.choices(range(24), weights=HOUR_WEIGHTS)[0]
    # local Berlin time; convert to UTC for the raw data
    # (CEST = UTC+2 until 25 Oct 2026, CET = UTC+1 after)
    local = datetime(day.year, day.month, day.day, hour,
                     random.randint(0, 59), random.randint(0, 59))
    offset = 2 if local < datetime(2026, 10, 25, 3) else 1
    created_utc = local - timedelta(hours=offset)

    low, high = PRICE_RANGE[rest["_cuisine"]]
    amount_cents = int(round(random.uniform(low, high), 2) * 100)
    delivery_fee_cents = random.choice([0, 199, 249, 299, 349])
    tip = random.choices([0, 100, 150, 200, 300, 500, None],
                         weights=[30, 15, 10, 15, 10, 5, 15])[0]

    status = random.choices(["delivered", "cancelled"], weights=[0.94, 0.06])[0]
    if status == "delivered":
        # busier hours = slower delivery
        base = 22 + (8 if hour in (12, 13, 18, 19, 20) else 0)
        minutes = max(12, int(random.gauss(base, 7)))
        delivered_at = created_utc + timedelta(minutes=minutes,
                                               seconds=random.randint(0, 59))
        delivered_str = delivered_at.strftime("%Y-%m-%d %H:%M:%S")
    else:
        delivered_str = ""
        tip = None

    rows.append({
        "order_id": 0,  # filled after sorting
        "customer_id": cust["customer_id"],
        "restaurant_id": rest["restaurant_id"],
        "order_status": messy_case(status),           # mess: Delivered/DELIVERED
        "amount_cents": amount_cents,
        "delivery_fee_cents": delivery_fee_cents,
        "tip_cents": "" if tip is None else tip,      # mess: missing tips
        "created_at_utc": created_utc,
        "delivered_at_utc": delivered_str,
    })

# a few test orders from the app team (should be removed in staging)
for _ in range(25):
    day = random.choice(days)
    created = datetime(day.year, day.month, day.day, random.randint(8, 16),
                       random.randint(0, 59), random.randint(0, 59))
    rows.append({
        "order_id": 0,
        "customer_id": 0,
        "restaurant_id": 999,
        "order_status": "TEST",
        "amount_cents": 1,
        "delivery_fee_cents": 0,
        "tip_cents": "",
        "created_at_utc": created,
        "delivered_at_utc": "",
    })

rows.sort(key=lambda r: r["created_at_utc"])
for i, r in enumerate(rows, start=100001):
    r["order_id"] = i
    r["created_at_utc"] = r["created_at_utc"].strftime("%Y-%m-%d %H:%M:%S")

# mess: the export job sometimes writes the same order twice
duplicates = random.sample(rows, 15)
rows.extend(dict(r) for r in duplicates)
rows.sort(key=lambda r: r["order_id"])

# mess: a few customers were exported twice as well
customers.extend(dict(c) for c in random.sample(customers, 4))
customers.sort(key=lambda c: c["customer_id"])

# ---------------------------------------------------------------- write files


def write_csv(name, records, columns):
    path = DATA_DIR / name
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=columns, extrasaction="ignore")
        w.writeheader()
        w.writerows(records)
    print(f"{name:18} {len(records):>5} rows")


write_csv("restaurants.csv", restaurants,
          ["restaurant_id", "restaurant_name", "city", "cuisine", "plan",
           "rating", "opened_date", "updated_at"])
write_csv("customers.csv", customers,
          ["customer_id", "first_name", "last_name", "email", "city",
           "signup_date"])
write_csv("orders.csv", rows,
          ["order_id", "customer_id", "restaurant_id", "order_status",
           "amount_cents", "delivery_fee_cents", "tip_cents",
           "created_at_utc", "delivered_at_utc"])