import frappe
from frappe.utils import getdate, today


#=============================================================================
#SALES PERFORMANCE DASHBOARD (MANAGER VIEW)
#=============================================================================

def _get_date_range(filters):
    """Default to the current Indian financial year (1 April to today)."""
    current_date = getdate(today())
    financial_year_start = (
        current_date.year if current_date.month >= 4 else current_date.year - 1
    )
    default_from_date = getdate(f"{financial_year_start}-04-01")

    from_date = getdate(filters.get("from_date") or default_from_date)
    to_date = getdate(filters.get("to_date") or current_date)

    if from_date > to_date:
        frappe.throw("From Date cannot be later than To Date.")

    return from_date, to_date


def _get_project_clients():
    """Return distinct customers linked to Projects, with project counts."""
    rows = frappe.db.sql(
        """
        SELECT
            p.customer,
            MAX(c.customer_name) AS customer_name,
            COUNT(DISTINCT p.name) AS project_count
        FROM `tabProject` p
        LEFT JOIN `tabCustomer` c ON c.name = p.customer
        WHERE IFNULL(p.customer, '') != ''
        GROUP BY p.customer
        ORDER BY customer_name, p.customer
        """,
        as_dict=True,
    )
    return rows


def _get_project_companies():
    """Return the companies associated with each project client."""
    rows = frappe.db.sql(
        """
        SELECT DISTINCT customer, company
        FROM `tabProject`
        WHERE IFNULL(customer, '') != ''
          AND IFNULL(company, '') != ''
        ORDER BY customer, company
        """,
        as_dict=True,
    )
    result = {}
    for row in rows:
        result.setdefault(row.customer, set()).add(row.company)
    return result


def _get_company_currencies():
    rows = frappe.get_all(
        "Company",
        fields=["name", "default_currency"],
        order_by="name",
    )
    return {row.name: row.default_currency for row in rows}


def _get_sales_overview(from_date, to_date, project_only=True):
    """Submitted Sales Invoices in the selected period, by client and company."""
    rows = frappe.db.sql(
        """
        SELECT
            si.customer,
            si.company,
            COUNT(*) AS invoice_count,
            SUM(CASE WHEN IFNULL(si.is_return, 0) = 0
                THEN ABS(si.base_grand_total) ELSE 0 END) AS gross_sales,
            SUM(CASE WHEN IFNULL(si.is_return, 0) = 1
                THEN ABS(si.base_grand_total) ELSE 0 END) AS sales_returns,
            SUM(si.base_grand_total) AS net_sales
        FROM `tabSales Invoice` si
        WHERE si.docstatus = 1
          AND si.posting_date BETWEEN %s AND %s
          AND (%s = 0 OR si.customer IN (
              SELECT DISTINCT customer FROM `tabProject`
              WHERE IFNULL(customer, '') != ''
          ))
        GROUP BY si.customer, si.company
        """,
        (from_date, to_date, int(project_only)),
        as_dict=True,
    )
    return {(r.customer, r.company): r for r in rows}


def _get_collections(from_date, to_date, project_only=True):
    """Submitted incoming Payment Entries allocated to Sales Invoices only."""
    rows = frappe.db.sql(
        """
        SELECT
            pe.party AS customer,
            pe.company,
            SUM(per.allocated_amount * pe.source_exchange_rate) AS collected_amount,
            COUNT(DISTINCT pe.name) AS payment_entry_count
        FROM `tabPayment Entry` pe
        INNER JOIN `tabPayment Entry Reference` per ON per.parent = pe.name
        WHERE pe.docstatus = 1
          AND pe.payment_type = 'Receive'
          AND pe.party_type = 'Customer'
          AND per.reference_doctype = 'Sales Invoice'
          AND pe.posting_date BETWEEN %s AND %s
          AND (%s = 0 OR pe.party IN (
              SELECT DISTINCT customer FROM `tabProject`
              WHERE IFNULL(customer, '') != ''
          ))
        GROUP BY pe.party, pe.company
        """,
        (from_date, to_date, int(project_only)),
        as_dict=True,
    )
    return {(r.customer, r.company): r for r in rows}


def _get_invoice_receivables(project_only=True):
    """Current outstanding Sales Invoice balances and due-date ageing."""
    rows = frappe.db.sql(
        """
        SELECT
            customer,
            company,
            COUNT(*) AS pending_invoice_count,
            SUM(outstanding_amount * conversion_rate) AS pending_amount,
            SUM(CASE WHEN due_date < CURDATE() THEN 1 ELSE 0 END)
                AS overdue_invoice_count,
            SUM(CASE WHEN due_date < CURDATE()
                THEN outstanding_amount * conversion_rate ELSE 0 END)
                AS overdue_amount,
            SUM(CASE WHEN due_date IS NOT NULL AND due_date < CURDATE()
                AND DATEDIFF(CURDATE(), due_date) BETWEEN 1 AND 30
                THEN outstanding_amount * conversion_rate ELSE 0 END) AS days_0_30,
            SUM(CASE WHEN due_date IS NOT NULL AND due_date < CURDATE()
                AND DATEDIFF(CURDATE(), due_date) BETWEEN 31 AND 60
                THEN outstanding_amount * conversion_rate ELSE 0 END) AS days_31_60,
            SUM(CASE WHEN due_date IS NOT NULL AND due_date < CURDATE()
                AND DATEDIFF(CURDATE(), due_date) BETWEEN 61 AND 90
                THEN outstanding_amount * conversion_rate ELSE 0 END) AS days_61_90,
            SUM(CASE WHEN due_date IS NOT NULL AND due_date < CURDATE()
                AND DATEDIFF(CURDATE(), due_date) > 90
                THEN outstanding_amount * conversion_rate ELSE 0 END) AS days_90_plus
        FROM `tabSales Invoice`
        WHERE docstatus = 1
          AND outstanding_amount > 0
          AND (%s = 0 OR customer IN (
              SELECT DISTINCT customer FROM `tabProject`
              WHERE IFNULL(customer, '') != ''
          ))
        GROUP BY customer, company
        """,
        (int(project_only),),
        as_dict=True,
    )
    return {(r.customer, r.company): r for r in rows}


def _get_proforma_receivables(project_only=True):
    """Eligible Proforma Sales Orders, excluding any linked to a submitted invoice."""
    rows = frappe.db.sql(
        """
        SELECT
            so.customer,
            so.company,
            COUNT(*) AS proforma_count,
            SUM(so.base_grand_total) AS proforma_value,
            SUM(GREATEST(
                so.base_grand_total - (IFNULL(so.advance_paid, 0) * so.conversion_rate),
                0
            )) AS estimated_outstanding
        FROM `tabSales Order` so
        WHERE so.docstatus = 1
          AND so.status = 'Proforma Invoice'
          AND (%s = 0 OR so.customer IN (
              SELECT DISTINCT customer FROM `tabProject`
              WHERE IFNULL(customer, '') != ''
          ))
          AND NOT EXISTS (
              SELECT 1
              FROM `tabSales Invoice Item` sii
              INNER JOIN `tabSales Invoice` si ON si.name = sii.parent
              WHERE sii.sales_order = so.name
                AND si.docstatus = 1
          )
        GROUP BY so.customer, so.company
        """,
        (int(project_only),),
        as_dict=True,
    )
    return {(r.customer, r.company): r for r in rows}


def _get_journal_entry_receivables(project_only=True):
    """Current recoverable JE balances using active Payment Ledger Entry rows.

    Only submitted JEs with a positive debit on a Customer Receivable account
    are considered. Entries linked to another voucher are excluded. The PLE
    sum against the original JE nets its debit against subsequent allocations.
    """
    rows = frappe.db.sql(
        """
        SELECT
            jea.party AS customer,
            je.company,
            COUNT(DISTINCT CASE WHEN IFNULL(ple_balance.outstanding_amount, 0) > 0
                THEN je.name END) AS journal_entry_count,
            SUM(GREATEST(IFNULL(ple_balance.outstanding_amount, 0), 0))
                AS outstanding_amount
        FROM `tabJournal Entry` je
        INNER JOIN `tabJournal Entry Account` jea
            ON jea.parent = je.name
        INNER JOIN `tabAccount` acc
            ON acc.name = jea.account
        LEFT JOIN (
            SELECT
                against_voucher_no,
                company,
                account,
                party,
                SUM(amount) AS outstanding_amount
            FROM `tabPayment Ledger Entry`
            WHERE against_voucher_type = 'Journal Entry'
              AND delinked = 0
            GROUP BY against_voucher_no, company, account, party
        ) ple_balance
            ON ple_balance.against_voucher_no = je.name
           AND ple_balance.company = je.company
           AND ple_balance.account = jea.account
           AND ple_balance.party = jea.party
        WHERE je.docstatus = 1
          AND jea.party_type = 'Customer'
          AND IFNULL(jea.party, '') != ''
          AND acc.account_type = 'Receivable'
          AND jea.debit > 0
          AND IFNULL(jea.reference_type, '') = ''
          AND IFNULL(jea.reference_name, '') = ''
          AND (%s = 0 OR jea.party IN (
              SELECT DISTINCT customer FROM `tabProject`
              WHERE IFNULL(customer, '') != ''
          ))
        GROUP BY jea.party, je.company
        """,
        (int(project_only),),
        as_dict=True,
    )
    return {(r.customer, r.company): r for r in rows}


def _get_unbilled_sales_orders(from_date, to_date, project_only=True):
    """Ordinary submitted Sales Orders not invoiced; Proforma orders excluded."""
    rows = frappe.db.sql(
        """
        SELECT
            so.customer,
            so.company,
            COUNT(*) AS order_count,
            SUM(so.base_grand_total) AS order_value,
            SUM(IFNULL(so.advance_paid, 0) * so.conversion_rate) AS advance_received,
            SUM(GREATEST(
                so.base_grand_total - (IFNULL(so.advance_paid, 0) * so.conversion_rate),
                0
            )) AS unbilled_amount
        FROM `tabSales Order` so
        WHERE so.docstatus = 1
          AND so.status != 'Proforma Invoice'
          AND so.transaction_date BETWEEN %s AND %s
          AND (%s = 0 OR so.customer IN (
              SELECT DISTINCT customer FROM `tabProject`
              WHERE IFNULL(customer, '') != ''
          ))
          AND NOT EXISTS (
              SELECT 1
              FROM `tabSales Invoice Item` sii
              INNER JOIN `tabSales Invoice` si ON si.name = sii.parent
              WHERE sii.sales_order = so.name
                AND si.docstatus = 1
          )
        GROUP BY so.customer, so.company
        """,
        (from_date, to_date, int(project_only)),
        as_dict=True,
    )
    return {(r.customer, r.company): r for r in rows}


def _get_monthly_trend(from_date, to_date, project_only=True):
    """Monthly sales and SI-allocated collections by client/company."""
    sales_rows = frappe.db.sql(
        """
        SELECT customer, company,
            DATE_FORMAT(posting_date, '%%Y-%%m') AS month,
            SUM(base_grand_total) AS sales
        FROM `tabSales Invoice`
        WHERE docstatus = 1
          AND posting_date BETWEEN %s AND %s
          AND (%s = 0 OR customer IN (
              SELECT DISTINCT customer FROM `tabProject`
              WHERE IFNULL(customer, '') != ''
          ))
        GROUP BY customer, company, DATE_FORMAT(posting_date, '%%Y-%%m')
        """,
        (from_date, to_date, int(project_only)),
        as_dict=True,
    )
    collection_rows = frappe.db.sql(
        """
        SELECT pe.party AS customer, pe.company,
            DATE_FORMAT(pe.posting_date, '%%Y-%%m') AS month,
            SUM(per.allocated_amount * pe.source_exchange_rate) AS collections
        FROM `tabPayment Entry` pe
        INNER JOIN `tabPayment Entry Reference` per ON per.parent = pe.name
        WHERE pe.docstatus = 1
          AND pe.payment_type = 'Receive'
          AND pe.party_type = 'Customer'
          AND per.reference_doctype = 'Sales Invoice'
          AND pe.posting_date BETWEEN %s AND %s
          AND (%s = 0 OR pe.party IN (
              SELECT DISTINCT customer FROM `tabProject`
              WHERE IFNULL(customer, '') != ''
          ))
        GROUP BY pe.party, pe.company, DATE_FORMAT(pe.posting_date, '%%Y-%%m')
        """,
        (from_date, to_date, int(project_only)),
        as_dict=True,
    )

    monthly = {}
    for row in sales_rows:
        key = (row.customer, row.company, row.month)
        monthly.setdefault(key, {
            "customer": row.customer, "company": row.company,
            "month": row.month, "sales": 0, "collections": 0,
        })["sales"] = row.sales or 0
    for row in collection_rows:
        key = (row.customer, row.company, row.month)
        monthly.setdefault(key, {
            "customer": row.customer, "company": row.company,
            "month": row.month, "sales": 0, "collections": 0,
        })["collections"] = row.collections or 0

    return sorted(monthly.values(), key=lambda r: (r["customer"], r["company"], r["month"]))


def _zero(value):
    return value or 0



def _empty_company_overview(company, currency):
    return {
        "company": company,
        "currency": currency or "UNKNOWN",
        "sales": {"invoice_count": 0, "gross_sales": 0, "sales_returns": 0, "net_sales": 0},
        "collections": {"amount": 0, "payment_entry_count": 0},
        "receivables": {
            "pending_invoice_count": 0, "invoice_amount": 0,
            "overdue_invoice_count": 0, "overdue_invoice_amount": 0,
            "proforma_count": 0, "proforma_amount": 0,
            "journal_entry_count": 0, "journal_entry_amount": 0,
            "total_amount": 0, "pending_amount": 0, "overdue_amount": 0,
            "ageing": {"days_0_30": 0, "days_31_60": 0, "days_61_90": 0, "days_90_plus": 0},
        },
        "unbilled_sales_orders": {"order_count": 0, "order_value": 0, "advance_received": 0, "amount": 0},
    }


def _build_company_overviews(currencies, sales, collections, invoices, proformas,
                             journal_entries, unbilled_orders):
    """Aggregate company-wide records without restricting customers to Projects."""
    result = {name: _empty_company_overview(name, currency)
              for name, currency in currencies.items()}
    keys = set(sales) | set(collections) | set(invoices) | set(proformas) | set(journal_entries) | set(unbilled_orders)
    for customer, company in keys:
        if company not in result:
            result[company] = _empty_company_overview(company, currencies.get(company))
        target = result[company]
        row = sales.get((customer, company))
        if row:
            target["sales"]["invoice_count"] += _zero(row.invoice_count)
            target["sales"]["gross_sales"] += _zero(row.gross_sales)
            target["sales"]["sales_returns"] += _zero(row.sales_returns)
            target["sales"]["net_sales"] += _zero(row.net_sales)
        row = collections.get((customer, company))
        if row:
            target["collections"]["amount"] += _zero(row.collected_amount)
            target["collections"]["payment_entry_count"] += _zero(row.payment_entry_count)
        inv = invoices.get((customer, company))
        pro = proformas.get((customer, company))
        je = journal_entries.get((customer, company))
        rec = target["receivables"]
        if inv:
            rec["pending_invoice_count"] += _zero(inv.pending_invoice_count)
            rec["invoice_amount"] += _zero(inv.pending_amount)
            rec["overdue_invoice_count"] += _zero(inv.overdue_invoice_count)
            rec["overdue_invoice_amount"] += _zero(inv.overdue_amount)
            for bucket in ("days_0_30", "days_31_60", "days_61_90", "days_90_plus"):
                rec["ageing"][bucket] += _zero(getattr(inv, bucket))
        if pro:
            rec["proforma_count"] += _zero(pro.proforma_count)
            rec["proforma_amount"] += _zero(pro.estimated_outstanding)
        if je:
            rec["journal_entry_count"] += _zero(je.journal_entry_count)
            rec["journal_entry_amount"] += _zero(je.outstanding_amount)
        order = unbilled_orders.get((customer, company))
        if order:
            target["unbilled_sales_orders"]["order_count"] += _zero(order.order_count)
            target["unbilled_sales_orders"]["order_value"] += _zero(order.order_value)
            target["unbilled_sales_orders"]["advance_received"] += _zero(order.advance_received)
            target["unbilled_sales_orders"]["amount"] += _zero(order.unbilled_amount)
    for item in result.values():
        rec = item["receivables"]
        rec["total_amount"] = rec["invoice_amount"] + rec["proforma_amount"] + rec["journal_entry_amount"]
        rec["pending_amount"] = rec["total_amount"]
        rec["overdue_amount"] = rec["overdue_invoice_amount"]
    return [result[name] for name in sorted(result)]


@frappe.whitelist()
def get_dashboard_data(from_date=None, to_date=None):
    """Return client-wise Manager Dashboard data with company/currency detail.

    Sales and collections use the selected date range. Receivables are a
    current outstanding snapshot, independent of that date range. Monetary
    values are never consolidated across different base currencies.
    """
    from_date, to_date = _get_date_range({"from_date": from_date, "to_date": to_date})

    clients = _get_project_clients()
    project_companies = _get_project_companies()
    currencies = _get_company_currencies()

    sales = _get_sales_overview(from_date, to_date)
    collections = _get_collections(from_date, to_date)
    invoices = _get_invoice_receivables()
    proformas = _get_proforma_receivables()
    journal_entries = _get_journal_entry_receivables()
    unbilled_orders = _get_unbilled_sales_orders(from_date, to_date)
    monthly_trend = _get_monthly_trend(from_date, to_date)

    # Company overview is intentionally company-wide (not Project-customer-only).
    company_sales = _get_sales_overview(from_date, to_date, project_only=False)
    company_collections = _get_collections(from_date, to_date, project_only=False)
    company_invoices = _get_invoice_receivables(project_only=False)
    company_proformas = _get_proforma_receivables(project_only=False)
    company_journal_entries = _get_journal_entry_receivables(project_only=False)
    company_unbilled_orders = _get_unbilled_sales_orders(from_date, to_date, project_only=False)
    unrestricted_monthly_rows = _get_monthly_trend(from_date, to_date, project_only=False)
    company_monthly = {}
    for row in unrestricted_monthly_rows:
        key = (row["company"], row["month"])
        target = company_monthly.setdefault(key, {
            "company": row["company"],
            "currency": currencies.get(row["company"]) or "UNKNOWN",
            "month": row["month"],
            "sales": 0,
            "collections": 0,
        })
        target["sales"] += row["sales"]
        target["collections"] += row["collections"]
    company_monthly_trend = sorted(
        company_monthly.values(), key=lambda row: (row["company"], row["month"])
    )
    company_overviews = _build_company_overviews(
        currencies, company_sales, company_collections, company_invoices,
        company_proformas, company_journal_entries, company_unbilled_orders,
    )

    all_keys = set(sales) | set(collections) | set(invoices) | set(proformas) \
        | set(journal_entries) | set(unbilled_orders)

    data_by_client = {}
    for client in clients:
        customer = client.customer
        data_by_client[customer] = {
            "customer": customer,
            "customer_name": client.customer_name or customer,
            "project_count": client.project_count or 0,
            "companies": {},
        }

    for customer, company in all_keys:
        if customer not in data_by_client:
            continue
        if company not in project_companies.get(customer, set()):
            continue
        data_by_client[customer]["companies"].setdefault(company, {
            "company": company,
            "currency": currencies.get(company),
            "sales": {
                "invoice_count": 0, "gross_sales": 0,
                "sales_returns": 0, "net_sales": 0,
            },
            "collections": {"amount": 0, "payment_entry_count": 0},
            "receivables": {
                "pending_invoice_count": 0, "invoice_amount": 0,
                "overdue_invoice_count": 0, "overdue_invoice_amount": 0,
                "proforma_count": 0, "proforma_amount": 0,
                "journal_entry_count": 0, "journal_entry_amount": 0,
                "total_amount": 0,
                "pending_amount": 0,
                "overdue_amount": 0,
                "ageing": {
                    "days_0_30": 0, "days_31_60": 0,
                    "days_61_90": 0, "days_90_plus": 0,
                },
            },
            "unbilled_sales_orders": {
                "order_count": 0, "order_value": 0,
                "advance_received": 0, "amount": 0,
            },
        })

    # Keep project companies visible even when the client has no transactions.
    for customer, company_names in project_companies.items():
        if customer not in data_by_client:
            continue
        for company in company_names:
            data_by_client[customer]["companies"].setdefault(company, {
                "company": company,
                "currency": currencies.get(company),
                "sales": {
                    "invoice_count": 0, "gross_sales": 0,
                    "sales_returns": 0, "net_sales": 0,
                },
                "collections": {"amount": 0, "payment_entry_count": 0},
                "receivables": {
                    "pending_invoice_count": 0, "invoice_amount": 0,
                    "overdue_invoice_count": 0, "overdue_invoice_amount": 0,
                    "proforma_count": 0, "proforma_amount": 0,
                    "journal_entry_count": 0, "journal_entry_amount": 0,
                    "total_amount": 0,
                    "pending_amount": 0,
                    "overdue_amount": 0,
                    "ageing": {
                        "days_0_30": 0, "days_31_60": 0,
                        "days_61_90": 0, "days_90_plus": 0,
                    },
                },
                "unbilled_sales_orders": {
                    "order_count": 0, "order_value": 0,
                    "advance_received": 0, "amount": 0,
                },
            })

    for customer, company in all_keys:
        if customer not in data_by_client:
            continue
        if company not in project_companies.get(customer, set()):
            continue
        target = data_by_client[customer]["companies"][company]
        row = sales.get((customer, company))
        if row:
            target["sales"] = {
                "invoice_count": _zero(row.invoice_count),
                "gross_sales": _zero(row.gross_sales),
                "sales_returns": _zero(row.sales_returns),
                "net_sales": _zero(row.net_sales),
            }
        row = collections.get((customer, company))
        if row:
            target["collections"] = {
                "amount": _zero(row.collected_amount),
                "payment_entry_count": _zero(row.payment_entry_count),
            }
        inv = invoices.get((customer, company))
        pro = proformas.get((customer, company))
        je = journal_entries.get((customer, company))
        rec = target["receivables"]
        if inv:
            rec.update({
                "pending_invoice_count": _zero(inv.pending_invoice_count),
                "invoice_amount": _zero(inv.pending_amount),
                "overdue_invoice_count": _zero(inv.overdue_invoice_count),
                "overdue_invoice_amount": _zero(inv.overdue_amount),
                "ageing": {
                    "days_0_30": _zero(inv.days_0_30),
                    "days_31_60": _zero(inv.days_31_60),
                    "days_61_90": _zero(inv.days_61_90),
                    "days_90_plus": _zero(inv.days_90_plus),
                },
            })
        if pro:
            rec["proforma_count"] = _zero(pro.proforma_count)
            rec["proforma_amount"] = _zero(pro.estimated_outstanding)
        if je:
            rec["journal_entry_count"] = _zero(je.journal_entry_count)
            rec["journal_entry_amount"] = _zero(je.outstanding_amount)
        rec["total_amount"] = (
            rec["invoice_amount"] + rec["proforma_amount"]
            + rec["journal_entry_amount"]
        )
        rec["pending_amount"] = rec["total_amount"]
        rec["overdue_amount"] = rec["overdue_invoice_amount"]
        order = unbilled_orders.get((customer, company))
        if order:
            target["unbilled_sales_orders"] = {
                "order_count": _zero(order.order_count),
                "order_value": _zero(order.order_value),
                "advance_received": _zero(order.advance_received),
                "amount": _zero(order.unbilled_amount),
            }

    # Prepare client summaries by currency. This safely consolidates amounts
    # only where the underlying company base currencies match.
    result_clients = []
    for customer in sorted(data_by_client, key=lambda key: (
        (data_by_client[key]["customer_name"] or "").lower(), key
    )):
        client = data_by_client[customer]
        company_rows = sorted(client["companies"].values(), key=lambda r: r["company"])
        currency_totals = {}
        sales_invoice_count = 0
        payment_entry_count = 0
        for company_row in company_rows:
            currency = company_row["currency"] or "UNKNOWN"
            totals = currency_totals.setdefault(currency, {
                "currency": currency,
                "gross_sales": 0, "sales_returns": 0, "net_sales": 0,
                "collections": 0, "invoice_receivables": 0,
                "proforma_receivables": 0, "journal_entry_receivables": 0,
                "total_receivables": 0, "unbilled_sales_orders": 0,
            })
            s = company_row["sales"]
            c = company_row["collections"]
            r = company_row["receivables"]
            u = company_row["unbilled_sales_orders"]
            sales_invoice_count += s["invoice_count"]
            payment_entry_count += c["payment_entry_count"]
            totals["gross_sales"] += s["gross_sales"]
            totals["sales_returns"] += s["sales_returns"]
            totals["net_sales"] += s["net_sales"]
            totals["collections"] += c["amount"]
            totals["invoice_receivables"] += r["invoice_amount"]
            totals["proforma_receivables"] += r["proforma_amount"]
            totals["journal_entry_receivables"] += r["journal_entry_amount"]
            totals["total_receivables"] += r["total_amount"]
            totals["unbilled_sales_orders"] += u["amount"]

        client["companies"] = company_rows
        client["sales"] = {"invoice_count": sales_invoice_count}
        client["collections"] = {"payment_entry_count": payment_entry_count}
        client["totals_by_currency"] = list(currency_totals.values())
        result_clients.append(client)

    # Rank companies by submitted Sales Invoice count in the selected period.
    # Invoice counts are currency-neutral, so monetary values in different
    # company base currencies are never compared.
    invoice_counts = {
        item["company"]: item["sales"]["invoice_count"]
        for item in company_overviews
    }
    ordered_companies = sorted(
        currencies.items(),
        key=lambda item: (
            -invoice_counts.get(item[0], 0),
            item[0].lower(),
        ),
    )

    return {
        "period": {"from_date": str(from_date), "to_date": str(to_date)},
        "clients": result_clients,
        "monthly_trend": monthly_trend,
        "company_options": [
            {"value": name, "label": name, "currency": currency}
            for name, currency in ordered_companies
        ],
        "company_overview": company_overviews,
        "company_monthly_trend": company_monthly_trend,
    }



#============================================================================
# COMPANY WIDE PERFORMANCE KPIs
#============================================================================

@frappe.whitelist()
def get_company_performance(from_date=None, to_date=None):
    """Return company-wide employee performance KPIs for a date range.

    Attendance punctuality comes from submitted HRMS Attendance flags. LOP is
    derived from approved Leave Applications whose Leave Type is marked LWP.
    Task ownership follows Task-linked ToDo. This endpoint intentionally has no
    role restrictions in this initial phase, as requested.
    """
    end_date = getdate(to_date or today())
    if from_date:
        start_date = getdate(from_date)
    else:
        fy_year = end_date.year if end_date.month >= 4 else end_date.year - 1
        start_date = getdate(f"{fy_year}-04-01")
    if start_date > end_date:
        frappe.throw("From Date cannot be later than To Date.")

    employees = frappe.get_all(
        "Employee",
        filters={"status": "Active"},
        fields=["name", "employee_name", "department", "designation", "company"],
        order_by="employee_name asc",
    )
    employee_ids = [row.name for row in employees]
    if not employee_ids:
        return {"period": {"from_date": str(start_date), "to_date": str(end_date)}, "summary": {}, "employees": []}

    # Submitted Attendance records carry HRMS' evaluated late/early flags.
    attendance_rows = frappe.get_all(
        "Attendance",
        filters={
            "employee": ["in", employee_ids],
            "attendance_date": ["between", [start_date, end_date]],
            "docstatus": 1,
        },
        fields=["employee", "attendance_date", "status", "late_entry", "early_exit"],
    )
    attendance = {emp: {"present": 0, "late": 0, "early": 0, "on_time": 0, "absent": 0} for emp in employee_ids}
    for row in attendance_rows:
        stats = attendance[row.employee]
        status = (row.status or "").strip()
        if status == "Present":
            stats["present"] += 1
            if row.late_entry:
                stats["late"] += 1
            if row.early_exit:
                stats["early"] += 1
            # On-time attendance here means the employee was not flagged late
            # at check-in; early checkout is tracked as a separate KPI.
            if not row.late_entry:
                stats["on_time"] += 1
        elif status == "Absent":
            stats["absent"] += 1

    # Approved LWP applications; total_leave_days respects HRMS half-day logic.
    lwp_rows = frappe.db.sql(
        """
        SELECT
            la.employee,
            SUM(COALESCE(la.total_leave_days, 0)) AS lop_days
        FROM `tabLeave Application` la
        INNER JOIN `tabLeave Type` lt ON lt.name = la.leave_type
        WHERE la.docstatus = 1
        AND la.status = 'Approved'
        AND COALESCE(lt.is_lwp, 0) = 1
        AND la.to_date >= %(from_date)s
        AND la.from_date <= %(to_date)s
        AND la.employee IN %(employees)s
        GROUP BY la.employee
        """,
        {
            "from_date": start_date,
            "to_date": end_date,
            "employees": tuple(employee_ids),
        },
        as_dict=True,
    )
    lop_by_employee = {row.employee: float(row.lop_days or 0) for row in lwp_rows}

    # Assigned tasks are discovered through Task-linked ToDos, matching the
    # existing Executive Dashboard convention.
    user_to_employee = {frappe.db.get_value("Employee", emp, "user_id"): emp for emp in employee_ids}
    user_ids = [user for user in user_to_employee if user]
    task_stats = {emp: {"assigned": 0, "completed": 0, "overdue": 0, "completed_on_time": 0} for emp in employee_ids}
    if user_ids:
        task_rows = frappe.db.sql(
            """
            SELECT DISTINCT td.allocated_to, t.name, t.status, t.exp_end_date
            FROM `tabToDo` td
            INNER JOIN `tabTask` t ON td.reference_type = 'Task' AND td.reference_name = t.name
            WHERE td.allocated_to IN %(users)s
              AND IFNULL(td.status, 'Open') != 'Cancelled'
              AND IFNULL(t.is_template, 0) = 0
              AND IFNULL(t.is_group, 0) = 0
              AND IFNULL(t.status, '') NOT IN ('Template', 'Cancelled')
            """,
            {"users": tuple(user_ids)},
            as_dict=True,
        )
        seen = set()
        for row in task_rows:
            emp = user_to_employee.get(row.allocated_to)
            if not emp:
                continue
            key = (emp, row.name)
            if key in seen:
                continue
            seen.add(key)
            stats = task_stats[emp]
            stats["assigned"] += 1
            deadline = getdate(row.exp_end_date) if row.exp_end_date else None
            if row.status == "Completed":
                stats["completed"] += 1
            elif deadline and deadline < end_date:
                stats["overdue"] += 1

    # Company-wide overdue active projects, counted once per project.
    project_rows = frappe.get_all(
        "Project",
        filters={
            "is_active": "Yes",
            "status": ["not in", ["Completed", "Cancelled"]],
            "expected_end_date": ["<", end_date],
        },
        fields=["name", "project_name", "expected_end_date", "status", "company"],
    )
    overdue_projects = len(project_rows)

    result = []
    for emp in employees:
        a = attendance[emp.name]
        t = task_stats[emp.name]
        result.append({
            "employee": emp.name,
            "employee_name": emp.employee_name or emp.name,
            "department": emp.department,
            "designation": emp.designation,
            "company": emp.company,
            "attendance": {
                **a,
                "lop_days": round(lop_by_employee.get(emp.name, 0), 2),
            },
            "tasks": {
                **t,
                "completion_rate": round((t["completed"] / t["assigned"] * 100), 1) if t["assigned"] else 0,
            },
        })

    totals = {
        "employees": len(result),
        "late_checkins": sum(x["attendance"]["late"] for x in result),
        "early_checkouts": sum(x["attendance"]["early"] for x in result),
        "on_time_days": sum(x["attendance"]["on_time"] for x in result),
        "lop_days": round(sum(x["attendance"]["lop_days"] for x in result), 2),
        "overdue_tasks": sum(x["tasks"]["overdue"] for x in result),
        "overdue_projects": overdue_projects,
    }
    return {
        "period": {"from_date": str(start_date), "to_date": str(end_date)},
        "summary": totals,
        "employees": result,
        "overdue_project_list": [
            {"name": p.name, "project_name": p.project_name, "expected_end_date": str(p.expected_end_date), "status": p.status, "company": p.company}
            for p in project_rows
        ],
    }