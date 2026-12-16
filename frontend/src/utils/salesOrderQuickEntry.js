// Sales Order quick entry for Compliance Desk.
// A native frappe.ui.Dialog with the essential Sales Order fields.


const DOCTYPE = 'Sales Order'
const HEADER_FIELDS = ['company', 'customer', 'transaction_date', 'delivery_date']

const t = (text, args) => (window.__ ? window.__(text, args) : text)

function cleanItems(rows) {
    return (rows || [])
        .filter(row => row && row.item_code)
        .map(row => ({
            item_code: row.item_code,
            qty: Number(row.qty) > 0 ? Number(row.qty) : 1,
            rate: Number(row.rate) > 0 ? Number(row.rate) : null,
        }))
}

// Resolve after every pending request (and the triggers they started) is done.
function afterAjax() {
    return new Promise(resolve => window.frappe.after_ajax(resolve))
}

// Wait until the routed form for this new document is the current form.
function whenFormReady(name, callback, tries = 100) {
    const frm = window.cur_frm
    if (frm && frm.doctype === DOCTYPE && frm.doc && frm.doc.name === name) {
        callback(frm)
        return
    }
    if (tries <= 0) return
    setTimeout(() => whenFormReady(name, callback, tries - 1), 100)
}

async function fillForm(frm, values, items) {
    await afterAjax()

    // Header first, in order, so customer details use the chosen company.
    for (const fieldname of HEADER_FIELDS) {
        if (values[fieldname]) {
            await frm.set_value(fieldname, values[fieldname])
            await afterAjax()
        }
    }

    if (items.length) {
        frm.clear_table('items')
        for (const item of items) {
            const row = frm.add_child('items')
            if (values.delivery_date) row.delivery_date = values.delivery_date
            // item_code first: lets ERPNext fetch name, UOM and price list rate.
            await window.frappe.model.set_value(row.doctype, row.name, 'item_code', item.item_code)
            await afterAjax()
            await window.frappe.model.set_value(row.doctype, row.name, 'qty', item.qty)
            await afterAjax()
            if (item.rate !== null) {
                await window.frappe.model.set_value(row.doctype, row.name, 'rate', item.rate)
                await afterAjax()
            }
        }
        frm.refresh_field('items')
    }
}

export function openSalesOrderQuickEntry({ company = null, onSaved = null } = {}) {
    const frappe = window.frappe
    const today = frappe.datetime.get_today()

    const dialog = new frappe.ui.Dialog({
        title: t('New Sales Order'),
        size: 'large',
        fields: [
            {
                fieldname: 'customer',
                fieldtype: 'Link',
                options: 'Customer',
                label: t('Customer'),
                reqd: 1,
            },
            { fieldtype: 'Column Break' },
            {
                fieldname: 'company',
                fieldtype: 'Link',
                options: 'Company',
                label: t('Company'),
                reqd: 1,
                default: company || frappe.defaults.get_user_default('Company'),
            },
            { fieldtype: 'Section Break' },
            {
                fieldname: 'transaction_date',
                fieldtype: 'Date',
                label: t('Date'),
                reqd: 1,
                default: today,
            },
            { fieldtype: 'Column Break' },
            {
                fieldname: 'delivery_date',
                fieldtype: 'Date',
                label: t('Delivery Date'),
                reqd: 1,
                default: today,
            },
            { fieldtype: 'Section Break', label: t('Items') },
            {
                fieldname: 'items',
                fieldtype: 'Table',
                label: t('Items'),
                reqd: 1,
                in_place_edit: true,
                data: [{ qty: 1 }],
                fields: [
                    {
                        fieldname: 'item_code',
                        fieldtype: 'Link',
                        options: 'Item',
                        label: t('Item'),
                        in_list_view: 1,
                        reqd: 1,
                        columns: 5,
                        get_query: () => ({
                            filters: { is_sales_item: 1, disabled: 0 },
                        }),
                    },
                    {
                        fieldname: 'qty',
                        fieldtype: 'Float',
                        label: t('Qty'),
                        in_list_view: 1,
                        reqd: 1,
                        default: 1,
                        columns: 2,
                    },
                    {
                        fieldname: 'rate',
                        fieldtype: 'Currency',
                        label: t('Rate'),
                        description: t('Leave empty to use the price list rate'),
                        in_list_view: 1,
                        columns: 3,
                    },
                ],
            },
        ],
        primary_action_label: t('Save'),
        primary_action: values => save(values),
        secondary_action_label: t('Edit Full Form'),
        secondary_action: () => openFullForm(),
    })

    async function save(values) {
        const items = cleanItems(values.items)
        if (!items.length) {
            frappe.msgprint(t('Add at least one item.'))
            return
        }

        dialog.disable_primary_action()
        try {
            const doc = await frappe.xcall('frappe.client.insert', {
                doc: {
                    doctype: DOCTYPE,
                    company: values.company,
                    customer: values.customer,
                    transaction_date: values.transaction_date,
                    delivery_date: values.delivery_date,
                    items: items.map(item => ({
                        item_code: item.item_code,
                        qty: item.qty,
                        delivery_date: values.delivery_date,
                        ...(item.rate !== null ? { rate: item.rate } : {}),
                    })),
                },
            })
            dialog.hide()
            const link = `<a href="/app/sales-order/${encodeURIComponent(doc.name)}">${doc.name}</a>`
            frappe.show_alert(
                { message: t('Sales Order {0} saved as draft', [link]), indicator: 'green' },
                7
            )
            if (onSaved) onSaved(doc)
        } catch (error) {
            // frappe.xcall already shows the server message; keep the dialog open.
            console.error('Sales Order quick entry failed:', error)
        } finally {
            dialog.enable_primary_action()
        }
    }

    function openFullForm() {
        // Ignore mandatory checks here: partial input is fine for the full form.
        const values = dialog.get_values(true) || {}
        const items = cleanItems(values.items)

        frappe.model.with_doctype(DOCTYPE, () => {
            const doc = frappe.model.get_new_doc(DOCTYPE)
            dialog.hide()
            frappe.set_route('Form', DOCTYPE, doc.name)
            whenFormReady(doc.name, frm => {
                fillForm(frm, values, items).catch(error => {
                    console.error('Unable to copy quick entry values:', error)
                })
            })
        })
    }

    dialog.show()
    return dialog
}