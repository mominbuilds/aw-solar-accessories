from django.urls import path
from . import views


urlpatterns = [

    # ==================================================
    # DASHBOARD
    # ==================================================

    path(
        "",
        views.dashboard,
        name="dashboard",
    ),

    # ==================================================
    # PRODUCTS
    # ==================================================

    path(
        "products/",
        views.product_list,
        name="product_list",
    ),

    path(
        "products/add/",
        views.product_create,
        name="product_create",
    ),

    path(
        "products/<int:pk>/edit/",
        views.product_edit,
        name="product_edit",
    ),

    # ==================================================
    # CUSTOMERS
    # ==================================================

    path(
        "customers/",
        views.customer_list,
        name="customer_list",
    ),

    path(
        "customers/add/",
        views.customer_create,
        name="customer_create",
    ),

    path(
        "customers/<int:pk>/",
        views.customer_detail,
        name="customer_detail",
    ),

    path(
        "customers/<int:pk>/edit/",
        views.customer_edit,
        name="customer_edit",
    ),

    # ==================================================
    # QUOTATIONS
    # ==================================================

    path(
        "quotations/",
        views.quotation_list,
        name="quotation_list",
    ),

    path(
        "quotations/add/",
        views.quotation_create,
        name="quotation_create",
    ),

    path(
        "quotations/<int:pk>/",
        views.quotation_detail,
        name="quotation_detail",
    ),

    path(
        "quotations/<int:pk>/edit/",
        views.quotation_edit,
        name="quotation_edit",
    ),

    path(
        "quotations/<int:pk>/status/",
        views.quotation_status_update,
        name="quotation_status_update",
    ),

    path(
        "quotations/<int:pk>/convert/",
        views.quotation_convert,
        name="quotation_convert",
    ),

    # ==================================================
    # BILLS
    # ==================================================

    path(
        "bills/",
        views.bill_list,
        name="bill_list",
    ),

    path(
        "bills/add/",
        views.bill_create,
        name="bill_create",
    ),

    path(
        "bills/<int:pk>/",
        views.bill_detail,
        name="bill_detail",
    ),

    path(
        "bills/<int:pk>/edit/",
        views.bill_edit,
        name="bill_edit",
    ),

    path(
        "bills/<int:pk>/complete/",
        views.bill_complete,
        name="bill_complete",
    ),

    # ==================================================
    # PAYMENTS
    # ==================================================

    path(
        "bills/<int:bill_id>/payments/add/",
        views.payment_create,
        name="payment_create",
    ),

    # ==================================================
    # SALES HISTORY
    # ==================================================

    path(
        "sales/",
        views.sales_history,
        name="sales_history",
    ),

    # ==================================================
    # REPORTS
    # ==================================================

    path(
        "reports/",
        views.reports,
        name="reports",
    ),

]