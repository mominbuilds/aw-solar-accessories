from django import forms
from decimal import Decimal
from django.forms import inlineformset_factory, BaseInlineFormSet
from django.utils import timezone

from .models import (
    Product,
    Supplier,
    Customer,
    Purchase,
    PurchaseItem,
    Sale,
    SaleItem,
    Quotation,
    QuotationItem,
    Bill,
    BillItem,
    Payment,
)


# ==========================================================
# COMMON WIDGET STYLING
# ==========================================================

TEXT_INPUT = {
    "class": "form-control",
}

TEXTAREA = {
    "class": "form-control",
    "rows": 3,
}


# ==========================================================
# CUSTOMER DROPDOWN WITH CUSTOMER INFORMATION
# ==========================================================

class CustomerSelect(forms.Select):
    """
    Adds customer information to each dropdown option.

    JavaScript can read these attributes to automatically
    populate customer name, phone and address.
    """

    def create_option(
        self,
        name,
        value,
        label,
        selected,
        index,
        subindex=None,
        attrs=None,
    ):
        option = super().create_option(
            name,
            value,
            label,
            selected,
            index,
            subindex=subindex,
            attrs=attrs,
        )

        customer = getattr(value, "instance", None)

        if customer is not None:
            option["attrs"].update({
                "data-name": customer.name or "",
                "data-phone": customer.phone or "",
                "data-address": customer.address or "",
            })

        return option


# ==========================================================
# PRODUCT DROPDOWN WITH PRODUCT INFORMATION
# ==========================================================

class ProductSelect(forms.Select):
    """
    Adds catalogue product information to each dropdown option.

    JavaScript can read these attributes to automatically
    populate product name and SKU.
    """

    def create_option(
        self,
        name,
        value,
        label,
        selected,
        index,
        subindex=None,
        attrs=None,
    ):
        option = super().create_option(
            name,
            value,
            label,
            selected,
            index,
            subindex=subindex,
            attrs=attrs,
        )

        product = getattr(value, "instance", None)

        if product is not None:
            option["attrs"].update({
                "data-name": product.name or "",
                "data-sku": product.sku or "",
            })

        return option


# ==========================================================
# PRODUCT FORM
# ==========================================================

class ProductForm(forms.ModelForm):

    class Meta:
        model = Product
        fields = ["name", "sku", "category", "is_active"]

        widgets = {
            "name": forms.TextInput(attrs={
                **TEXT_INPUT,
                "placeholder": "Enter product name",
            }),

            "sku": forms.TextInput(attrs={
                **TEXT_INPUT,
                "placeholder": "Enter product SKU",
            }),

            "category": forms.TextInput(attrs={
                **TEXT_INPUT,
                "placeholder": "Enter product category",
            }),
        }


# ==========================================================
# CUSTOMER FORM
# ==========================================================

class CustomerForm(forms.ModelForm):

    class Meta:
        model = Customer

        fields = [
            "name",
            "phone",
            "email",
            "address",
            "notes",
            "is_active",
        ]

        widgets = {
            "name": forms.TextInput(attrs={
                **TEXT_INPUT,
                "placeholder": "Enter customer name",
            }),

            "phone": forms.TextInput(attrs={
                **TEXT_INPUT,
                "placeholder": "Enter phone number",
            }),

            "email": forms.EmailInput(attrs={
                **TEXT_INPUT,
                "placeholder": "Enter email address",
            }),

            "address": forms.Textarea(attrs={
                **TEXTAREA,
                "placeholder": "Enter customer address",
            }),

            "notes": forms.Textarea(attrs={
                **TEXTAREA,
                "placeholder": "Additional notes",
            }),
        }


# ==========================================================
# QUOTATION FORM
# ==========================================================

class QuotationForm(forms.ModelForm):

    class Meta:
        model = Quotation

        fields = [
            "customer",
            "customer_name",
            "customer_phone",
            "customer_address",
            "quotation_date",
            "valid_until",
            "discount_amount",
            "tax_amount",
            "notes",
        ]

        widgets = {
            "customer": CustomerSelect(attrs=TEXT_INPUT),

            "customer_name": forms.TextInput(attrs={
                **TEXT_INPUT,
                "placeholder": "Enter customer name",
            }),

            "customer_phone": forms.TextInput(attrs={
                **TEXT_INPUT,
                "placeholder": "Enter phone number",
            }),

            "customer_address": forms.Textarea(attrs={
                **TEXTAREA,
                "placeholder": "Enter customer address",
            }),

            "quotation_date": forms.DateInput(
                format="%Y-%m-%d",
                attrs={
                    **TEXT_INPUT,
                    "type": "date",
                },
            ),

            "valid_until": forms.DateInput(
                format="%Y-%m-%d",
                attrs={
                    **TEXT_INPUT,
                    "type": "date",
                },
            ),

            "discount_amount": forms.NumberInput(attrs={
                **TEXT_INPUT,
                "min": "0",
                "step": "0.01",
            }),

            "tax_amount": forms.NumberInput(attrs={
                **TEXT_INPUT,
                "min": "0",
                "step": "0.01",
            }),

            "notes": forms.Textarea(attrs={
                **TEXTAREA,
                "placeholder": "Additional quotation notes",
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields["customer"].required = False

        self.fields["customer"].queryset = (
            Customer.objects.filter(
                is_active=True
            ).order_by("name")
        )

        self.fields["customer"].empty_label = (
            "Walk-in / Select customer"
        )

        self.fields["quotation_date"].input_formats = [
            "%Y-%m-%d"
        ]

        self.fields["valid_until"].input_formats = [
            "%Y-%m-%d"
        ]

    def clean(self):
        cleaned_data = super().clean()

        customer = cleaned_data.get("customer")

        if customer:
            cleaned_data["customer_name"] = customer.name
            cleaned_data["customer_phone"] = customer.phone
            cleaned_data["customer_address"] = customer.address

        quotation_date = cleaned_data.get("quotation_date")
        valid_until = cleaned_data.get("valid_until")

        if (
            quotation_date
            and valid_until
            and valid_until < quotation_date
        ):
            self.add_error(
                "valid_until",
                "The validity date cannot be earlier than the quotation date.",
            )

        return cleaned_data


# ==========================================================
# BILL FORM
# ==========================================================

class BillForm(forms.ModelForm):

    class Meta:
        model = Bill

        fields = [
            "customer",
            "customer_name",
            "customer_phone",
            "customer_address",
            "bill_date",
            "discount_amount",
            "tax_amount",
            "notes",
        ]

        widgets = {
            "customer": CustomerSelect(attrs=TEXT_INPUT),

            "customer_name": forms.TextInput(attrs={
                **TEXT_INPUT,
                "placeholder": "Enter customer name",
            }),

            "customer_phone": forms.TextInput(attrs={
                **TEXT_INPUT,
                "placeholder": "Enter phone number",
            }),

            "customer_address": forms.Textarea(attrs={
                **TEXTAREA,
                "placeholder": "Enter customer address",
            }),

            "bill_date": forms.DateTimeInput(
                format="%Y-%m-%dT%H:%M",
                attrs={
                    **TEXT_INPUT,
                    "type": "datetime-local",
                },
            ),

            "discount_amount": forms.NumberInput(attrs={
                **TEXT_INPUT,
                "min": "0",
                "step": "0.01",
            }),

            "tax_amount": forms.NumberInput(attrs={
                **TEXT_INPUT,
                "min": "0",
                "step": "0.01",
            }),

            "notes": forms.Textarea(attrs={
                **TEXTAREA,
                "placeholder": "Additional bill notes",
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields["customer"].required = False

        self.fields["customer"].queryset = (
            Customer.objects.filter(
                is_active=True
            ).order_by("name")
        )

        self.fields["customer"].empty_label = (
            "Walk-in / Select customer"
        )

        self.fields["bill_date"].input_formats = [
            "%Y-%m-%dT%H:%M",
            "%Y-%m-%dT%H:%M:%S",
        ]

        if not self.is_bound and not self.instance.pk:
            self.initial["bill_date"] = (
                timezone.localtime().strftime("%Y-%m-%dT%H:%M")
            )

    def clean(self):
        cleaned_data = super().clean()

        customer = cleaned_data.get("customer")

        if customer:
            cleaned_data["customer_name"] = customer.name
            cleaned_data["customer_phone"] = customer.phone
            cleaned_data["customer_address"] = customer.address

        return cleaned_data


# ==========================================================
# SHARED QUOTATION / BILL ITEM FORM
# ==========================================================

class DocumentItemForm(forms.ModelForm):

    product_name = forms.CharField(
        required=False,
        max_length=200,
        widget=forms.TextInput(attrs={
            **TEXT_INPUT,
            "placeholder": "Product name or custom item",
        }),
    )

    class Meta:
        fields = [
            "product",
            "product_name",
            "sku",
            "description",
            "quantity",
            "unit_price",
        ]

        widgets = {
            "product": ProductSelect(attrs=TEXT_INPUT),

            "sku": forms.TextInput(attrs={
                **TEXT_INPUT,
                "placeholder": "SKU",
            }),

            "description": forms.TextInput(attrs={
                **TEXT_INPUT,
                "placeholder": "Description (optional)",
            }),

            "quantity": forms.NumberInput(attrs={
                **TEXT_INPUT,
                "min": "0.01",
                "step": "0.01",
            }),

            "unit_price": forms.NumberInput(attrs={
                **TEXT_INPUT,
                "min": "0",
                "step": "0.01",
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields["product"].required = False

        self.fields["product"].queryset = (
            Product.objects.filter(
                is_active=True
            ).order_by("name")
        )

        self.fields["product"].empty_label = (
            "Select catalogue product"
        )

    def clean(self):
        cleaned_data = super().clean()

        product = cleaned_data.get("product")

        product_name = (
            cleaned_data.get("product_name") or ""
        ).strip()

        if product:

            if not product_name:
                cleaned_data["product_name"] = product.name

            if not cleaned_data.get("sku"):
                cleaned_data["sku"] = product.sku or ""

        elif not product_name:
            raise forms.ValidationError(
                "Select a catalogue product or enter a custom product name."
            )

        return cleaned_data


class QuotationItemForm(DocumentItemForm):

    class Meta(DocumentItemForm.Meta):
        model = QuotationItem


class BillItemForm(DocumentItemForm):

    class Meta(DocumentItemForm.Meta):
        model = BillItem


# ==========================================================
# DOCUMENT ITEM FORMSET VALIDATION
# ==========================================================

class DocumentItemFormSet(BaseInlineFormSet):

    def clean(self):
        super().clean()

        if any(self.errors):
            return

        selected_products = set()
        valid_items = 0

        for form in self.forms:

            if not form.cleaned_data:
                continue

            if form.cleaned_data.get("DELETE"):
                continue

            product = form.cleaned_data.get("product")

            product_name = form.cleaned_data.get("product_name")

            if not product and not product_name:
                continue

            valid_items += 1

            if product:

                if product.pk in selected_products:
                    raise forms.ValidationError(
                        "The same catalogue product cannot be added twice. "
                        "Please combine its quantities into one row."
                    )

                selected_products.add(product.pk)

        if valid_items == 0:
            raise forms.ValidationError(
                "Please add at least one product or custom item."
            )


# ==========================================================
# QUOTATION ITEM FORMSET
# ==========================================================

QuotationItemFormSet = inlineformset_factory(
    Quotation,
    QuotationItem,
    form=QuotationItemForm,
    formset=DocumentItemFormSet,
    extra=1,
    can_delete=True,
)


# ==========================================================
# BILL ITEM FORMSET
# ==========================================================

BillItemFormSet = inlineformset_factory(
    Bill,
    BillItem,
    form=BillItemForm,
    formset=DocumentItemFormSet,
    extra=1,
    can_delete=True,
)


# ==========================================================
# PAYMENT FORM
# ==========================================================

class PaymentForm(forms.ModelForm):

    service_type = forms.ChoiceField(
        choices=[
            ("BANK", "Bank Transfer"),
            ("JAZZCASH", "JazzCash"),
            ("EASYPAISA", "Easypaisa"),
            ("RAAST", "Raast"),
            ("OTHER", "Other"),
        ],
        required=False,
        widget=forms.Select(attrs={
            **TEXT_INPUT,
            "id": "id_service_type",
        }),
    )

    class Meta:
        model = Payment

        fields = [
            "amount",
            "payment_method",
            "payment_date",
            "service_name",
            "paid_from_account",
            "transaction_reference",
            "notes",
        ]

        widgets = {
            "amount": forms.NumberInput(attrs={
                **TEXT_INPUT,
                "min": "0.01",
                "step": "0.01",
                "placeholder": "Enter received amount",
            }),

            "payment_method": forms.Select(attrs={
                **TEXT_INPUT,
                "id": "id_payment_method",
            }),

            "payment_date": forms.DateTimeInput(
                format="%Y-%m-%dT%H:%M",
                attrs={
                    **TEXT_INPUT,
                    "type": "datetime-local",
                },
            ),

            "service_name": forms.TextInput(attrs={
                **TEXT_INPUT,
                "id": "id_service_name",
                "placeholder": "Enter bank name or other service",
            }),

            "paid_from_account": forms.TextInput(attrs={
                **TEXT_INPUT,
                "placeholder": "Enter sender's mobile number or bank account / IBAN",
            }),

            "transaction_reference": forms.TextInput(attrs={
                **TEXT_INPUT,
                "placeholder": "Enter online transaction reference",
            }),

            "notes": forms.Textarea(attrs={
                **TEXTAREA,
                "placeholder": "Additional payment details",
                "rows": 3,
            }),
        }

    def __init__(self, *args, **kwargs):

        self.bill = kwargs.pop("bill", None)

        super().__init__(*args, **kwargs)

        self.fields["payment_date"].input_formats = [
            "%Y-%m-%dT%H:%M",
            "%Y-%m-%dT%H:%M:%S",
        ]

        self.fields["service_name"].required = False
        self.fields["paid_from_account"].required = False
        self.fields["transaction_reference"].required = False

        if not self.is_bound and not self.instance.pk:

            self.initial["payment_date"] = (
                timezone.localtime().strftime("%Y-%m-%dT%H:%M")
            )

    def clean(self):

        cleaned_data = super().clean()

        payment_method = cleaned_data.get("payment_method")
        amount = cleaned_data.get("amount")

        service_type = cleaned_data.get("service_type")
        service_name = (
            cleaned_data.get("service_name") or ""
        ).strip()

        paid_from_account = (
            cleaned_data.get("paid_from_account") or ""
        ).strip()

        transaction_reference = (
            cleaned_data.get("transaction_reference") or ""
        ).strip()

        if payment_method == "ONLINE":

            if not paid_from_account:
                self.add_error(
                    "paid_from_account",
                    "Enter the sender's account or mobile number.",
                )

            cleaned_data["paid_from_account"] = paid_from_account

            if not service_type:
                self.add_error(
                    "service_type",
                    "Select the online payment service.",
                )

            elif service_type == "BANK":

                if not service_name:
                    self.add_error(
                        "service_name",
                        "Enter the bank name.",
                    )
                else:
                    cleaned_data["service_name"] = (
                        f"Bank Transfer - {service_name}"
                    )

            elif service_type == "OTHER":

                if not service_name:
                    self.add_error(
                        "service_name",
                        "Enter the payment service name.",
                    )
                else:
                    cleaned_data["service_name"] = (
                        f"Other - {service_name}"
                    )

            else:

                service_labels = {
                    "JAZZCASH": "JazzCash",
                    "EASYPAISA": "Easypaisa",
                    "RAAST": "Raast",
                }

                cleaned_data["service_name"] = (
                    service_labels.get(service_type, "")
                )

            if not transaction_reference:
                self.add_error(
                    "transaction_reference",
                    "Enter the online transaction reference.",
                )

        else:

            cleaned_data["service_name"] = ""
            cleaned_data["paid_from_account"] = ""
            cleaned_data["transaction_reference"] = ""

        if self.bill and amount is not None:

            remaining_balance = self.bill.balance

            if amount > remaining_balance:
                self.add_error(
                    "amount",
                    f"Payment cannot exceed the remaining balance "
                    f"of {remaining_balance}.",
                )

        return cleaned_data

# ==========================================================
# INITIAL PAYMENT FORM
# USED DURING BILL CREATION
# ==========================================================

class InitialPaymentForm(forms.Form):

    amount = forms.DecimalField(
        required=False,
        min_value=Decimal("0.01"),
        max_digits=12,
        decimal_places=2,
        widget=forms.NumberInput(attrs={
            **TEXT_INPUT,
            "min": "0.01",
            "step": "0.01",
            "placeholder": "Enter amount received (optional)",
        }),
    )

    payment_method = forms.ChoiceField(
        required=False,
        choices=[
            ("", "Select payment method"),
            ("CASH", "Cash / By Hand"),
            ("ONLINE", "Online Payment"),
        ],
        widget=forms.Select(attrs={
            **TEXT_INPUT,
            "id": "id_initial_payment_method",
        }),
    )

    service_type = forms.ChoiceField(
        required=False,
        choices=[
            ("", "Select online service"),
            ("BANK", "Bank Transfer"),
            ("JAZZCASH", "JazzCash"),
            ("EASYPAISA", "Easypaisa"),
            ("RAAST", "Raast"),
            ("OTHER", "Other"),
        ],
        widget=forms.Select(attrs={
            **TEXT_INPUT,
            "id": "id_initial_service_type",
        }),
    )

    service_name = forms.CharField(
        required=False,
        max_length=100,
        widget=forms.TextInput(attrs={
            **TEXT_INPUT,
            "id": "id_initial_service_name",
            "placeholder": "Enter bank or service name",
        }),
    )

    paid_from_account = forms.CharField(
        required=False,
        max_length=100,
        widget=forms.TextInput(attrs={
            **TEXT_INPUT,
            "id": "id_initial_paid_from_account",
            "placeholder": "Enter sender's mobile number or bank account / IBAN",
        }),
    )

    transaction_reference = forms.CharField(
        required=False,
        max_length=150,
        widget=forms.TextInput(attrs={
            **TEXT_INPUT,
            "placeholder": "Enter transaction reference",
        }),
    )

    payment_date = forms.DateTimeField(
        required=False,
        input_formats=[
            "%Y-%m-%dT%H:%M",
            "%Y-%m-%dT%H:%M:%S",
        ],
        widget=forms.DateTimeInput(
            format="%Y-%m-%dT%H:%M",
            attrs={
                **TEXT_INPUT,
                "type": "datetime-local",
            },
        ),
    )

    notes = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={
            **TEXTAREA,
            "rows": 3,
            "placeholder": "Optional payment notes",
        }),
    )

    def __init__(self, *args, **kwargs):

        super().__init__(*args, **kwargs)

        if not self.is_bound:

            self.initial["payment_date"] = (
                timezone.localtime().strftime("%Y-%m-%dT%H:%M")
            )

    def clean(self):

        cleaned_data = super().clean()

        amount = cleaned_data.get("amount")
        payment_method = cleaned_data.get("payment_method")

        service_type = cleaned_data.get("service_type")

        service_name = (
            cleaned_data.get("service_name") or ""
        ).strip()

        paid_from_account = (
            cleaned_data.get("paid_from_account") or ""
        ).strip()

        transaction_reference = (
            cleaned_data.get("transaction_reference") or ""
        ).strip()

        if amount is None:
            return cleaned_data

        if not payment_method:
            self.add_error(
                "payment_method",
                "Select the payment method.",
            )
            return cleaned_data

        if payment_method == "CASH":

            cleaned_data["service_name"] = ""
            cleaned_data["paid_from_account"] = ""
            cleaned_data["transaction_reference"] = ""

        elif payment_method == "ONLINE":

            if not paid_from_account:
                self.add_error(
                    "paid_from_account",
                    "Enter the sender's account or mobile number.",
                )

            cleaned_data["paid_from_account"] = paid_from_account

            if not service_type:

                self.add_error(
                    "service_type",
                    "Select the online payment service.",
                )

            elif service_type == "BANK":

                if not service_name:

                    self.add_error(
                        "service_name",
                        "Enter the bank name.",
                    )

                else:

                    cleaned_data["service_name"] = (
                        f"Bank Transfer - {service_name}"
                    )

            elif service_type == "OTHER":

                if not service_name:

                    self.add_error(
                        "service_name",
                        "Enter the payment service name.",
                    )

                else:

                    cleaned_data["service_name"] = (
                        f"Other - {service_name}"
                    )

            else:

                service_labels = {
                    "JAZZCASH": "JazzCash",
                    "EASYPAISA": "Easypaisa",
                    "RAAST": "Raast",
                }

                cleaned_data["service_name"] = (
                    service_labels.get(service_type, "")
                )

            if not transaction_reference:

                self.add_error(
                    "transaction_reference",
                    "Enter the online transaction reference.",
                )

        return cleaned_data

# ==========================================================
# LEGACY FORMS
# TEMPORARILY RETAINED FOR THE OLD VIEWS
# ==========================================================

class SupplierForm(forms.ModelForm):

    class Meta:
        model = Supplier

        fields = [
            "name",
            "phone",
            "email",
            "address",
            "notes",
            "is_active",
        ]

        widgets = {
            "name": forms.TextInput(attrs=TEXT_INPUT),
            "phone": forms.TextInput(attrs=TEXT_INPUT),
            "email": forms.EmailInput(attrs=TEXT_INPUT),
            "address": forms.Textarea(attrs=TEXTAREA),
            "notes": forms.Textarea(attrs=TEXTAREA),
        }


class PurchaseForm(forms.ModelForm):

    class Meta:
        model = Purchase

        fields = [
            "supplier",
            "supplier_name",
            "purchase_date",
            "notes",
        ]

        widgets = {
            "supplier": forms.Select(attrs=TEXT_INPUT),

            "supplier_name": forms.TextInput(attrs={
                **TEXT_INPUT,
                "placeholder": "Or enter supplier name manually",
            }),

            "purchase_date": forms.DateTimeInput(
                format="%Y-%m-%dT%H:%M",
                attrs={
                    **TEXT_INPUT,
                    "type": "datetime-local",
                },
            ),

            "notes": forms.Textarea(attrs=TEXTAREA),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields["supplier"].required = False

        self.fields["supplier"].queryset = (
            Supplier.objects.filter(
                is_active=True
            ).order_by("name")
        )

        self.fields["supplier"].empty_label = "Select a supplier"

        self.fields["purchase_date"].input_formats = [
            "%Y-%m-%dT%H:%M",
            "%Y-%m-%dT%H:%M:%S",
        ]

        if not self.is_bound and not self.instance.pk:
            self.initial["purchase_date"] = (
                timezone.localtime().strftime("%Y-%m-%dT%H:%M")
            )

    def clean(self):
        cleaned_data = super().clean()

        supplier = cleaned_data.get("supplier")

        supplier_name = (
            cleaned_data.get("supplier_name") or ""
        ).strip()

        if not supplier and not supplier_name:
            raise forms.ValidationError(
                "Please select a supplier or enter a supplier name."
            )

        return cleaned_data

    def save(self, commit=True):
        instance = super().save(commit=False)

        supplier = self.cleaned_data.get("supplier")

        if supplier:
            instance.supplier_name = supplier.name

        if commit:
            instance.save()
            self.save_m2m()

        return instance


class PurchaseItemForm(forms.ModelForm):

    class Meta:
        model = PurchaseItem

        fields = [
            "product",
            "quantity",
            "unit_cost",
        ]

        widgets = {
            "product": forms.Select(attrs=TEXT_INPUT),

            "quantity": forms.NumberInput(attrs={
                **TEXT_INPUT,
                "min": "0.01",
                "step": "0.01",
            }),

            "unit_cost": forms.NumberInput(attrs={
                **TEXT_INPUT,
                "min": "0",
                "step": "0.01",
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields["product"].queryset = (
            Product.objects.filter(
                is_active=True
            ).order_by("name")
        )


class SaleForm(forms.ModelForm):

    class Meta:
        model = Sale

        fields = [
            "customer",
            "customer_name",
            "sale_date",
            "notes",
        ]

        widgets = {
            "customer": CustomerSelect(attrs=TEXT_INPUT),

            "customer_name": forms.TextInput(attrs={
                **TEXT_INPUT,
                "placeholder": "Customer name (optional)",
            }),

            "sale_date": forms.DateTimeInput(
                format="%Y-%m-%dT%H:%M",
                attrs={
                    **TEXT_INPUT,
                    "type": "datetime-local",
                },
            ),

            "notes": forms.Textarea(attrs=TEXTAREA),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields["customer"].required = False

        self.fields["customer"].queryset = (
            Customer.objects.filter(
                is_active=True
            ).order_by("name")
        )

        self.fields["customer"].empty_label = (
            "Walk-in / Select customer"
        )

        self.fields["sale_date"].input_formats = [
            "%Y-%m-%dT%H:%M",
            "%Y-%m-%dT%H:%M:%S",
        ]

        if not self.is_bound and not self.instance.pk:
            self.initial["sale_date"] = (
                timezone.localtime().strftime("%Y-%m-%dT%H:%M")
            )

    def clean_customer_name(self):
        return (
            self.cleaned_data.get("customer_name") or ""
        ).strip()

    def save(self, commit=True):
        instance = super().save(commit=False)

        customer = self.cleaned_data.get("customer")

        if customer:
            instance.customer_name = customer.name

        if commit:
            instance.save()
            self.save_m2m()

        return instance


class SaleItemForm(forms.ModelForm):

    class Meta:
        model = SaleItem

        fields = [
            "product",
            "quantity",
            "selling_price",
        ]

        widgets = {
            "product": forms.Select(attrs=TEXT_INPUT),

            "quantity": forms.NumberInput(attrs={
                **TEXT_INPUT,
                "min": "0.01",
                "step": "0.01",
            }),

            "selling_price": forms.NumberInput(attrs={
                **TEXT_INPUT,
                "min": "0",
                "step": "0.01",
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields["product"].queryset = (
            Product.objects.filter(
                is_active=True,
                stock_quantity__gt=0,
            ).order_by("name")
        )

    def save(self, commit=True):
        self.instance.cost_snapshot = (
            self.cleaned_data["product"].average_cost
        )

        return super().save(commit=commit)


# ==========================================================
# LEGACY FORMSET VALIDATION
# ==========================================================

class UniqueProductFormSet(BaseInlineFormSet):

    def clean(self):
        super().clean()

        if any(self.errors):
            return

        selected_products = set()
        valid_items = 0

        for form in self.forms:

            if not form.cleaned_data:
                continue

            if form.cleaned_data.get("DELETE"):
                continue

            product = form.cleaned_data.get("product")

            if product is None:
                continue

            valid_items += 1

            if product.pk in selected_products:
                raise forms.ValidationError(
                    "The same product cannot be added twice. "
                    "Please combine its quantities into one row."
                )

            selected_products.add(product.pk)

        if valid_items == 0:
            raise forms.ValidationError(
                "Please add at least one product."
            )


PurchaseItemFormSet = inlineformset_factory(
    Purchase,
    PurchaseItem,
    form=PurchaseItemForm,
    formset=UniqueProductFormSet,
    extra=1,
    can_delete=True,
)


SaleItemFormSet = inlineformset_factory(
    Sale,
    SaleItem,
    form=SaleItemForm,
    formset=UniqueProductFormSet,
    extra=1,
    can_delete=True,
)


