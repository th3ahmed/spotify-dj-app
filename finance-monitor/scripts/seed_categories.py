"""Seed default categories and a few example categorization rules.

Usage: python -m scripts.seed_categories (from the finance-monitor/ directory,
with the virtualenv active and DATABASE_URL configured).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sqlalchemy import select

from app.db import SessionLocal
from app.models.category import Category
from app.models.rule import Rule

DEFAULT_CATEGORIES = [
    ("Groceries", "shopping_cart"),
    ("Dining & Restaurants", "restaurant"),
    ("Transport", "directions_car"),
    ("Utilities", "bolt"),
    ("Rent & Housing", "home"),
    ("Subscriptions", "repeat"),
    ("Entertainment", "movie"),
    ("Health & Fitness", "fitness_center"),
    ("Shopping", "shopping_bag"),
    ("Travel", "flight"),
    ("Income", "payments"),
    ("Transfers", "swap_horiz"),
    ("Fees & Charges", "receipt_long"),
    ("Uncategorized", "help_outline"),
]

# (match_pattern, category_name, priority)
EXAMPLE_RULES = [
    ("amazon", "Shopping", 50),
    ("netflix", "Subscriptions", 50),
    ("spotify", "Subscriptions", 50),
    ("uber|lyft", "Transport", 50),
    ("starbucks|coffee", "Dining & Restaurants", 50),
    ("walmart|grocery|grocer|supermarket", "Groceries", 50),
]


def main():
    db = SessionLocal()
    try:
        existing = {c.name: c for c in db.execute(select(Category)).scalars().all()}

        for name, icon in DEFAULT_CATEGORIES:
            if name not in existing:
                category = Category(name=name, icon=icon, is_system=True)
                db.add(category)
                db.flush()
                existing[name] = category
                print(f"Created category: {name}")
            else:
                print(f"Category already exists: {name}")

        db.commit()

        existing_rule_patterns = {
            r.match_pattern for r in db.execute(
                select(Rule).where(Rule.rule_type == "categorization")
            ).scalars().all()
        }

        for pattern, category_name, priority in EXAMPLE_RULES:
            if pattern in existing_rule_patterns:
                print(f"Rule already exists for pattern: {pattern}")
                continue
            category = existing.get(category_name)
            if not category:
                continue
            rule = Rule(
                rule_type="categorization",
                match_field="merchant",
                match_pattern=pattern,
                category_id=category.id,
                is_active=True,
                priority=priority,
            )
            db.add(rule)
            print(f"Created rule: {pattern} -> {category_name}")

        db.commit()
    finally:
        db.close()


if __name__ == "__main__":
    main()
