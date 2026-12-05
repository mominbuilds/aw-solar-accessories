document.addEventListener("DOMContentLoaded", function () {

    const form = document.querySelector("form[data-document-form]");

    if (!form) {
        return;
    }

    // =====================================================
    // CUSTOMER AUTO-FILL
    // =====================================================

    const customerSelect = form.querySelector("#id_customer");

    const customerName = form.querySelector("#id_customer_name");
    const customerPhone = form.querySelector("#id_customer_phone");
    const customerAddress = form.querySelector("#id_customer_address");

    if (customerSelect) {

        customerSelect.addEventListener("change", function () {

            const selectedOption = customerSelect.options[
                customerSelect.selectedIndex
            ];

            if (!selectedOption || !selectedOption.value) {
                return;
            }

            if (customerName) {
                customerName.value = selectedOption.dataset.name || "";
            }

            if (customerPhone) {
                customerPhone.value = selectedOption.dataset.phone || "";
            }

            if (customerAddress) {
                customerAddress.value = selectedOption.dataset.address || "";
            }

        });

    }


    // =====================================================
    // PRODUCT FORMSET ELEMENTS
    // =====================================================

    const productRows = document.querySelector("#productRows");

    const addProductButton = document.querySelector("#addProduct");

    const emptyProductTemplate = document.querySelector("#emptyProductForm");

    const totalForms = document.querySelector("#id_items-TOTAL_FORMS");

    const maxForms = document.querySelector("#id_items-MAX_NUM_FORMS");


    if (!productRows || !addProductButton || !emptyProductTemplate || !totalForms) {
        return;
    }


    // =====================================================
    // HELPER FUNCTIONS
    // =====================================================

    function getNumber(value) {

        const number = parseFloat(value);

        return Number.isFinite(number) ? number : 0;

    }


    function formatMoney(amount) {

        return amount.toFixed(2);

    }


    function getField(row, fieldName) {

        return row.querySelector('[name$="-' + fieldName + '"]');

    }


    function isRowDeleted(row) {

        const deleteField = getField(row, "DELETE");

        return deleteField && deleteField.checked;

    }


    // =====================================================
    // PRODUCT AUTO-FILL
    // =====================================================

    function setupProductSelection(row) {

        const productSelect = getField(row, "product");

        const productName = getField(row, "product_name");

        const sku = getField(row, "sku");


        if (!productSelect) {
            return;
        }


        productSelect.addEventListener("change", function () {

            const selectedOption = productSelect.options[
                productSelect.selectedIndex
            ];

            if (!selectedOption || !selectedOption.value) {
                return;
            }

            if (productName) {
                productName.value = selectedOption.dataset.name || "";
            }

            if (sku) {
                sku.value = selectedOption.dataset.sku || "";
            }

        });

    }


    // =====================================================
    // CALCULATE INDIVIDUAL ROW
    // =====================================================

    function calculateRow(row) {

        const quantityField = getField(row, "quantity");

        const priceField = getField(row, "unit_price");

        const lineTotalCell = row.querySelector(".line-total");


        if (!lineTotalCell) {
            return 0;
        }


        if (isRowDeleted(row)) {

            lineTotalCell.textContent = "0.00";

            return 0;

        }


        const quantity = quantityField
            ? getNumber(quantityField.value)
            : 0;

        const unitPrice = priceField
            ? getNumber(priceField.value)
            : 0;


        const lineTotal = quantity * unitPrice;


        lineTotalCell.textContent = formatMoney(lineTotal);


        return lineTotal;

    }


    // =====================================================
    // UPDATE ROW NUMBERS
    // =====================================================

    function updateRowNumbers() {

        const rows = productRows.querySelectorAll(".product-row");

        let number = 1;


        rows.forEach(function (row) {

            const numberCell = row.querySelector(".row-number");

            if (isRowDeleted(row)) {

                row.style.display = "none";

                return;

            }

            row.style.display = "";

            if (numberCell) {
                numberCell.textContent = number;
            }

            number++;

        });

    }


    // =====================================================
    // CALCULATE FINANCIAL SUMMARY
    // =====================================================

    function calculateSummary() {

        const rows = productRows.querySelectorAll(".product-row");

        let subtotal = 0;


        rows.forEach(function (row) {

            if (!isRowDeleted(row)) {

                subtotal += calculateRow(row);

            }

        });


        const discountField = form.querySelector("#id_discount_amount");

        const taxField = form.querySelector("#id_tax_amount");


        const discount = discountField
            ? getNumber(discountField.value)
            : 0;

        const tax = taxField
            ? getNumber(taxField.value)
            : 0;


        // Matches the Django model:
        // Total = Subtotal - Discount + Tax

        const grandTotal = subtotal - discount + tax;


        const subtotalDisplay = document.querySelector("#subtotalDisplay");

        const grandTotalDisplay = document.querySelector("#grandTotalDisplay");


        if (subtotalDisplay) {
            subtotalDisplay.textContent = formatMoney(subtotal);
        }

        if (grandTotalDisplay) {
            grandTotalDisplay.textContent = formatMoney(grandTotal);
        }


        updateRowNumbers();

    }


    // =====================================================
    // INITIALIZE PRODUCT ROW
    // =====================================================

    function initializeRow(row) {

        setupProductSelection(row);


        const quantityField = getField(row, "quantity");

        const priceField = getField(row, "unit_price");


        if (quantityField) {

            quantityField.addEventListener("input", calculateSummary);

        }

        if (priceField) {

            priceField.addEventListener("input", calculateSummary);

        }


        const removeButton = row.querySelector(".remove-row");

        if (removeButton) {

            removeButton.addEventListener("click", function () {

                const deleteField = getField(row, "DELETE");

                if (deleteField) {

                    deleteField.checked = true;

                    calculateSummary();

                }

            });

        }

    }


    // =====================================================
    // INITIALIZE EXISTING ROWS
    // =====================================================

    const existingRows = productRows.querySelectorAll(".product-row");


    existingRows.forEach(function (row) {

        initializeRow(row);

    });


    // =====================================================
    // ADD NEW PRODUCT ROW
    // =====================================================

    addProductButton.addEventListener("click", function () {

        const currentCount = parseInt(totalForms.value, 10) || 0;

        const maximum = maxForms
            ? parseInt(maxForms.value, 10)
            : 1000;


        if (currentCount >= maximum) {

            alert("Maximum number of quotation items reached.");

            return;

        }


        const newRowHTML = emptyProductTemplate.innerHTML.replace(
            /__prefix__/g,
            currentCount
        );


        productRows.insertAdjacentHTML("beforeend", newRowHTML);


        totalForms.value = currentCount + 1;


        const newRow = productRows.lastElementChild;


        initializeRow(newRow);

        calculateSummary();

    });


    // =====================================================
    // DISCOUNT AND TAX EVENTS
    // =====================================================

    const discountField = form.querySelector("#id_discount_amount");

    const taxField = form.querySelector("#id_tax_amount");


    if (discountField) {

        discountField.addEventListener("input", calculateSummary);

    }

    if (taxField) {

        taxField.addEventListener("input", calculateSummary);

    }


    // =====================================================
    // INITIAL CALCULATION
    // =====================================================

    calculateSummary();

});
