/**
 * Subdivision Management System - JavaScript
 */

document.addEventListener('DOMContentLoaded', function () {
    // Initialize components
    initSidebar();
    initSortableTables();
    initConfirmDialogs();
    initFormValidation();
    initTooltips();
});

/**
 * Sidebar Toggle
 */
function initSidebar() {
    const toggle = document.getElementById('sidebarToggle');
    const sidebar = document.getElementById('sidebar');

    if (toggle && sidebar) {
        toggle.addEventListener('click', function () {
            sidebar.classList.toggle('show');
        });

        // Close sidebar when clicking outside on mobile
        document.addEventListener('click', function (e) {
            if (window.innerWidth < 992) {
                if (!sidebar.contains(e.target) && !toggle.contains(e.target)) {
                    sidebar.classList.remove('show');
                }
            }
        });
    }
}

/**
 * Sortable Tables with Bubble Sort
 */
function initSortableTables() {
    const tables = document.querySelectorAll('.table-sortable');

    tables.forEach(function (table) {
        const headers = table.querySelectorAll('th.sortable');
        const tbody = table.querySelector('tbody');

        headers.forEach(function (header, columnIndex) {
            header.addEventListener('click', function () {
                const isAsc = !header.classList.contains('asc');

                // Remove sort classes from all headers
                headers.forEach(function (h) {
                    h.classList.remove('asc', 'desc');
                });

                // Add sort class to clicked header
                header.classList.add(isAsc ? 'asc' : 'desc');

                // Get rows and sort using bubble sort
                const rows = Array.from(tbody.querySelectorAll('tr'));
                bubbleSort(rows, columnIndex, isAsc);

                // Re-append sorted rows
                rows.forEach(function (row) {
                    tbody.appendChild(row);
                });
            });
        });
    });
}

/**
 * Bubble Sort Implementation
 */
function bubbleSort(arr, columnIndex, ascending) {
    const n = arr.length;

    for (let i = 0; i < n - 1; i++) {
        for (let j = 0; j < n - i - 1; j++) {
            const val1 = getCellValue(arr[j], columnIndex);
            const val2 = getCellValue(arr[j + 1], columnIndex);

            let shouldSwap = false;

            // Check if values are numbers
            const num1 = parseFloat(val1.replace(/[^0-9.-]/g, ''));
            const num2 = parseFloat(val2.replace(/[^0-9.-]/g, ''));

            if (!isNaN(num1) && !isNaN(num2)) {
                // Numeric comparison
                shouldSwap = ascending ? num1 > num2 : num1 < num2;
            } else {
                // String comparison
                shouldSwap = ascending
                    ? val1.localeCompare(val2) > 0
                    : val1.localeCompare(val2) < 0;
            }

            if (shouldSwap) {
                // Swap rows
                const temp = arr[j];
                arr[j] = arr[j + 1];
                arr[j + 1] = temp;
            }
        }
    }
}

/**
 * Get cell value for sorting
 */
function getCellValue(row, columnIndex) {
    const cell = row.cells[columnIndex];
    return cell ? cell.textContent.trim().toLowerCase() : '';
}

/**
 * Confirmation Dialogs
 */
function initConfirmDialogs() {
    const confirmButtons = document.querySelectorAll('[data-confirm]');

    confirmButtons.forEach(function (button) {
        button.addEventListener('click', function (e) {
            const message = button.getAttribute('data-confirm') || 'Are you sure?';

            if (!confirm(message)) {
                e.preventDefault();
            }
        });
    });
}

/**
 * Form Validation
 */
function initFormValidation() {
    const forms = document.querySelectorAll('.needs-validation');

    forms.forEach(function (form) {
        form.addEventListener('submit', function (e) {
            if (!form.checkValidity()) {
                e.preventDefault();
                e.stopPropagation();
            }
            form.classList.add('was-validated');
        });
    });
}

/**
 * Bootstrap Tooltips
 */
function initTooltips() {
    const tooltips = document.querySelectorAll('[data-bs-toggle="tooltip"]');
    tooltips.forEach(function (tooltip) {
        new bootstrap.Tooltip(tooltip);
    });
}

/**
 * Format currency (Philippine Peso)
 */
function formatCurrency(amount) {
    return new Intl.NumberFormat('en-PH', {
        style: 'currency',
        currency: 'PHP',
        minimumFractionDigits: 2
    }).format(amount);
}

/**
 * Format date
 */
function formatDate(dateString) {
    const date = new Date(dateString);
    return date.toLocaleDateString('en-PH', {
        year: 'numeric',
        month: 'short',
        day: 'numeric'
    });
}

/**
 * Search filter for tables
 */
function filterTable(inputId, tableId) {
    const input = document.getElementById(inputId);
    const table = document.getElementById(tableId);

    if (!input || !table) return;

    input.addEventListener('keyup', function () {
        const filter = input.value.toLowerCase();
        const rows = table.querySelectorAll('tbody tr');

        rows.forEach(function (row) {
            const text = row.textContent.toLowerCase();
            row.style.display = text.includes(filter) ? '' : 'none';
        });
    });
}

/**
 * Auto-dismiss alerts
 */
function initAutoDismissAlerts(timeout = 5000) {
    const alerts = document.querySelectorAll('.alert:not(.alert-permanent)');

    alerts.forEach(function (alert) {
        setTimeout(function () {
            const bsAlert = new bootstrap.Alert(alert);
            bsAlert.close();
        }, timeout);
    });
}

/**
 * Print functionality
 */
function printContent(elementId) {
    const content = document.getElementById(elementId);
    if (!content) return;

    const printWindow = window.open('', '', 'width=800,height=600');
    printWindow.document.write('<html><head><title>Print</title>');
    printWindow.document.write('<link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.2/dist/css/bootstrap.min.css" rel="stylesheet">');
    printWindow.document.write('</head><body class="p-4">');
    printWindow.document.write(content.innerHTML);
    printWindow.document.write('</body></html>');
    printWindow.document.close();
    printWindow.focus();

    setTimeout(function () {
        printWindow.print();
        printWindow.close();
    }, 500);
}

/**
 * Calculate payment details
 */
function calculatePayment() {
    const sellingPrice = parseFloat(document.getElementById('selling_price')?.value) || 0;
    const downpayment = parseFloat(document.getElementById('downpayment')?.value) || 0;
    const months = parseInt(document.getElementById('installment_months')?.value) || 1;

    const balance = sellingPrice - downpayment;
    const monthly = months > 0 ? balance / months : 0;

    const monthlyDisplay = document.getElementById('monthly_payment_display');
    const balanceDisplay = document.getElementById('balance_display');

    if (monthlyDisplay) {
        monthlyDisplay.textContent = formatCurrency(monthly);
    }
    if (balanceDisplay) {
        balanceDisplay.textContent = formatCurrency(balance);
    }
}
