# week1_ood_solutions.py
# Week 1 — Object Oriented Design: Full Solutions
# Covers L1 through L5 exercises
# ============================================================

# ============================================================
# L1 — Exercise 1.1: Spot the Design Smells (FIXED Manager)
# ============================================================
# SMELLS IN ORIGINAL Manager CLASS:
#   1. Rigidity   — changing one concern (e.g. email) forces edits to Manager
#   2. Fragility  — a bug in DB code can break hiring logic
#   3. Opacity    — a method called "hire" secretly does 5 different things
#   4. Immobility — can't reuse email/logging logic elsewhere
#
# FIX: Extract each concern into its own focused class (SRP).

import smtplib  # kept for illustration; actual send is stubbed


class EmailService:
    """Responsible ONLY for sending emails."""
    def send(self, sender: str, recipient: str, body: str):
        # In production: use smtplib / an email API
        print(f"  [Email] {sender} → {recipient}: {body}")


class Logger:
    """Responsible ONLY for writing log entries."""
    def log(self, message: str, filepath: str = "log.txt"):
        # In production: write to file or logging framework
        print(f"  [Log → {filepath}] {message}")


class TaxCalculator:
    """Responsible ONLY for tax calculations."""
    def annual_tax(self, salary: float, rate: float = 0.30) -> float:
        return salary * rate


class EmployeeRepository:
    """Responsible ONLY for DB persistence of employees."""
    def __init__(self, db_conn=None):
        self._conn = db_conn
        self._store: list[dict] = []  # in-memory fallback

    def save(self, name: str, salary: float):
        self._store.append({"name": name, "salary": salary})
        if self._conn:
            self._conn.execute(f"INSERT INTO emp VALUES ('{name}', {salary})")
        print(f"  [DB] Saved employee: {name}")

    def all(self) -> list[dict]:
        return list(self._store)


class Manager:
    """
    Responsible ONLY for hiring logic.
    Delegates email, logging, tax, and DB to focused collaborators.
    """
    def __init__(
        self,
        repo: EmployeeRepository,
        email_service: EmailService,
        logger: Logger,
        tax_calc: TaxCalculator,
    ):
        self._repo = repo
        self._email = email_service
        self._logger = logger
        self._tax = tax_calc

    def hire(self, name: str, salary: float):
        self._repo.save(name, salary)
        self._email.send("hr@co.com", "ceo@co.com", f"New hire: {name}")
        self._logger.log(f"Hired {name}")
        tax = self._tax.annual_tax(salary)
        print(f"  Annual tax liability for {name}: ${tax:,.2f}")


# ============================================================
# L1 — Exercise 1.2: Invoice Redesign (SRP split)
# ============================================================
# Original Invoice did: calculate, tax, PDF, email, DB, print
# Each class below has ONE reason to change.

class InvoiceCalculator:
    """Calculates totals and applies tax."""
    def total(self, items: list[dict]) -> float:
        return sum(i["price"] * i["qty"] for i in items)

    def total_with_tax(self, items: list[dict], rate: float) -> float:
        return self.total(items) * (1 + rate)


class InvoicePDFGenerator:
    """Generates PDF representation of an invoice."""
    def generate(self, customer: str, items: list[dict], total: float) -> str:
        # In production: use ReportLab or WeasyPrint
        return f"[PDF] Invoice for {customer} — Total: ${total:.2f}"


class InvoiceEmailSender:
    """Sends an invoice to a recipient."""
    def send(self, recipient: str, pdf_content: str):
        print(f"  [Email → {recipient}] {pdf_content}")


class InvoiceRepository:
    """Persists invoices to a data store."""
    def __init__(self):
        self._store: list[dict] = []

    def save(self, customer: str, total: float):
        self._store.append({"customer": customer, "total": total})
        print(f"  [DB] Invoice saved for {customer}")


class InvoicePrinter:
    """Prints invoice summary to console."""
    def print_summary(self, customer: str, total: float):
        print(f"  Invoice for {customer}: ${total:.2f}")


# ============================================================
# L2 — Exercise 2.1: Online Library System Classes
# ============================================================

class Member:
    """Library member who can borrow/reserve books."""
    MAX_LOANS = 3

    def __init__(self, member_id: str, name: str, email: str):
        self.member_id = member_id
        self.name = name
        self.email = email
        self._loans: list["Loan"] = []
        self._fines: float = 0.0

    def borrow(self, copy: "BookCopy", loan_period_days: int = 14) -> "Loan":
        if len(self._loans) >= self.MAX_LOANS:
            raise ValueError(f"{self.name} has reached the borrowing limit.")
        loan = Loan(self, copy, loan_period_days)
        self._loans.append(loan)
        copy.mark_borrowed()
        return loan

    def return_book(self, loan: "Loan"):
        fine = loan.close()
        self._fines += fine
        self._loans.remove(loan)

    def reserve(self, book: "Book") -> "Reservation":
        return Reservation(self, book)

    def outstanding_fines(self) -> float:
        return self._fines

    def __repr__(self):
        return f"Member({self.name})"


class Book:
    """Represents a title (may have multiple copies)."""
    def __init__(self, isbn: str, title: str, author: str):
        self.isbn = isbn
        self.title = title
        self.author = author
        self._copies: list["BookCopy"] = []

    def add_copy(self, copy: "BookCopy"):
        self._copies.append(copy)

    def available_copies(self) -> list["BookCopy"]:
        return [c for c in self._copies if c.is_available()]

    def __repr__(self):
        return f"Book({self.title} by {self.author})"


class BookCopy:
    """A physical copy of a Book."""
    def __init__(self, copy_id: str, book: "Book"):
        self.copy_id = copy_id
        self.book = book
        self._available = True

    def is_available(self) -> bool:
        return self._available

    def mark_borrowed(self):
        self._available = False

    def mark_returned(self):
        self._available = True


import datetime

class Loan:
    """Tracks one borrowing transaction."""
    FINE_PER_DAY = 0.50

    def __init__(self, member: Member, copy: BookCopy, period_days: int):
        self.member = member
        self.copy = copy
        self.borrowed_on = datetime.date.today()
        self.due_date = self.borrowed_on + datetime.timedelta(days=period_days)
        self.returned_on: datetime.date | None = None

    def close(self) -> float:
        """Mark as returned; return any fine owed."""
        self.returned_on = datetime.date.today()
        self.copy.mark_returned()
        overdue = (self.returned_on - self.due_date).days
        return max(0, overdue) * self.FINE_PER_DAY

    def days_until_due(self) -> int:
        return (self.due_date - datetime.date.today()).days


class Reservation:
    """A member's place in the queue for a fully borrowed book."""
    def __init__(self, member: Member, book: Book):
        self.member = member
        self.book = book
        self.reserved_on = datetime.date.today()

    def __repr__(self):
        return f"Reservation({self.member.name} → {self.book.title})"


class Librarian:
    """Can manage the catalogue and view all loans."""
    def __init__(self, name: str):
        self.name = name

    def add_book(self, catalogue: list[Book], book: Book):
        catalogue.append(book)
        print(f"  [Catalogue] Added: {book}")

    def remove_book(self, catalogue: list[Book], book: Book):
        catalogue.remove(book)
        print(f"  [Catalogue] Removed: {book}")

    def view_loans(self, loans: list[Loan]):
        print(f"\n  === All Loans ===")
        for loan in loans:
            print(f"    {loan.member.name} borrowed '{loan.copy.book.title}' — due {loan.due_date}")


class EmailReminder:
    """Sends due-date reminder emails (ISP: email only)."""
    REMINDER_DAYS = 3

    def send_reminders(self, loans: list[Loan]):
        for loan in loans:
            if 0 <= loan.days_until_due() <= self.REMINDER_DAYS:
                print(
                    f"  [Reminder → {loan.member.email}] "
                    f"'{loan.copy.book.title}' is due on {loan.due_date}"
                )


# ============================================================
# L2 — Exercise 2.2: Class / Attribute / Neither Classification
# ============================================================
# CLASS         : User, ShoppingCart, Product, Order, PaymentMethod,
#                 Address, Discount/Coupon, Receipt, Store
# ATTRIBUTE     : Name, Email, Password, Price, Color, Category,
#                 Date, CreditCardNumber, Tax, Currency
# NEITHER       : (none in this list — all fit above buckets)
#
# (No runnable code needed — this is a design analysis answer.)


# ============================================================
# L3 — Exercise 3.1: CRC Cards → Python classes
# ============================================================

class Student:
    """
    CRC — Responsibilities:
      • Maintain profile (name, GPA)
      • Track enrolled courses
      • Check eligibility to register
    Collaborators: Course, Registration
    """
    def __init__(self, student_id: str, name: str):
        self.student_id = student_id
        self.name = name
        self.gpa: float = 0.0
        self._courses: list["Course"] = []

    def enroll(self, course: "Course"):
        self._courses.append(course)

    def is_eligible(self) -> bool:
        return self.gpa >= 2.0  # simple rule

    def __repr__(self):
        return f"Student({self.name}, GPA={self.gpa})"


class Course:
    """
    CRC — Responsibilities:
      • Store course details (code, name, credits, capacity)
      • Track enrolled students
      • Report available seats
    Collaborators: Student, Registration
    """
    def __init__(self, code: str, name: str, capacity: int):
        self.code = code
        self.name = name
        self.capacity = capacity
        self._enrolled: list[Student] = []

    def has_space(self) -> bool:
        return len(self._enrolled) < self.capacity

    def add_student(self, student: Student):
        if not self.has_space():
            raise ValueError(f"Course {self.code} is full")
        self._enrolled.append(student)

    def enrolled_count(self) -> int:
        return len(self._enrolled)

    def __repr__(self):
        return f"Course({self.code}: {self.name})"


class Registration:
    """
    CRC — Responsibilities:
      • Validate and process enrolment requests
      • Prevent duplicate registrations
      • Record registration date
    Collaborators: Student, Course
    """
    def __init__(self):
        self._records: list[dict] = []

    def register(self, student: Student, course: Course):
        if not student.is_eligible():
            raise ValueError(f"{student.name} is not eligible to register")
        if not course.has_space():
            raise ValueError(f"{course.code} is full")
        # Prevent duplicates
        for r in self._records:
            if r["student"] == student and r["course"] == course:
                raise ValueError("Already registered")
        course.add_student(student)
        student.enroll(course)
        self._records.append({
            "student": student,
            "course": course,
            "date": datetime.date.today(),
        })
        print(f"  Registered {student.name} → {course.name}")


# ============================================================
# L3 — Exercise 3.2: Responsibility Audit
# ============================================================
# | Behaviour                  | Assigned   | Correct? | Better home        |
# |----------------------------|------------|----------|--------------------|
# | calculate_tax()            | Order      | NO       | TaxService         |
# | send_confirmation_email()  | Order      | NO       | EmailService       |
# | check_stock_level()        | Product    | YES      | —                  |
# | format_as_pdf()            | Invoice    | NO       | PDFGenerator       |
# | validate_credit_card()     | Customer   | NO       | PaymentValidator   |
# | apply_discount()           | Cart       | YES      | —                  |


# ============================================================
# L4 — Exercise 4.1: Relationship Classification (answers)
# ============================================================
# Car      ↔ Engine       → COMPOSITION   (engine destroyed with car)
# University ↔ Student    → ASSOCIATION   (student exists independently)
# Order    ↔ OrderItem    → COMPOSITION   (items don't exist without order)
# Player   ↔ Game         → ASSOCIATION   (player can exist without a game)
# Document ↔ Page         → COMPOSITION   (pages don't exist without document)
# Team     ↔ Employee     → AGGREGATION   (employee survives team dissolution)
# House    ↔ Room         → COMPOSITION   (rooms don't exist without house)
# Bank     ↔ Account      → AGGREGATION   (accounts can be transferred)


# ============================================================
# L4 — Exercise 4.2a: Composition — Order owns OrderItems
# ============================================================

class OrderItem:
    def __init__(self, product_name: str, qty: int, price: float):
        self.product_name = product_name
        self.qty = qty
        self.price = price

    def subtotal(self) -> float:
        return self.qty * self.price

    def __repr__(self):
        return f"OrderItem({self.product_name} x{self.qty} @ ${self.price:.2f})"


class Order:
    def __init__(self, order_id: str):
        self.order_id = order_id
        # Composition: items are CREATED inside Order
        self._items: list[OrderItem] = []

    def add_item(self, product_name: str, qty: int, price: float):
        self._items.append(OrderItem(product_name, qty, price))

    def total(self) -> float:
        return sum(item.subtotal() for item in self._items)

    def __repr__(self):
        return f"Order({self.order_id}, total=${self.total():.2f})"


# ============================================================
# L4 — Exercise 4.2b: Aggregation — Department has Employees
# ============================================================

class Employee:
    def __init__(self, name: str, employee_id: str):
        self.name = name
        self.employee_id = employee_id

    def __repr__(self):
        return f"Employee({self.name}, id={self.employee_id})"


class Department:
    def __init__(self, name: str):
        self.name = name
        # Aggregation: employees are PASSED IN, not created here
        self._employees: list[Employee] = []

    def add_employee(self, employee: Employee):
        self._employees.append(employee)

    def remove_employee(self, employee_id: str):
        self._employees = [e for e in self._employees if e.employee_id != employee_id]

    def list_employees(self) -> list[Employee]:
        return list(self._employees)

    def __repr__(self):
        return f"Department({self.name}, {len(self._employees)} employees)"


# ============================================================
# L5 — Lab: Hospital Appointment System
# ============================================================

class Patient:
    """Registers, books, cancels, and reschedules appointments."""
    def __init__(self, patient_id: str, name: str, dob: str, contact: str):
        self.patient_id = patient_id
        self.name = name
        self.dob = dob
        self.contact = contact
        self.medical_record = MedicalRecord(self)

    def book_appointment(
        self, doctor: "Doctor", date: str, time: str
    ) -> "Appointment":
        if not doctor.is_available(date, time):
            raise ValueError(f"Dr. {doctor.name} is not available at {date} {time}")
        appt = Appointment(self, doctor, date, time)
        doctor.add_appointment(appt)
        return appt

    def cancel_appointment(self, appt: "Appointment"):
        appt.cancel()

    def reschedule_appointment(
        self, appt: "Appointment", new_date: str, new_time: str
    ):
        appt.reschedule(new_date, new_time)

    def __repr__(self):
        return f"Patient({self.name})"


class MedicalRecord:
    """Stores medical notes for a patient. Composition with Patient."""
    def __init__(self, patient: Patient):
        self.patient = patient
        self._notes: list[dict] = []

    def add_note(self, doctor: "Doctor", note: str):
        self._notes.append({
            "doctor": doctor.name,
            "note": note,
            "date": str(datetime.date.today()),
        })

    def get_notes(self) -> list[dict]:
        return list(self._notes)


class HospitalDepartment:
    """Hospital department (e.g. Cardiology). Aggregates Doctors."""
    def __init__(self, name: str):
        self.name = name
        self._doctors: list["Doctor"] = []

    def add_doctor(self, doctor: "Doctor"):
        self._doctors.append(doctor)

    def remove_doctor(self, doctor: "Doctor"):
        self._doctors.remove(doctor)

    def list_doctors(self) -> list["Doctor"]:
        return list(self._doctors)

    def __repr__(self):
        return f"HospitalDepartment({self.name})"


class Doctor:
    """Belongs to a Department; manages schedule and appointments."""
    def __init__(self, doctor_id: str, name: str, department: Department):
        self.doctor_id = doctor_id
        self.name = name
        self.department = department
        self._schedule: set[tuple[str, str]] = set()   # (date, time) slots
        self._appointments: list["Appointment"] = []

    def add_slot(self, date: str, time: str):
        self._schedule.add((date, time))

    def is_available(self, date: str, time: str) -> bool:
        return (date, time) in self._schedule

    def add_appointment(self, appt: "Appointment"):
        self._schedule.discard((appt.date, appt.time))
        self._appointments.append(appt)

    def complete_appointment(self, appt: "Appointment", note: str):
        appt.complete()
        appt.patient.medical_record.add_note(self, note)

    def __repr__(self):
        return f"Doctor({self.name}, {self.department.name})"


class Appointment:
    """One scheduled meeting between a Patient and a Doctor."""
    PENDING = "pending"
    COMPLETED = "completed"
    CANCELLED = "cancelled"

    def __init__(self, patient: Patient, doctor: Doctor, date: str, time: str):
        self.patient = patient
        self.doctor = doctor
        self.date = date
        self.time = time
        self.status = self.PENDING
        self._penalty: float = 0.0

    def cancel(self):
        self.status = self.CANCELLED
        # Return the slot to doctor's schedule
        self.doctor.add_slot(self.date, self.time)

    def reschedule(self, new_date: str, new_time: str):
        self.doctor.add_slot(self.date, self.time)
        if not self.doctor.is_available(new_date, new_time):
            raise ValueError("New slot not available")
        self.date = new_date
        self.time = new_time
        self.doctor.add_appointment(self)

    def complete(self):
        self.status = self.COMPLETED

    def record_no_show(self, penalty: float = 20.0):
        self._penalty = penalty
        print(f"  [Penalty] ${penalty:.2f} recorded for {self.patient.name}")

    def __repr__(self):
        return (
            f"Appointment({self.patient.name} ↔ Dr.{self.doctor.name} "
            f"on {self.date} at {self.time} [{self.status}])"
        )


class HospitalEmailReminder:
    """Sends appointment reminders 24 hours before (ISP: email only)."""
    def send_reminder(self, appt: "Appointment"):
        print(
            f"  [Reminder → {appt.patient.contact}] "
            f"Reminder: appointment with Dr. {appt.doctor.name} "
            f"on {appt.date} at {appt.time}"
        )


class Receptionist:
    """Views and manages appointments; searches patients."""
    def __init__(self, name: str):
        self.name = name

    def view_appointments_for_day(
        self, appointments: list[Appointment], date: str
    ):
        print(f"\n  === Appointments on {date} ===")
        day_appts = [a for a in appointments if a.date == date]
        for a in day_appts:
            print(f"    {a}")
        if not day_appts:
            print("    (none)")

    def search_patient(
        self, patients: list[Patient], query: str
    ) -> list[Patient]:
        q = query.lower()
        return [
            p for p in patients
            if q in p.name.lower() or q == p.patient_id.lower()
        ]

    def assign_patient_to_doctor(
        self, patient: Patient, doctor: Doctor, date: str, time: str
    ) -> Appointment:
        return patient.book_appointment(doctor, date, time)


# ============================================================
# RUN ALL TESTS / DEMOS
# ============================================================

def run_tests():
    print("\n" + "=" * 60)
    print("  WEEK 1 OOD — ALL EXERCISES DEMO")
    print("=" * 60)

    # --- L1: Manager refactored ---
    print("\n[L1] Refactored Manager")
    repo = EmployeeRepository()
    mgr = Manager(repo, EmailService(), Logger(), TaxCalculator())
    mgr.hire("Alice", 80_000)
    mgr.hire("Bob", 95_000)

    # --- L1: Invoice split ---
    print("\n[L1] Invoice split into focused classes")
    items = [{"price": 100, "qty": 2}, {"price": 50, "qty": 1}]
    calc = InvoiceCalculator()
    total = calc.total_with_tax(items, 0.15)
    pdf = InvoicePDFGenerator().generate("Acme Corp", items, total)
    InvoiceEmailSender().send("acme@corp.com", pdf)
    InvoiceRepository().save("Acme Corp", total)
    InvoicePrinter().print_summary("Acme Corp", total)

    # --- L2: Library system ---
    print("\n[L2] Library System")
    book = Book("978-0-13-468599-1", "Clean Code", "Robert C. Martin")
    copy1 = BookCopy("C001", book)
    copy2 = BookCopy("C002", book)
    book.add_copy(copy1)
    book.add_copy(copy2)
    alice = Member("M001", "Alice", "alice@lib.org")
    loan = alice.borrow(copy1)
    print(f"  {alice} borrowed '{copy1.book.title}' — due {loan.due_date}")
    print(f"  Available copies: {len(book.available_copies())}")

    # --- L3: Student Registration ---
    print("\n[L3] Student Registration System")
    s1 = Student("S001", "Carol")
    s1.gpa = 3.5
    c1 = Course("CS101", "Intro to Python", capacity=30)
    reg = Registration()
    reg.register(s1, c1)

    # --- L4: Order (Composition) ---
    print("\n[L4] Order Composition")
    order = Order("ORD-001")
    order.add_item("Laptop", 1, 999.99)
    order.add_item("Mouse", 2, 29.99)
    print(f"  {order}")

    # --- L4: Department (Aggregation) ---
    print("\n[L4] Department Aggregation")
    dept = Department("Engineering")
    e1 = Employee("Dave", "E001")
    e2 = Employee("Eve", "E002")
    dept.add_employee(e1)
    dept.add_employee(e2)
    print(f"  {dept}")
    dept.remove_employee("E001")
    print(f"  After removing Dave: {dept}")
    print(f"  Dave still exists: {e1}")  # Aggregation: Dave survives

    # --- L5: Hospital System ---
    print("\n[L5] Hospital Appointment System")
    cardio = HospitalDepartment("Cardiology")
    dr_smith = Doctor("D001", "Smith", cardio)
    cardio.add_doctor(dr_smith)
    dr_smith.add_slot("2026-07-01", "09:00")
    dr_smith.add_slot("2026-07-01", "10:00")

    patient_john = Patient("P001", "John", "1990-05-10", "john@email.com")
    appt = patient_john.book_appointment(dr_smith, "2026-07-01", "09:00")
    print(f"  Booked: {appt}")

    HospitalEmailReminder().send_reminder(appt)

    dr_smith.complete_appointment(appt, "Patient in good health. Follow-up in 6 months.")
    print(f"  Status: {appt.status}")
    print(f"  Medical notes: {patient_john.medical_record.get_notes()}")

    receptionist = Receptionist("Sarah")
    all_patients = [patient_john]
    results = receptionist.search_patient(all_patients, "john")
    print(f"  Search 'john': {results}")
    receptionist.view_appointments_for_day([appt], "2026-07-01")

    print("\n" + "=" * 60)
    print("  ALL DEMOS COMPLETE ✓")
    print("=" * 60)


run_tests()
