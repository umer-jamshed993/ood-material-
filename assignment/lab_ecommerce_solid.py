# lab_ecommerce_solid.py
# Week 2 Lab: E-Commerce System refactored to follow SOLID Principles
# -----------------------------------------------------------------------
# S - Single Responsibility Principle  (SRP)
# O - Open/Closed Principle            (OCP)
# L - Liskov Substitution Principle    (LSP)
# I - Interface Segregation Principle  (ISP)
# D - Dependency Inversion Principle   (DIP)
# -----------------------------------------------------------------------

from abc import ABC, abstractmethod


# =============================================================================
# SRP – Each class has ONE reason to change
# =============================================================================

class Product:
    """Represents a product in the store."""
    def __init__(self, name: str, price: float, stock: int):
        self.name = name
        self.price = price
        self.stock = stock

    def __repr__(self):
        return f"Product({self.name}, ${self.price:.2f}, stock={self.stock})"


class Inventory:
    """Manages stock levels. SRP: only responsible for inventory."""
    def __init__(self):
        self._products: dict[str, Product] = {}

    def add_product(self, product: Product):
        self._products[product.name] = product

    def is_available(self, name: str, qty: int) -> bool:
        p = self._products.get(name)
        return p is not None and p.stock >= qty

    def reduce_stock(self, name: str, qty: int):
        if not self.is_available(name, qty):
            raise ValueError(f"Insufficient stock for '{name}'")
        self._products[name].stock -= qty

    def get_product(self, name: str) -> Product:
        if name not in self._products:
            raise ValueError(f"Product '{name}' not found")
        return self._products[name]


class Receipt:
    """Formats and prints order receipts. SRP: only responsible for display."""
    def print(self, order: "Order"):
        print("\n===== RECEIPT =====")
        for name, qty in order.items.items():
            product = order.snapshot[name]
            print(f"  {name} x{qty}  @ ${product.price:.2f} = ${product.price * qty:.2f}")
        print(f"  TOTAL: ${order.total:.2f}")
        print(f"  Payment: {order.payment_method}")
        print("===================\n")


# =============================================================================
# OCP – Open for extension, closed for modification
# Add new payment methods without changing existing code.
# =============================================================================

class PaymentProcessor(ABC):
    """Abstract base – extend to add new payment types (OCP)."""
    @abstractmethod
    def pay(self, amount: float) -> bool:
        pass


class CreditCardProcessor(PaymentProcessor):
    def pay(self, amount: float) -> bool:
        print(f"  [CreditCard] Charged ${amount:.2f}")
        return True


class PayPalProcessor(PaymentProcessor):
    def pay(self, amount: float) -> bool:
        print(f"  [PayPal] Charged ${amount:.2f}")
        return True


class CryptoProcessor(PaymentProcessor):
    """New payment method – added without modifying existing classes (OCP)."""
    def pay(self, amount: float) -> bool:
        print(f"  [Crypto] Charged ${amount:.2f}")
        return True


# =============================================================================
# ISP – Clients should not depend on interfaces they don't use
# Separate notification concerns into focused interfaces.
# =============================================================================

class EmailNotifier(ABC):
    @abstractmethod
    def send_email(self, address: str, message: str): pass


class SMSNotifier(ABC):
    @abstractmethod
    def send_sms(self, number: str, message: str): pass


class BasicNotifier(EmailNotifier):
    """Only implements email – not forced to implement SMS (ISP)."""
    def send_email(self, address: str, message: str):
        print(f"  [Email → {address}] {message}")


class FullNotifier(EmailNotifier, SMSNotifier):
    """Implements both channels when needed."""
    def send_email(self, address: str, message: str):
        print(f"  [Email → {address}] {message}")

    def send_sms(self, number: str, message: str):
        print(f"  [SMS → {number}] {message}")


# =============================================================================
# LSP – Subtypes must be substitutable for their base types
# All discount strategies honour the same contract.
# =============================================================================

class DiscountStrategy(ABC):
    @abstractmethod
    def apply(self, total: float) -> float:
        """Return the discounted total."""
        pass


class NoDiscount(DiscountStrategy):
    def apply(self, total: float) -> float:
        return total


class PercentageDiscount(DiscountStrategy):
    def __init__(self, percent: float):
        self.percent = percent

    def apply(self, total: float) -> float:
        return total * (1 - self.percent / 100)


class FixedDiscount(DiscountStrategy):
    def __init__(self, amount: float):
        self.amount = amount

    def apply(self, total: float) -> float:
        return max(0.0, total - self.amount)


# =============================================================================
# Core domain objects
# =============================================================================

class Order:
    """Holds the items and computed total for one order."""
    def __init__(self):
        self.items: dict[str, int] = {}          # name -> qty
        self.snapshot: dict[str, Product] = {}   # name -> product copy
        self.total: float = 0.0
        self.payment_method: str = ""


# =============================================================================
# DIP – High-level modules depend on abstractions, not concretions
# OrderService depends on abstractions injected at construction time.
# =============================================================================

class OrderService:
    """
    High-level order orchestration.
    DIP: depends on abstract PaymentProcessor, DiscountStrategy, EmailNotifier.
    """
    def __init__(
        self,
        inventory: Inventory,
        payment_processor: PaymentProcessor,
        notifier: EmailNotifier,
        discount: DiscountStrategy = None,
    ):
        self._inventory = inventory
        self._payment = payment_processor
        self._notifier = notifier
        self._discount = discount or NoDiscount()

    def place_order(self, cart: dict[str, int], customer_email: str) -> Order:
        """
        cart: {product_name: quantity}
        Returns a completed Order on success.
        """
        order = Order()
        order.payment_method = type(self._payment).__name__

        # Validate availability & build order
        for name, qty in cart.items():
            if not self._inventory.is_available(name, qty):
                raise ValueError(f"'{name}' is not available in qty {qty}")
            product = self._inventory.get_product(name)
            order.items[name] = qty
            order.snapshot[name] = product
            order.total += product.price * qty

        # Apply discount (LSP: any DiscountStrategy works here)
        order.total = self._discount.apply(order.total)

        # Process payment (DIP: any PaymentProcessor works here)
        if not self._payment.pay(order.total):
            raise RuntimeError("Payment failed")

        # Reduce inventory
        for name, qty in cart.items():
            self._inventory.reduce_stock(name, qty)

        # Notify customer (DIP: any EmailNotifier works here)
        self._notifier.send_email(
            customer_email,
            f"Order confirmed! Total charged: ${order.total:.2f}"
        )

        return order


# =============================================================================
# Tests
# =============================================================================

def run_tests():
    print("=" * 50)
    print("RUNNING TESTS")
    print("=" * 50)

    # --- Setup inventory ---
    inventory = Inventory()
    inventory.add_product(Product("Laptop", 999.99, 10))
    inventory.add_product(Product("Mouse",   29.99, 50))
    inventory.add_product(Product("Keyboard", 49.99, 30))

    receipt_printer = Receipt()

    # --- Test 1: Credit card + no discount ---
    print("\n[Test 1] Credit card, no discount")
    service = OrderService(
        inventory=inventory,
        payment_processor=CreditCardProcessor(),
        notifier=BasicNotifier(),
        discount=NoDiscount(),
    )
    order = service.place_order({"Laptop": 1, "Mouse": 2}, "alice@example.com")
    receipt_printer.print(order)
    assert round(order.total, 2) == round(999.99 + 29.99 * 2, 2), "Test 1 failed"
    print("  PASSED ✓")

    # --- Test 2: PayPal + 10% percentage discount ---
    print("\n[Test 2] PayPal, 10% discount")
    service2 = OrderService(
        inventory=inventory,
        payment_processor=PayPalProcessor(),
        notifier=FullNotifier(),
        discount=PercentageDiscount(10),
    )
    order2 = service2.place_order({"Keyboard": 1}, "bob@example.com")
    receipt_printer.print(order2)
    expected = round(49.99 * 0.9, 2)
    assert round(order2.total, 2) == expected, f"Test 2 failed: {order2.total} != {expected}"
    print("  PASSED ✓")

    # --- Test 3: Crypto + fixed $5 discount ---
    print("\n[Test 3] Crypto, $5 fixed discount")
    service3 = OrderService(
        inventory=inventory,
        payment_processor=CryptoProcessor(),
        notifier=BasicNotifier(),
        discount=FixedDiscount(5),
    )
    order3 = service3.place_order({"Mouse": 1}, "carol@example.com")
    receipt_printer.print(order3)
    expected3 = round(max(0, 29.99 - 5), 2)
    assert round(order3.total, 2) == expected3, f"Test 3 failed"
    print("  PASSED ✓")

    # --- Test 4: Out-of-stock raises error ---
    print("\n[Test 4] Out-of-stock raises ValueError")
    try:
        service.place_order({"Laptop": 999}, "hacker@example.com")
        print("  FAILED ✗ (should have raised ValueError)")
    except ValueError as e:
        print(f"  Caught expected error: {e}")
        print("  PASSED ✓")

    print("\n" + "=" * 50)
    print("ALL TESTS PASSED ✓")
    print("=" * 50)


# Uncomment the line below to run tests:
run_tests()
