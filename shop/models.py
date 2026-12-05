from decimal import Decimal

from django.db import models
from django.db.models import Q
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator
from django.utils import timezone


# ==========================================================
# PRODUCT MANAGEMENT
# ==========================================================

class Product(models.Model):

    name = models.CharField(max_length=200)

    sku = models.CharField(
        max_length=100,
        unique=True,
        blank=True,
        null=True
    )

    category = models.CharField(
        max_length=100,
        blank=True
    )

    # Retained temporarily for compatibility with old records.
    # Inventory will not be used in the new billing system.
    stock_quantity = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0,
        validators=[MinValueValidator(Decimal("0"))]
    )

    average_cost = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0,
        validators=[MinValueValidator(Decimal("0"))]
    )

    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=Q(stock_quantity__gte=0),
                name="product_stock_nonnegative"
            ),
            models.CheckConstraint(
                condition=Q(average_cost__gte=0),
                name="product_cost_nonnegative"
            ),
        ]

    def __str__(self):
        return self.name


# ==========================================================
# CUSTOMER MANAGEMENT
# ==========================================================

class Customer(models.Model):

    name = models.CharField(max_length=200)

    phone = models.CharField(
        max_length=30,
        blank=True
    )

    email = models.EmailField(blank=True)

    address = models.TextField(blank=True)

    notes = models.TextField(blank=True)

    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


# ==========================================================
# QUOTATION MANAGEMENT
# ==========================================================

class Quotation(models.Model):

    class Status(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        SENT = "SENT", "Sent"
        ACCEPTED = "ACCEPTED", "Accepted"
        REJECTED = "REJECTED", "Rejected"
        CONVERTED = "CONVERTED", "Converted to Bill"
        EXPIRED = "EXPIRED", "Expired"

    number = models.CharField(
        max_length=30,
        unique=True,
        null=True,
        blank=True
    )

    customer = models.ForeignKey(
        Customer,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="quotations"
    )

    customer_name = models.CharField(
        max_length=200,
        blank=True
    )

    customer_phone = models.CharField(
        max_length=30,
        blank=True
    )

    customer_address = models.TextField(
        blank=True
    )

    quotation_date = models.DateField(
        default=timezone.localdate
    )

    valid_until = models.DateField(
        null=True,
        blank=True
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.DRAFT
    )

    discount_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[MinValueValidator(Decimal("0"))]
    )

    tax_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[MinValueValidator(Decimal("0"))]
    )

    notes = models.TextField(blank=True)

    converted_bill = models.OneToOneField(
        "Bill",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="source_quotation"
    )

    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_quotations"
    )

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    def save(self, *args, **kwargs):

        super().save(*args, **kwargs)

        if not self.number:
            self.number = f"QT-{self.pk:06d}"

            super().save(
                update_fields=["number"]
            )

    @property
    def subtotal(self):

        return sum(
            (
                item.line_total
                for item in self.items.all()
            ),
            Decimal("0.00")
        )

    @property
    def total(self):

        return (
            self.subtotal
            - self.discount_amount
            + self.tax_amount
        )

    def __str__(self):

        return self.number or f"Quotation #{self.pk}"


class QuotationItem(models.Model):

    quotation = models.ForeignKey(
        Quotation,
        on_delete=models.CASCADE,
        related_name="items"
    )

    # Null means this is a custom product.
    product = models.ForeignKey(
        Product,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="quotation_items"
    )

    # Snapshot fields preserve historical document information.
    product_name = models.CharField(
        max_length=200
    )

    sku = models.CharField(
        max_length=100,
        blank=True
    )

    description = models.CharField(
        max_length=500,
        blank=True
    )

    quantity = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01"))]
    )

    unit_price = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0"))]
    )

    @property
    def line_total(self):

        return self.quantity * self.unit_price

    def __str__(self):

        return f"{self.product_name} - Quotation"


# ==========================================================
# SALES BILL MANAGEMENT
# ==========================================================

class Bill(models.Model):

    class Status(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        COMPLETED = "COMPLETED", "Completed"
        VOID = "VOID", "Void"

    number = models.CharField(
        max_length=30,
        unique=True,
        null=True,
        blank=True
    )

    customer = models.ForeignKey(
        Customer,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="bills"
    )

    customer_name = models.CharField(
        max_length=200,
        blank=True
    )

    customer_phone = models.CharField(
        max_length=30,
        blank=True
    )

    customer_address = models.TextField(
        blank=True
    )

    bill_date = models.DateTimeField(
        default=timezone.now
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.DRAFT
    )

    discount_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[MinValueValidator(Decimal("0"))]
    )

    tax_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[MinValueValidator(Decimal("0"))]
    )

    notes = models.TextField(blank=True)

    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_bills"
    )

    created_at = models.DateTimeField(auto_now_add=True)

    completed_at = models.DateTimeField(
        null=True,
        blank=True
    )

    def save(self, *args, **kwargs):

        super().save(*args, **kwargs)

        if not self.number:
            self.number = f"INV-{self.pk:06d}"

            super().save(
                update_fields=["number"]
            )

    @property
    def subtotal(self):

        return sum(
            (
                item.line_total
                for item in self.items.all()
            ),
            Decimal("0.00")
        )

    @property
    def total(self):

        return (
            self.subtotal
            - self.discount_amount
            + self.tax_amount
        )

    @property
    def amount_paid(self):

        return sum(
            (
                payment.amount
                for payment in self.payments.all()
            ),
            Decimal("0.00")
        )

    @property
    def balance(self):

        return self.total - self.amount_paid

    @property
    def payment_status(self):

        if self.amount_paid <= 0:
            return "UNPAID"

        if self.amount_paid < self.total:
            return "PARTIALLY PAID"

        if self.amount_paid == self.total:
            return "PAID"

        return "OVERPAID"

    def __str__(self):

        return self.number or f"Bill #{self.pk}"


class BillItem(models.Model):

    bill = models.ForeignKey(
        Bill,
        on_delete=models.CASCADE,
        related_name="items"
    )

    # Null means this is a custom product.
    product = models.ForeignKey(
        Product,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="bill_items"
    )

    product_name = models.CharField(
        max_length=200
    )

    sku = models.CharField(
        max_length=100,
        blank=True
    )

    description = models.CharField(
        max_length=500,
        blank=True
    )

    quantity = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01"))]
    )

    unit_price = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0"))]
    )

    @property
    def line_total(self):

        return self.quantity * self.unit_price

    def __str__(self):

        return f"{self.product_name} - Bill"


# ==========================================================
# PAYMENT MANAGEMENT
# ==========================================================

class Payment(models.Model):

    class Method(models.TextChoices):
        CASH = "CASH", "Cash"
        ONLINE = "ONLINE", "Online"

    bill = models.ForeignKey(
        Bill,
        on_delete=models.PROTECT,
        related_name="payments"
    )

    amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01"))]
    )

    payment_method = models.CharField(
        max_length=10,
        choices=Method.choices
    )

    payment_date = models.DateTimeField(
        default=timezone.now
    )

    # Used when payment_method is ONLINE.
    service_name = models.CharField(
        max_length=100,
        blank=True
    )

    # Customer account or mobile number from which payment was sent.
    paid_from_account = models.CharField(
        max_length=100,
        blank=True
    )

    transaction_reference = models.CharField(
        max_length=150,
        blank=True
    )

    notes = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):

        return (
            f"{self.bill.number} - "
            f"{self.amount} - "
            f"{self.get_payment_method_display()}"
        )


# ==========================================================
# AUDIT HISTORY
# ==========================================================

class AuditHistory(models.Model):

    user = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )

    action = models.CharField(
        max_length=100
    )

    description = models.TextField()

    model_name = models.CharField(
        max_length=100,
        blank=True
    )

    object_id = models.CharField(
        max_length=100,
        blank=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    def __str__(self):

        return self.action


# ==========================================================
# LEGACY MODELS
# Retained temporarily for safe database transition.
# These will not be used in the new application workflow.
# ==========================================================

class Supplier(models.Model):

    name = models.CharField(max_length=200)

    phone = models.CharField(max_length=30, blank=True)

    email = models.EmailField(blank=True)

    address = models.TextField(blank=True)

    notes = models.TextField(blank=True)

    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


class Purchase(models.Model):

    class Status(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        POSTED = "POSTED", "Posted"
        REVERSED = "REVERSED", "Reversed"

    supplier = models.ForeignKey(
        Supplier,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="purchases"
    )

    supplier_name = models.CharField(
        max_length=200,
        blank=True
    )

    purchase_date = models.DateTimeField(
        default=timezone.now
    )

    notes = models.TextField(blank=True)

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.DRAFT
    )

    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_purchases"
    )

    created_at = models.DateTimeField(auto_now_add=True)

    posted_at = models.DateTimeField(
        null=True,
        blank=True
    )

    def __str__(self):
        return f"Purchase #{self.id}"


class PurchaseItem(models.Model):

    purchase = models.ForeignKey(
        Purchase,
        on_delete=models.PROTECT,
        related_name="items"
    )

    product = models.ForeignKey(
        Product,
        on_delete=models.PROTECT,
        related_name="purchase_items"
    )

    quantity = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01"))]
    )

    unit_cost = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0"))]
    )

    def __str__(self):
        return f"{self.product.name} - Purchase"


class Sale(models.Model):

    class Status(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        POSTED = "POSTED", "Posted"
        REVERSED = "REVERSED", "Reversed"

    customer = models.ForeignKey(
        Customer,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="sales"
    )

    customer_name = models.CharField(
        max_length=200,
        blank=True
    )

    sale_date = models.DateTimeField(
        default=timezone.now
    )

    notes = models.TextField(blank=True)

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.DRAFT
    )

    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_sales"
    )

    created_at = models.DateTimeField(auto_now_add=True)

    posted_at = models.DateTimeField(
        null=True,
        blank=True
    )

    def __str__(self):
        return f"Sale #{self.id}"


class SaleItem(models.Model):

    sale = models.ForeignKey(
        Sale,
        on_delete=models.PROTECT,
        related_name="items"
    )

    product = models.ForeignKey(
        Product,
        on_delete=models.PROTECT,
        related_name="sale_items"
    )

    quantity = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01"))]
    )

    selling_price = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0"))]
    )

    cost_snapshot = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0"))]
    )

    def __str__(self):
        return f"{self.product.name} - Sale"


class StockMovement(models.Model):

    MOVEMENT_TYPES = [
        ("PURCHASE", "Purchase"),
        ("SALE", "Sale"),
        ("ADJUSTMENT", "Adjustment"),
        ("REVERSAL", "Reversal"),
    ]

    product = models.ForeignKey(
        Product,
        on_delete=models.PROTECT,
        related_name="stock_movements"
    )

    movement_type = models.CharField(
        max_length=20,
        choices=MOVEMENT_TYPES
    )

    quantity_change = models.DecimalField(
        max_digits=12,
        decimal_places=2
    )

    purchase = models.ForeignKey(
        Purchase,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="stock_movements"
    )

    sale = models.ForeignKey(
        Sale,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="stock_movements"
    )

    reference = models.CharField(
        max_length=100,
        blank=True
    )

    created_at = models.DateTimeField(auto_now_add=True)

    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )

    reverses = models.ForeignKey(
        "self",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="reversal_entries"
    )

    def __str__(self):
        return f"{self.product.name} - {self.movement_type}"