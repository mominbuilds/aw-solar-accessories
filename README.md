# AW Solar Accessories

A Django-based business management system developed for AW Solar Accessories. The application brings everyday business operations together in one place, including quotations, billing, purchases, sales, payments, and reporting.

## Features

### Business Management
- Dashboard for business activity.
- Product management.
- Customer records and customer details.
- Supplier management.

### Billing and Sales
- Create, edit, and manage quotations.
- Update quotation statuses.
- Convert quotations into bills.
- Create and manage customer bills.
- Complete bills and record payments.
- View bill details and payment history.

### Purchases and Sales
- Record purchases and purchase items.
- Maintain sales records.
- View sales history.
- Track stock movements.

### Reporting and Records
- Business reports.
- Payment records.
- Audit history.
- Centralized business information.

## Technology Stack

- Python
- Django
- SQLite
- HTML
- CSS
- JavaScript

## Project Structure

```text
AW-Solar-Accessories/
|-- config/
|   |-- settings.py
|   |-- urls.py
|   |-- asgi.py
|   |-- wsgi.py
|-- shop/
|   |-- migrations/
|   |-- static/shop/css/
|   |-- static/shop/js/
|   |-- templates/registration/
|   |-- templates/shop/
|   |-- models.py
|   |-- views.py
|   |-- forms.py
|   |-- services.py
|   |-- urls.py
|   |-- tests.py
|-- manage.py
|-- requirements.txt
|-- .env.example
|-- .gitignore
```

## Application Screenshots

### Main Dashboard

![AW Solar Accessories Dashboard](static/project-screenshots/solar-dashboard.png)

### Billing and Sales

| Bill Print Preview | Sales History Print Preview |
|---|---|
| ![Bill Print Preview](static/project-screenshots/solar-quotation.png) | ![Sales History Print Preview](static/project-screenshots/solar-bill.png) |

### Reports and Quotations

| Sales Report | Quotation Print Preview |
|---|---|
| ![Sales Report](static/project-screenshots/solar-sales-history.png) | ![Quotation Print Preview](static/project-screenshots/solar-sales-report.png) |
