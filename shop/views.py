from datetime import datetime
from decimal import Decimal

from django.shortcuts import (
    render,
    redirect,
    get_object_or_404,
)
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from django.db import transaction
from django.db.models import Q, Sum
from django.core.exceptions import ValidationError
from django.utils import timezone

from .models import (
    Product,
    Customer,
    Quotation,
    Bill,
    Payment,
)

from .forms import (
    ProductForm,
    CustomerForm,
    QuotationForm,
    QuotationItemFormSet,
    BillForm,
    BillItemFormSet,
    PaymentForm,
    InitialPaymentForm,
)

from .services import (
    complete_bill,
    record_payment,
    convert_quotation_to_bill,
    validate_document_items,
    validate_document_amounts,
)


# ==========================================================
# COMMON HELPERS
# ==========================================================

ZERO = Decimal("0.00")


def show_validation_error(request, error, prefix=""):
    """
    Display Django validation errors as user-friendly messages.
    """

    if hasattr(error, "messages"):
        error_message = " ".join(error.messages)
    else:
        error_message = str(error)

    messages.error(
        request,
        f"{prefix}{error_message}"
    )


def get_document_total(document):
    """
    Safely calculate a document total.
    """

    return document.total


def calculate_bill_totals(bills):
    """
    Calculate totals without database join duplication.
    """

    total = ZERO

    for bill in bills:
        total += bill.total

    return total


# ==========================================================
# DASHBOARD
# ==========================================================

@login_required
def dashboard(request):

    today = timezone.localdate()
    month_start = today.replace(day=1)

    active_products = Product.objects.filter(
        is_active=True
    )

    total_products = active_products.count()

    today_bills = Bill.objects.filter(
        status=Bill.Status.COMPLETED,
        bill_date__date=today,
    )

    monthly_bills = Bill.objects.filter(
        status=Bill.Status.COMPLETED,
        bill_date__date__gte=month_start,
        bill_date__date__lte=today,
    )

    today_revenue = calculate_bill_totals(
        today_bills
    )

    monthly_revenue = calculate_bill_totals(
        monthly_bills
    )

    today_transactions = today_bills.count()

    monthly_transactions = monthly_bills.count()

    recent_bills = Bill.objects.filter(
        status=Bill.Status.COMPLETED
    ).order_by(
        "-completed_at",
        "-id",
    )[:5]

    recent_quotations = Quotation.objects.exclude(
        status=Quotation.Status.CONVERTED
    ).order_by(
        "-created_at",
        "-id",
    )[:5]

    context = {
        "today": today,
        "total_products": total_products,
        "today_revenue": today_revenue,
        "monthly_revenue": monthly_revenue,
        "today_transactions": today_transactions,
        "monthly_transactions": monthly_transactions,
        "recent_bills": recent_bills,
        "recent_quotations": recent_quotations,
    }

    return render(
        request,
        "shop/dashboard.html",
        context,
    )


# ==========================================================
# PRODUCT MANAGEMENT
# ==========================================================

@login_required
def product_list(request):

    products = Product.objects.all().order_by(
        "name"
    )

    search = request.GET.get("search", "").strip()

    if search:
        products = products.filter(
            name__icontains=search
        )

    context = {
        "products": products,
        "search": search,
    }

    return render(
        request,
        "shop/product_list.html",
        context,
    )


@login_required
def product_create(request):

    if request.method == "POST":

        form = ProductForm(request.POST)

        if form.is_valid():

            form.save()

            messages.success(
                request,
                "Product added successfully."
            )

            return redirect("product_list")

    else:
        form = ProductForm()

    return render(
        request,
        "shop/product_form.html",
        {
            "form": form,
            "title": "Add New Product",
        },
    )


@login_required
def product_edit(request, pk):

    product = get_object_or_404(
        Product,
        pk=pk,
    )

    if request.method == "POST":

        form = ProductForm(
            request.POST,
            instance=product,
        )

        if form.is_valid():

            form.save()

            messages.success(
                request,
                "Product updated successfully."
            )

            return redirect("product_list")

    else:

        form = ProductForm(
            instance=product,
        )

    return render(
        request,
        "shop/product_form.html",
        {
            "form": form,
            "product": product,
            "title": "Edit Product",
        },
    )


# ==========================================================
# CUSTOMER MANAGEMENT
# ==========================================================

@login_required
def customer_list(request):

    customers = Customer.objects.all().order_by(
        "name"
    )

    search = request.GET.get("search", "").strip()

    if search:
        customers = customers.filter(
            name__icontains=search
        )

    return render(
        request,
        "shop/customer_list.html",
        {
            "customers": customers,
            "search": search,
        },
    )


@login_required
def customer_create(request):

    if request.method == "POST":

        form = CustomerForm(request.POST)

        if form.is_valid():

            customer = form.save()

            messages.success(
                request,
                f"Customer '{customer.name}' added successfully."
            )

            return redirect("customer_list")

    else:
        form = CustomerForm()

    return render(
        request,
        "shop/customer_form.html",
        {
            "form": form,
            "title": "Add New Customer",
        },
    )


@login_required
def customer_edit(request, pk):

    customer = get_object_or_404(
        Customer,
        pk=pk,
    )

    if request.method == "POST":

        form = CustomerForm(
            request.POST,
            instance=customer,
        )

        if form.is_valid():

            form.save()

            messages.success(
                request,
                "Customer updated successfully."
            )

            return redirect(
                "customer_detail",
                pk=customer.pk,
            )

    else:

        form = CustomerForm(
            instance=customer,
        )

    return render(
        request,
        "shop/customer_form.html",
        {
            "form": form,
            "customer": customer,
            "title": "Edit Customer",
        },
    )


@login_required
def customer_detail(request, pk):

    customer = get_object_or_404(
        Customer,
        pk=pk,
    )

    bills = Bill.objects.filter(
        customer=customer,
        status=Bill.Status.COMPLETED,
    ).order_by(
        "-bill_date",
        "-id",
    )

    quotations = Quotation.objects.filter(
        customer=customer,
    ).order_by(
        "-quotation_date",
        "-id",
    )

    total_sales = calculate_bill_totals(
        bills
    )

    context = {
        "customer": customer,
        "bills": bills,
        "quotations": quotations,
        "total_sales": total_sales,
        "total_bills": bills.count(),
    }

    return render(
        request,
        "shop/customer_detail.html",
        context,
    )


# ==========================================================
# QUOTATION MANAGEMENT
# ==========================================================

@login_required
def quotation_list(request):

    quotations = Quotation.objects.select_related(
        "customer"
    ).order_by(
        "-quotation_date",
        "-id",
    )

    search = request.GET.get("search", "").strip()

    if search:

        quotations = quotations.filter(
            number__icontains=search
        ) | quotations.filter(
            customer_name__icontains=search
        )

    status = request.GET.get("status", "").strip()

    if status:
        quotations = quotations.filter(
            status=status
        )

    context = {
        "quotations": quotations,
        "search": search,
        "selected_status": status,
        "quotation_statuses": Quotation.Status.choices,
    }

    return render(
        request,
        "shop/quotation_list.html",
        context,
    )


@login_required
def quotation_create(request):

    if request.method == "POST":

        form = QuotationForm(request.POST)

        formset = QuotationItemFormSet(
            request.POST
        )

        if form.is_valid() and formset.is_valid():

            try:

                with transaction.atomic():

                    quotation = form.save(
                        commit=False
                    )

                    quotation.created_by = request.user

                    quotation.save()

                    formset.instance = quotation

                    formset.save()

                    validate_document_items(
                        quotation
                    )

                    validate_document_amounts(
                        quotation
                    )

                messages.success(
                    request,
                    "Quotation created successfully."
                )

                return redirect(
                    "quotation_detail",
                    pk=quotation.pk,
                )

            except ValidationError as error:

                show_validation_error(
                    request,
                    error,
                    "Quotation could not be saved: ",
                )

    else:

        form = QuotationForm()

        formset = QuotationItemFormSet()

    return render(
        request,
        "shop/quotation_form.html",
        {
            "form": form,
            "formset": formset,
            "title": "Create New Quotation",
        },
    )


@login_required
def quotation_edit(request, pk):

    quotation = get_object_or_404(
        Quotation,
        pk=pk,
    )

    if quotation.status in [
        Quotation.Status.CONVERTED,
        Quotation.Status.REJECTED,
    ]:

        messages.error(
            request,
            "This quotation can no longer be edited."
        )

        return redirect(
            "quotation_detail",
            pk=quotation.pk,
        )

    if request.method == "POST":

        form = QuotationForm(
            request.POST,
            instance=quotation,
        )

        formset = QuotationItemFormSet(
            request.POST,
            instance=quotation,
        )

        if form.is_valid() and formset.is_valid():

            try:

                with transaction.atomic():

                    quotation = form.save()

                    formset.instance = quotation

                    formset.save()

                    validate_document_items(
                        quotation
                    )

                    validate_document_amounts(
                        quotation
                    )

                messages.success(
                    request,
                    "Quotation updated successfully."
                )

                return redirect(
                    "quotation_detail",
                    pk=quotation.pk,
                )

            except ValidationError as error:

                show_validation_error(
                    request,
                    error,
                    "Quotation could not be updated: ",
                )

    else:

        form = QuotationForm(
            instance=quotation,
        )

        formset = QuotationItemFormSet(
            instance=quotation,
        )

    return render(
        request,
        "shop/quotation_form.html",
        {
            "form": form,
            "formset": formset,
            "quotation": quotation,
            "title": "Edit Quotation",
        },
    )


@login_required
def quotation_detail(request, pk):

    quotation = get_object_or_404(
        Quotation.objects.select_related(
            "customer",
            "converted_bill",
        ).prefetch_related(
            "items",
        ),
        pk=pk,
    )

    return render(
        request,
        "shop/quotation_detail.html",
        {
            "quotation": quotation,
            "items": quotation.items.all(),
        },
    )


@login_required
@require_POST
def quotation_status_update(request, pk):

    quotation = get_object_or_404(
        Quotation,
        pk=pk,
    )

    new_status = request.POST.get(
        "status",
        "",
    )

    allowed_statuses = {
        Quotation.Status.SENT,
        Quotation.Status.ACCEPTED,
        Quotation.Status.REJECTED,
    }

    if new_status not in allowed_statuses:

        messages.error(
            request,
            "Invalid quotation status."
        )

        return redirect(
            "quotation_detail",
            pk=pk,
        )

    if quotation.status in [
        Quotation.Status.CONVERTED,
        Quotation.Status.REJECTED,
    ]:

        messages.error(
            request,
            "This quotation cannot be updated."
        )

        return redirect(
            "quotation_detail",
            pk=pk,
        )

    try:

        with transaction.atomic():

            quotation = Quotation.objects.select_for_update().get(
                pk=pk
            )

            if quotation.status in [
                Quotation.Status.CONVERTED,
                Quotation.Status.REJECTED,
            ]:
                raise ValidationError(
                    "This quotation can no longer be updated."
                )

            if (
                quotation.valid_until
                and quotation.valid_until < timezone.localdate()
            ):
                raise ValidationError(
                    "This quotation has expired."
                )

            if new_status in [
                Quotation.Status.SENT,
                Quotation.Status.ACCEPTED,
            ]:

                validate_document_items(
                    quotation
                )

                validate_document_amounts(
                    quotation
                )

            quotation.status = new_status

            quotation.save(
                update_fields=["status"]
            )

        messages.success(
            request,
            "Quotation status updated successfully."
        )

    except ValidationError as error:

        show_validation_error(
            request,
            error,
        )

    return redirect(
        "quotation_detail",
        pk=pk,
    )


@login_required
@require_POST
def quotation_convert(request, pk):

    try:

        bill = convert_quotation_to_bill(
            pk,
            user=request.user,
        )

        messages.success(
            request,
            "Quotation converted into a draft bill successfully."
        )

        return redirect(
            "bill_detail",
            pk=bill.pk,
        )

    except ValidationError as error:

        show_validation_error(
            request,
            error,
        )

    return redirect(
        "quotation_detail",
        pk=pk,
    )


# ==========================================================
# BILL MANAGEMENT
# ==========================================================

@login_required
def bill_list(request):

    bills = Bill.objects.select_related(
        "customer"
    ).order_by(
        "-bill_date",
        "-id",
    )

    search = request.GET.get("search", "").strip()

    if search:

        bills = bills.filter(
            number__icontains=search
        ) | bills.filter(
            customer_name__icontains=search
        )

    status = request.GET.get("status", "").strip()

    if status:
        bills = bills.filter(
            status=status
        )

    context = {
        "bills": bills,
        "search": search,
        "selected_status": status,
        "bill_statuses": Bill.Status.choices,
    }

    return render(
        request,
        "shop/bill_list.html",
        context,
    )


@login_required
def bill_create(request):

    if request.method == "POST":

        submit_action = request.POST.get(
            "submit_action",
            "draft",
        )

        form = BillForm(request.POST)

        formset = BillItemFormSet(request.POST)

        payment_form = InitialPaymentForm(request.POST)

        if submit_action not in ("draft", "complete"):

            messages.error(
                request,
                "Invalid bill submission action.",
            )

        else:

            bill_valid = form.is_valid() and formset.is_valid()

            payment_valid = (
                payment_form.is_valid()
                if submit_action == "complete"
                else True
            )

            if bill_valid and payment_valid:

                try:

                    with transaction.atomic():

                        bill = form.save(commit=False)

                        bill.created_by = request.user

                        bill.save()

                        formset.instance = bill

                        formset.save()

                        validate_document_items(bill)

                        validate_document_amounts(bill)

                        if submit_action == "complete":

                            # Complete the bill before recording payment.
                            # Both operations remain inside this outer
                            # transaction and roll back together on failure.
                            bill = complete_bill(
                                bill.pk,
                                user=request.user,
                            )

                            initial_amount = (
                                payment_form.cleaned_data.get("amount")
                            )

                            if initial_amount is not None:

                                record_payment(
                                    bill_id=bill.pk,
                                    amount=initial_amount,
                                    payment_method=(
                                        payment_form.cleaned_data.get(
                                            "payment_method"
                                        )
                                    ),
                                    user=request.user,
                                    payment_date=(
                                        payment_form.cleaned_data.get(
                                            "payment_date"
                                        )
                                    ),
                                    service_name=(
                                        payment_form.cleaned_data.get(
                                            "service_name"
                                        ) or ""
                                    ),
                                    paid_from_account=(
                                        payment_form.cleaned_data.get(
                                            "paid_from_account"
                                        ) or ""
                                    ),
                                    transaction_reference=(
                                        payment_form.cleaned_data.get(
                                            "transaction_reference"
                                        ) or ""
                                    ),
                                    notes=(
                                        payment_form.cleaned_data.get(
                                            "notes"
                                        ) or ""
                                    ),
                                )

                    if submit_action == "complete":

                        messages.success(
                            request,
                            "Bill completed successfully.",
                        )

                    else:

                        messages.success(
                            request,
                            "Draft bill created successfully.",
                        )

                    return redirect(
                        "bill_detail",
                        pk=bill.pk,
                    )

                except ValidationError as error:

                    show_validation_error(
                        request,
                        error,
                        "Bill could not be saved: ",
                    )

    else:

        form = BillForm()

        formset = BillItemFormSet()

        payment_form = InitialPaymentForm()

    return render(
        request,
        "shop/bill_form.html",
        {
            "form": form,
            "formset": formset,
            "payment_form": payment_form,
            "title": "Create New Bill",
        },
    )


@login_required
def bill_edit(request, pk):

    bill = get_object_or_404(
        Bill,
        pk=pk,
    )

    if bill.status != Bill.Status.DRAFT:

        messages.error(
            request,
            "Only draft bills can be edited."
        )

        return redirect(
            "bill_detail",
            pk=bill.pk,
        )

    if request.method == "POST":

        form = BillForm(
            request.POST,
            instance=bill,
        )

        formset = BillItemFormSet(
            request.POST,
            instance=bill,
        )

        if form.is_valid() and formset.is_valid():

            try:

                with transaction.atomic():

                    bill = form.save()

                    formset.instance = bill

                    formset.save()

                    validate_document_items(
                        bill
                    )

                    validate_document_amounts(
                        bill
                    )

                messages.success(
                    request,
                    "Draft bill updated successfully."
                )

                return redirect(
                    "bill_detail",
                    pk=bill.pk,
                )

            except ValidationError as error:

                show_validation_error(
                    request,
                    error,
                    "Bill could not be updated: ",
                )

    else:

        form = BillForm(
            instance=bill,
        )

        formset = BillItemFormSet(
            instance=bill,
        )

    return render(
        request,
        "shop/bill_form.html",
        {
            "form": form,
            "formset": formset,
            "bill": bill,
            "title": "Edit Draft Bill",
        },
    )


@login_required
def bill_detail(request, pk):

    bill = get_object_or_404(
        Bill.objects.select_related(
            "customer",
            "source_quotation",
        ).prefetch_related(
            "items",
            "payments",
        ),
        pk=pk,
    )

    payments = bill.payments.all().order_by(
        "payment_date",
        "id",
    )

    context = {
        "bill": bill,
        "items": bill.items.all(),
        "payments": payments,
        "total": bill.total,
        "amount_paid": bill.amount_paid,
        "balance": bill.balance,
        "payment_status": bill.payment_status,
    }

    return render(
        request,
        "shop/bill_detail.html",
        context,
    )


@login_required
@require_POST
def bill_complete(request, pk):

    try:

        bill = complete_bill(
            pk,
            user=request.user,
        )

        messages.success(
            request,
            f"Bill {bill.number} completed successfully."
        )

    except ValidationError as error:

        show_validation_error(
            request,
            error,
            "Bill could not be completed: ",
        )

    return redirect(
        "bill_detail",
        pk=pk,
    )


# ==========================================================
# PAYMENT MANAGEMENT
# ==========================================================

@login_required
def payment_create(request, bill_id):

    bill = get_object_or_404(
        Bill,
        pk=bill_id,
    )

    if bill.status != Bill.Status.COMPLETED:

        messages.error(
            request,
            "Payments can only be added to completed bills."
        )

        return redirect(
            "bill_detail",
            pk=bill.pk,
        )

    if bill.balance <= ZERO:

        messages.info(
            request,
            "This bill has already been fully paid."
        )

        return redirect(
            "bill_detail",
            pk=bill.pk,
        )

    if request.method == "POST":

        form = PaymentForm(
            request.POST,
            bill=bill,
        )

        if form.is_valid():

            try:

                payment = form.save(
                    commit=False
                )

                record_payment(
                    bill_id=bill.pk,
                    amount=payment.amount,
                    payment_method=payment.payment_method,
                    user=request.user,
                    payment_date=payment.payment_date,
                    service_name=payment.service_name,
                    paid_from_account=payment.paid_from_account,
                    transaction_reference=payment.transaction_reference,
                    notes=payment.notes,
                )

                messages.success(
                    request,
                    "Payment recorded successfully."
                )

                return redirect(
                    "bill_detail",
                    pk=bill.pk,
                )

            except ValidationError as error:

                show_validation_error(
                    request,
                    error,
                    "Payment could not be recorded: ",
                )

    else:

        form = PaymentForm(
            bill=bill,
        )

    return render(
        request,
        "shop/payment_form.html",
        {
            "form": form,
            "bill": bill,
            "title": "Record Payment",
        },
    )


# ==========================================================
# SALES HISTORY
# ==========================================================

@login_required
@login_required
@login_required
def sales_history(request):

    bills = Bill.objects.filter(
        status=Bill.Status.COMPLETED
    ).select_related(
        "customer"
    ).prefetch_related(
        "items",
        "payments",
    ).order_by(
        "-bill_date",
        "-id",
    )

    search = request.GET.get("search", "").strip()
    start_value = request.GET.get("start_date", "").strip()
    end_value = request.GET.get("end_date", "").strip()

    start_date = None
    end_date = None
    date_error = ""

    if start_value:
        try:
            start_date = datetime.strptime(
                start_value, "%Y-%m-%d"
            ).date()
        except ValueError:
            date_error = "Invalid start date."

    if end_value:
        try:
            end_date = datetime.strptime(
                end_value, "%Y-%m-%d"
            ).date()
        except ValueError:
            date_error = "Invalid end date."

    if start_date and end_date and start_date > end_date:
        start_date, end_date = end_date, start_date
        start_value = start_date.isoformat()
        end_value = end_date.isoformat()

    if start_date:
        bills = bills.filter(bill_date__date__gte=start_date)

    if end_date:
        bills = bills.filter(bill_date__date__lte=end_date)

    if search:
        bills = bills.filter(
            Q(number__icontains=search)
            | Q(customer_name__icontains=search)
            | Q(customer_phone__icontains=search)
            | Q(customer_address__icontains=search)
        )

    total_sales = ZERO
    total_cash_received = ZERO
    total_online_received = ZERO
    total_balance = ZERO

    for bill in bills:
        total_sales += bill.total
        total_balance += bill.balance

        for payment in bill.payments.all():
            if payment.payment_method == Payment.Method.CASH:
                total_cash_received += payment.amount
            elif payment.payment_method == Payment.Method.ONLINE:
                total_online_received += payment.amount

    total_received = (
        total_cash_received + total_online_received
    )

    if start_value or end_value:
        period_label = (
            f"{start_value or 'Beginning'} to "
            f"{end_value or 'Present'}"
        )
    else:
        period_label = "All Sales - Complete History"

    context = {
        "bills": bills,
        "search": search,
        "start_date": start_value,
        "end_date": end_value,
        "period_label": period_label,
        "date_error": date_error,
        "total_sales": total_sales,
        "total_cash_received": total_cash_received,
        "total_online_received": total_online_received,
        "total_received": total_received,
        "total_balance": total_balance,
        "total_transactions": bills.count(),
    }

    return render(
        request,
        "shop/sales_history.html",
        context,
    )


# ==========================================================
# REPORTS
# ==========================================================

@login_required
def reports(request):

    today = timezone.localdate()
    month_start = today.replace(day=1)

    start_value = request.GET.get("start_date", "").strip()
    end_value = request.GET.get("end_date", "").strip()

    try:
        start_date = (
            datetime.strptime(start_value, "%Y-%m-%d").date()
            if start_value else month_start
        )
    except ValueError:
        start_date = month_start

    try:
        end_date = (
            datetime.strptime(end_value, "%Y-%m-%d").date()
            if end_value else today
        )
    except ValueError:
        end_date = today

    if start_date > end_date:
        start_date, end_date = end_date, start_date

    completed_bills = list(
        Bill.objects.filter(
            status=Bill.Status.COMPLETED,
            bill_date__date__gte=start_date,
            bill_date__date__lte=end_date,
        ).prefetch_related("payments").order_by("bill_date", "id")
    )

    ZERO_AMOUNT = Decimal("0.00")

    revenue = ZERO_AMOUNT
    outstanding_balance = ZERO_AMOUNT

    monthly_data = {}

    month_cursor = start_date.replace(day=1)

    while month_cursor <= end_date:
        month_key = month_cursor.strftime("%Y-%m")

        monthly_data[month_key] = {
            "month": month_cursor.strftime("%B %Y"),
            "sales_count": 0,
            "sales_amount": ZERO_AMOUNT,
            "cash_received": ZERO_AMOUNT,
            "online_received": ZERO_AMOUNT,
            "total_received": ZERO_AMOUNT,
        }

        if month_cursor.month == 12:
            month_cursor = month_cursor.replace(
                year=month_cursor.year + 1,
                month=1,
            )
        else:
            month_cursor = month_cursor.replace(
                month=month_cursor.month + 1
            )

    for bill in completed_bills:
        bill_month = timezone.localtime(
            bill.bill_date
        ).strftime("%Y-%m")

        revenue += bill.total
        outstanding_balance += bill.balance

        if bill_month in monthly_data:
            monthly_data[bill_month]["sales_count"] += 1
            monthly_data[bill_month]["sales_amount"] += bill.total

    cash_received = ZERO_AMOUNT
    online_received = ZERO_AMOUNT

    period_payments = Payment.objects.filter(
        bill__status=Bill.Status.COMPLETED,
        payment_date__date__gte=start_date,
        payment_date__date__lte=end_date,
    ).select_related("bill").order_by("payment_date", "id")

    for payment in period_payments:
        payment_month = timezone.localtime(
            payment.payment_date
        ).strftime("%Y-%m")

        if payment.payment_method == Payment.Method.CASH:
            cash_received += payment.amount

            if payment_month in monthly_data:
                monthly_data[payment_month]["cash_received"] += payment.amount

        elif payment.payment_method == Payment.Method.ONLINE:
            online_received += payment.amount

            if payment_month in monthly_data:
                monthly_data[payment_month]["online_received"] += payment.amount

    total_received = cash_received + online_received

    monthly_report = []

    for row in monthly_data.values():
        row["total_received"] = (
            row["cash_received"] + row["online_received"]
        )
        monthly_report.append(row)

    context = {
        "start_date": start_date,
        "end_date": end_date,
        "revenue": revenue,
        "cash_received": cash_received,
        "online_received": online_received,
        "total_received": total_received,
        "outstanding_balance": outstanding_balance,
        "total_transactions": len(completed_bills),
        "monthly_report": monthly_report,
    }

    return render(
        request,
        "shop/reports.html",
        context,
    )


