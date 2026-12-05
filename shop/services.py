from decimal import Decimal, InvalidOperation

from django.db import transaction
from django.utils import timezone
from django.core.exceptions import ValidationError

from .models import (
    Product,
    Purchase,
    Sale,
    StockMovement,
    AuditHistory,
    Quotation,
    Bill,
    BillItem,
    Payment,
)


# ==========================================================
# COMMON CONSTANTS
# ==========================================================

ZERO = Decimal("0.00")
CENT = Decimal("0.01")


# ==========================================================
# COMMON HELPERS
# ==========================================================

def get_valid_user(user):
    """
    Return an authenticated user or None.
    """

    if user and getattr(user, "is_authenticated", False):
        return user

    return None


def record_audit(
    action,
    description,
    model_name,
    object_id,
    user=None,
):
    """
    Record important system activities.
    """

    AuditHistory.objects.create(
        user=get_valid_user(user),
        action=action,
        description=description,
        model_name=model_name,
        object_id=str(object_id),
    )


def validate_document_items(document):
    """
    Validate quotation or bill items.
    """

    items = list(document.items.all())

    if not items:
        raise ValidationError(
            "A document must contain at least one item."
        )

    for item in items:

        if item.quantity <= ZERO:
            raise ValidationError(
                f"Invalid quantity for {item.product_name}."
            )

        if item.unit_price < ZERO:
            raise ValidationError(
                f"Invalid unit price for {item.product_name}."
            )

        if not item.product_name.strip():
            raise ValidationError(
                "Every item must have a product name."
            )

    return items


def validate_document_amounts(document):
    """
    Validate discounts, taxes and final document total.
    """

    if document.discount_amount < ZERO:
        raise ValidationError(
            "Discount cannot be negative."
        )

    if document.tax_amount < ZERO:
        raise ValidationError(
            "Tax cannot be negative."
        )

    if document.discount_amount > document.subtotal:
        raise ValidationError(
            "Discount cannot exceed the subtotal."
        )

    if document.total < ZERO:
        raise ValidationError(
            "Document total cannot be negative."
        )


# ==========================================================
# QUOTATION SERVICES
# ==========================================================

@transaction.atomic
def validate_quotation(quotation_id, user=None):
    """
    Validate a quotation before processing it.
    """

    quotation = Quotation.objects.select_for_update().get(
        pk=quotation_id
    )

    if quotation.status in [
        Quotation.Status.REJECTED,
        Quotation.Status.CONVERTED,
    ]:
        raise ValidationError(
            "This quotation cannot be processed."
        )

    if (
        quotation.valid_until
        and quotation.valid_until < timezone.localdate()
    ):
        raise ValidationError(
            "This quotation has expired."
        )

    validate_document_items(quotation)
    validate_document_amounts(quotation)

    return quotation


# ==========================================================
# BILL SERVICES
# ==========================================================

@transaction.atomic
def complete_bill(bill_id, user=None):
    """
    Complete a draft bill.

    A completed bill becomes a confirmed sale.
    """

    bill = Bill.objects.select_for_update().get(
        pk=bill_id
    )

    if bill.status != Bill.Status.DRAFT:
        raise ValidationError(
            "Only draft bills can be completed."
        )

    validate_document_items(bill)
    validate_document_amounts(bill)

    bill.status = Bill.Status.COMPLETED
    bill.completed_at = timezone.now()

    bill.save(
        update_fields=[
            "status",
            "completed_at",
        ]
    )

    record_audit(
        action="BILL_COMPLETED",
        description=(
            f"Bill {bill.number} completed successfully. "
            f"Total: {bill.total}"
        ),
        model_name="Bill",
        object_id=bill.pk,
        user=user,
    )

    return bill


# ==========================================================
# PAYMENT SERVICES
# ==========================================================

@transaction.atomic
def record_payment(
    bill_id,
    amount,
    payment_method,
    user=None,
    payment_date=None,
    service_name="",
    paid_from_account="",
    transaction_reference="",
    notes="",
):
    """
    Record a payment against a completed bill.

    Supports cash and online payments.

    Prevents:
    - Payments against draft bills.
    - Payments against void bills.
    - Zero or negative payments.
    - Payments exceeding the remaining balance.
    - Online payments without transaction details.
    """

    bill = Bill.objects.select_for_update().get(
        pk=bill_id
    )

    if bill.status != Bill.Status.COMPLETED:
        raise ValidationError(
            "Payments can only be recorded against completed bills."
        )

    # Validate payment amount.
    try:
        amount = Decimal(str(amount))
    except (InvalidOperation, TypeError, ValueError):
        raise ValidationError(
            "Please enter a valid payment amount."
        )

    if not amount.is_finite():
        raise ValidationError(
            "Payment amount must be a valid number."
        )

    if amount <= ZERO:
        raise ValidationError(
            "Payment amount must be greater than zero."
        )

    if amount != amount.quantize(CENT):
        raise ValidationError(
            "Payment amount can have a maximum of two decimal places."
        )

    # Read valid payment methods directly from model choices.
    valid_methods = {
        value
        for value, label in
        Payment._meta.get_field("payment_method").choices
    }

    if payment_method not in valid_methods:
        raise ValidationError(
            "Please select a valid payment method."
        )

    service_name = (service_name or "").strip()
    paid_from_account = (paid_from_account or "").strip()
    transaction_reference = (
        transaction_reference or ""
    ).strip()

    # Validate online payment details.
    if payment_method == "ONLINE":

        if not paid_from_account:
            raise ValidationError(
                "Enter the sender's account or mobile number."
            )

        if not service_name:
            raise ValidationError(
                "Enter the bank or online payment service name."
            )

        if not transaction_reference:
            raise ValidationError(
                "Enter the online transaction reference."
            )

    # Check remaining balance.
    remaining_balance = bill.balance

    if remaining_balance <= ZERO:
        raise ValidationError(
            "This bill has already been fully paid."
        )

    if amount > remaining_balance:
        raise ValidationError(
            f"Payment cannot exceed the remaining balance "
            f"of {remaining_balance}."
        )

    # Save payment.
    payment = Payment.objects.create(
        bill=bill,
        amount=amount,
        payment_method=payment_method,
        payment_date=payment_date or timezone.now(),
        service_name=service_name,
        paid_from_account=paid_from_account,
        transaction_reference=transaction_reference,
        notes=notes,
    )

    record_audit(
        action="PAYMENT_RECORDED",
        description=(
            f"Payment of {amount} recorded for bill "
            f"{bill.number} using "
            f"{payment.get_payment_method_display()}."
        ),
        model_name="Payment",
        object_id=payment.pk,
        user=user,
    )

    return payment


# ==========================================================
# QUOTATION TO BILL CONVERSION
# ==========================================================

@transaction.atomic
def convert_quotation_to_bill(
    quotation_id,
    user=None,
):
    """
    Convert an accepted quotation into a draft bill.

    Preserves:
    - Customer information.
    - Product information snapshots.
    - Quantities.
    - Unit prices.
    - Discount.
    - Tax.

    The original quotation remains available.
    """

    quotation = Quotation.objects.select_for_update().get(
        pk=quotation_id
    )

    if quotation.status == Quotation.Status.CONVERTED:
        raise ValidationError(
            "This quotation has already been converted."
        )

    if quotation.status != Quotation.Status.ACCEPTED:
        raise ValidationError(
            "Only accepted quotations can be converted into bills."
        )

    if (
        quotation.valid_until
        and quotation.valid_until < timezone.localdate()
    ):
        raise ValidationError(
            "This quotation has expired."
        )

    items = validate_document_items(quotation)

    validate_document_amounts(quotation)

    # Create draft bill.
    bill = Bill.objects.create(
        customer=quotation.customer,
        customer_name=quotation.customer_name,
        customer_phone=quotation.customer_phone,
        customer_address=quotation.customer_address,
        bill_date=timezone.now(),
        discount_amount=quotation.discount_amount,
        tax_amount=quotation.tax_amount,
        notes=quotation.notes,
        created_by=get_valid_user(user),
    )

    # Copy quotation items into bill items.
    for item in items:

        BillItem.objects.create(
            bill=bill,
            product=item.product,
            product_name=item.product_name,
            sku=item.sku,
            description=item.description,
            quantity=item.quantity,
            unit_price=item.unit_price,
        )

    # Update original quotation.
    quotation.status = Quotation.Status.CONVERTED
    quotation.converted_bill = bill

    quotation.save(
        update_fields=[
            "status",
            "converted_bill",
            "updated_at",
        ]
    )

    record_audit(
        action="QUOTATION_CONVERTED",
        description=(
            f"Quotation {quotation.number} converted into "
            f"draft bill {bill.number}."
        ),
        model_name="Quotation",
        object_id=quotation.pk,
        user=user,
    )

    return bill


# ==========================================================
# LEGACY PURCHASE SERVICE
# TEMPORARILY RETAINED
# ==========================================================

@transaction.atomic
def post_purchase(purchase_id, user=None):

    purchase = Purchase.objects.select_for_update().get(
        pk=purchase_id
    )

    if purchase.status != Purchase.Status.DRAFT:
        raise ValidationError(
            "This purchase has already been processed."
        )

    items = list(purchase.items.all())

    if not items:
        raise ValidationError(
            "A purchase must contain at least one item."
        )

    for item in items:

        if item.quantity <= ZERO or item.unit_cost < ZERO:
            raise ValidationError(
                "Invalid purchase quantity or cost."
            )

        product = Product.objects.select_for_update().get(
            pk=item.product_id
        )

        old_quantity = product.stock_quantity
        old_average_cost = product.average_cost

        new_quantity = old_quantity + item.quantity

        new_average_cost = (
            (old_quantity * old_average_cost)
            + (item.quantity * item.unit_cost)
        ) / new_quantity

        product.stock_quantity = new_quantity

        product.average_cost = new_average_cost.quantize(
            CENT
        )

        product.save(
            update_fields=[
                "stock_quantity",
                "average_cost",
            ]
        )

        StockMovement.objects.create(
            product=product,
            movement_type="PURCHASE",
            quantity_change=item.quantity,
            purchase=purchase,
            created_by=get_valid_user(user),
            reference=f"Purchase #{purchase.id}",
        )

    purchase.status = Purchase.Status.POSTED
    purchase.posted_at = timezone.now()

    purchase.save(
        update_fields=[
            "status",
            "posted_at",
        ]
    )

    record_audit(
        action="PURCHASE_POSTED",
        description=(
            f"Purchase #{purchase.id} posted successfully."
        ),
        model_name="Purchase",
        object_id=purchase.id,
        user=user,
    )

    return purchase


# ==========================================================
# LEGACY SALE SERVICE
# TEMPORARILY RETAINED
# ==========================================================

@transaction.atomic
def post_sale(sale_id, user=None):

    sale = Sale.objects.select_for_update().get(
        pk=sale_id
    )

    if sale.status != Sale.Status.DRAFT:
        raise ValidationError(
            "This sale has already been processed."
        )

    items = list(sale.items.all())

    if not items:
        raise ValidationError(
            "A sale must contain at least one item."
        )

    for item in items:

        if item.quantity <= ZERO or item.selling_price < ZERO:
            raise ValidationError(
                "Invalid sale quantity or price."
            )

        product = Product.objects.select_for_update().get(
            pk=item.product_id
        )

        if product.stock_quantity < item.quantity:
            raise ValidationError(
                f"Insufficient stock for {product.name}."
            )

        item.cost_snapshot = product.average_cost

        item.save(
            update_fields=["cost_snapshot"]
        )

        product.stock_quantity -= item.quantity

        product.save(
            update_fields=["stock_quantity"]
        )

        StockMovement.objects.create(
            product=product,
            movement_type="SALE",
            quantity_change=-item.quantity,
            sale=sale,
            created_by=get_valid_user(user),
            reference=f"Sale #{sale.id}",
        )

    sale.status = Sale.Status.POSTED
    sale.posted_at = timezone.now()

    sale.save(
        update_fields=[
            "status",
            "posted_at",
        ]
    )

    record_audit(
        action="SALE_POSTED",
        description=(
            f"Sale #{sale.id} posted successfully."
        ),
        model_name="Sale",
        object_id=sale.id,
        user=user,
    )

    return sale