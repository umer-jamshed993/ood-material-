"""
Week 3 Lab - Food Delivery App
Fully implemented solution following the 4-step OOD process.

STEP 1 — CLASSES FOUND (Noun technique):
  MenuItem, Restaurant, Customer, Order, DeliveryDriver

STEP 2 — RESPONSIBILITIES:
  MenuItem     → store item details (id, name, price)
  Restaurant   → manage menu, track incoming orders
  Customer     → store customer info and address
  Order        → hold items, calculate total, track status
  DeliveryDriver → accept/complete deliveries, update order status

STEP 3 — RELATIONSHIPS:
  Restaurant  <>──── MenuItem      COMPOSITION  (menu items owned by restaurant)
  Order       <>──── MenuItem      AGGREGATION  (items referenced, not owned)
  Order        ────> Customer      ASSOCIATION  (order knows its customer)
  Order        ────> Restaurant    ASSOCIATION  (order knows its restaurant)
  DeliveryDriver ──> Order         ASSOCIATION  (driver assigned to one order at a time)

STEP 4 — UML (text representation):
  ┌──────────────┐        ┌──────────────┐
  │  Restaurant  │◆───────│  MenuItem    │
  │─────────────-│  1..*  │──────────────│
  │ rest_id      │        │ item_id      │
  │ name         │        │ name         │
  │ menu[]       │        │ price        │
  │──────────────│        └──────────────┘
  │ add_menu_item│               ▲
  └──────┬───────┘               │ (aggregation)
         │ 1                     │ *
         │          ┌────────────┴──────┐
         │          │      Order        │
         └──────────│───────────────────│
              1     │ order_id          │
                    │ customer ─────────┼──> Customer
                    │ restaurant        │
                    │ items[]           │
                    │ status            │
                    │───────────────────│
                    │ add_item()        │
                    │ calculate_total() │
                    └────────┬──────────┘
                             │ 0..1
                    ┌────────┴──────────┐
                    │  DeliveryDriver   │
                    │───────────────────│
                    │ driver_id         │
                    │ name              │
                    │ current_order     │
                    │───────────────────│
                    │ accept_delivery() │
                    │ complete_delivery │
                    └───────────────────┘
"""

from typing import List, Optional


# ─────────────────────────────────────────────
# Core Domain Classes
# ─────────────────────────────────────────────

class MenuItem:
    """Represents a single item on a restaurant's menu."""
    def __init__(self, item_id: str, name: str, price: float):
        self.item_id = item_id
        self.name = name
        self.price = price

    def __repr__(self):
        return f"MenuItem({self.name}, ${self.price:.2f})"


class Restaurant:
    """A restaurant that offers a menu and accepts orders."""
    def __init__(self, rest_id: str, name: str):
        self.rest_id = rest_id
        self.name = name
        self.menu: List[MenuItem] = []
        self._orders: List["Order"] = []   # incoming orders

    def add_menu_item(self, item: MenuItem) -> None:
        """Add a MenuItem to this restaurant's menu."""
        self.menu.append(item)

    def receive_order(self, order: "Order") -> None:
        """Record an incoming order."""
        self._orders.append(order)

    def get_orders(self) -> List["Order"]:
        return list(self._orders)

    def find_item(self, item_id: str) -> Optional[MenuItem]:
        return next((i for i in self.menu if i.item_id == item_id), None)

    def __repr__(self):
        return f"Restaurant({self.name})"


class Customer:
    """A user who places orders."""
    def __init__(self, cust_id: str, name: str, address: str):
        self.cust_id = cust_id
        self.name = name
        self.address = address

    def __repr__(self):
        return f"Customer({self.name})"


class Order:
    """
    Represents a customer's order from a specific restaurant.
    Relationship: AGGREGATION with MenuItem (items exist independently).
    Status lifecycle: PLACED → PREPARING → OUT_FOR_DELIVERY → DELIVERED
    """
    def __init__(self, order_id: str, customer: Customer, restaurant: Restaurant):
        self.order_id = order_id
        self.customer = customer
        self.restaurant = restaurant
        self.items: List[MenuItem] = []
        self.status = "PLACED"

        # Notify restaurant of new order
        restaurant.receive_order(self)

    def add_item(self, item: MenuItem) -> None:
        """Add a MenuItem to this order."""
        self.items.append(item)

    def calculate_total(self) -> float:
        """Sum the price of all items in the order."""
        return sum(item.price for item in self.items)

    def __repr__(self):
        return (
            f"Order({self.order_id}, "
            f"{self.customer.name} → {self.restaurant.name}, "
            f"${self.calculate_total():.2f}, [{self.status}])"
        )


class DeliveryDriver:
    """A driver who picks up orders and delivers them to customers."""
    def __init__(self, driver_id: str, name: str):
        self.driver_id = driver_id
        self.name = name
        self.current_order: Optional[Order] = None

    def accept_delivery(self, order: Order) -> bool:
        """
        Assign this driver to the order.
        Returns False if the driver is already busy.
        Updates order status to OUT_FOR_DELIVERY.
        """
        if self.current_order is not None:
            print(f"  [Driver {self.name}] Already on a delivery — cannot accept.")
            return False
        self.current_order = order
        order.status = "OUT_FOR_DELIVERY"
        print(f"  [Driver {self.name}] Picked up {order.order_id} for {order.customer.name}")
        return True

    def complete_delivery(self) -> None:
        """
        Mark the current delivery as complete.
        Updates order status to DELIVERED and frees the driver.
        """
        if self.current_order is None:
            print(f"  [Driver {self.name}] No active delivery to complete.")
            return
        self.current_order.status = "DELIVERED"
        print(
            f"  [Driver {self.name}] Delivered {self.current_order.order_id} "
            f"to {self.current_order.customer.address}"
        )
        self.current_order = None

    def __repr__(self):
        busy = f"delivering {self.current_order.order_id}" if self.current_order else "free"
        return f"Driver({self.name}, {busy})"


# ─────────────────────────────────────────────
# TEST HARNESS (unchanged from skeleton)
# ─────────────────────────────────────────────
def run_tests():
    print("--- Testing Food Delivery System ---")

    # 1. Setup
    burger_joint = Restaurant("R1", "Bob's Burgers")
    burger = MenuItem("M1", "Cheeseburger", 8.99)
    fries  = MenuItem("M2", "Fries", 3.50)

    burger_joint.add_menu_item(burger)
    burger_joint.add_menu_item(fries)

    alice      = Customer("C1", "Alice", "123 Main St")
    driver_dan = DeliveryDriver("D1", "Dan")

    # 2. Place Order
    print("\n[1] Placing Order...")
    order1 = Order("O-100", alice, burger_joint)
    order1.add_item(burger)
    order1.add_item(fries)

    print(f"Order Total: ${order1.calculate_total():.2f}")
    assert abs(order1.calculate_total() - 12.49) < 0.01, "Total calculation failed!"

    # 3. Delivery Flow
    print("\n[2] Delivery Flow...")
    order1.status = "PREPARING"

    success = driver_dan.accept_delivery(order1)
    assert success == True,                          "Driver failed to accept delivery!"
    assert order1.status == "OUT_FOR_DELIVERY",      "Order status not updated!"

    driver_dan.complete_delivery()
    assert order1.status == "DELIVERED",             "Order status not updated on completion!"
    assert driver_dan.current_order is None,         "Driver should be free after delivery!"

    # 4. Extra edge-case: busy driver can't take second order
    print("\n[3] Edge case: busy driver...")
    pizza_place = Restaurant("R2", "Pizza Palace")
    pizza_place.add_menu_item(MenuItem("M3", "Margherita", 11.00))
    bob   = Customer("C2", "Bob", "456 Oak Ave")
    order2 = Order("O-101", bob, pizza_place)
    order2.add_item(pizza_place.menu[0])
    order2.status = "PREPARING"

    driver_dan2 = DeliveryDriver("D2", "Eve")
    driver_dan2.accept_delivery(order2)
    refused = driver_dan2.accept_delivery(order1)   # already busy
    assert refused == False, "Busy driver should return False"

    print("\n✅ All tests passed! Your OOD implementation is solid.")


if __name__ == "__main__":
    run_tests()
