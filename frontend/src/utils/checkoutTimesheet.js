// ============================================================
// CHECKOUT TIMESHEET POPUP
// Native Timesheet form (iframe) trimmed to the time logs table
// + total hours, with Cancel / Submit in the dialog footer.
// Resolves true only once the timesheet is submitted.
// ============================================================

import { attachFrameLoader } from './frameLoader'

// One-time style: no padding or border around the frame, so it spans
// the full dialog body (heading line to footer line, edge to edge)
function ensurePopupStyle() {
    if (document.getElementById('timesheet-popup-style')) return

    const style = document.createElement('style')
    style.id = 'timesheet-popup-style'
    style.textContent = `
        .timesheet-popup-dialog .modal-content {
            border: 0 !important;
            overflow: hidden;
        }

        .timesheet-popup-dialog .modal-body {
            padding: 0 !important;
        }

        .timesheet-popup-dialog .modal-body .form-section,
        .timesheet-popup-dialog .modal-body .section-body,
        .timesheet-popup-dialog .modal-body .form-column,
        .timesheet-popup-dialog .modal-body .frappe-control,
        .timesheet-popup-dialog .modal-body .form-group {
            padding: 0 !important;
            margin: 0 !important;
        }

        /* Blur the dashboard behind the Timesheet dialog */
        .modal-backdrop.timesheet-popup-backdrop {
            opacity: 1 !important;
            background-color: rgba(0, 0, 0, 0.5) !important;
            backdrop-filter: blur(1px) !important;
            -webkit-backdrop-filter: blur(1px) !important;
        }

        /* Preserve the taller white header section */
        .timesheet-popup-dialog .modal-header {
            position: relative;
            min-height: 64px !important;
            height: 64px !important;
            box-sizing: border-box;
            padding: 0 !important;
            border-bottom: 0 !important;
        }

        /* Position heading within the existing white header */
        .timesheet-popup-dialog .modal-header .modal-title {
            position: absolute !important;
            top: 50% !important;
            left: 16px !important;
            margin: 0 !important;
            transform: translateY(-50%) translateY(4px) !important;
        }

        .timesheet-popup-dialog .modal-header .btn-modal-close,
        .timesheet-popup-dialog .modal-header button.close {
            position: absolute !important;
            top: 18px !important;
            right: 18px !important;
            width: 30px !important;
            height: 30px !important;
            min-width: 30px !important;
            min-height: 30px !important;
            display: flex !important;
            align-items: center !important;
            justify-content: center !important;
            padding: 0 !important;
            border: 0 !important;
            border-radius: 6px !important;
            background: #f3f4f6 !important;
            color: #374151 !important;
            opacity: 1 !important;
            cursor: pointer;
            flex-shrink: 0;
        }

        .timesheet-popup-dialog .modal-header .btn-modal-close:hover,
        .timesheet-popup-dialog .modal-header button.close:hover {
            background: #e5e7eb !important;
            color: #374151 !important;
        }

        .timesheet-popup-dialog .modal-header .btn-modal-close svg,
        .timesheet-popup-dialog .modal-header button.close svg {
            width: 16px !important;
            height: 16px !important;
            color: #374151 !important;
            stroke: currentColor;
        }
    `

    document.head.appendChild(style)
}

export function openTimesheetPopup(name) {
    const frappe = window.frappe
    ensurePopupStyle()

    return new Promise((resolve) => {
        let frm = null
        let submitted = false
        let popupBackdrop = null

        const dialog = new frappe.ui.Dialog({
            title: __('Submit your timesheet to check out'),
            size: 'extra-large',
            fields: [{ fieldtype: 'HTML', fieldname: 'frame' }],
            secondary_action_label: __('Cancel'),
            secondary_action: () => dialog.hide(),
            primary_action_label: __('Submit'),
            primary_action: () => {
                if (!frm || frappe.ui.form.is_saving) return

                // Native save + submit: runs all client + server validations
                frm.save('Submit')
            },
        })

        dialog.$wrapper.addClass('timesheet-popup-dialog')

        // Apply the standard close-button icon and accessibility label.
        // Keep Frappe's original close-button element and click behaviour.
        const closeButton = dialog.$wrapper[0].querySelector(
            '.modal-header .btn-modal-close, .modal-header button.close'
        )

        if (closeButton) {
            closeButton.setAttribute('aria-label', __('Close dialog'))

            closeButton.innerHTML = `
                <svg xmlns="http://www.w3.org/2000/svg"
                    width="16" height="16"
                    viewBox="0 0 24 24"
                    fill="none"
                    stroke="currentColor"
                    stroke-width="2"
                    stroke-linecap="round"
                    stroke-linejoin="round"
                    aria-hidden="true">
                    <path d="M18 6 6 18"></path>
                    <path d="m6 6 12 12"></path>
                </svg>
            `
        }

        const iframe = document.createElement('iframe')
        iframe.className = 'timesheet-popup-frame'
        iframe.src = `/app/timesheet/${encodeURIComponent(name)}`

        Object.assign(iframe.style, {
            width: '100%',
            height: '300px',     // skeleton height until the form is measured
            border: '0',
            display: 'block',
            transition: 'height 0.15s ease, opacity 0.2s ease',
        })

        const host = dialog.fields_dict.frame.$wrapper[0]
        host.appendChild(iframe)

        // Skeleton over the frame until the trimmed form is ready
        const loader = attachFrameLoader(host, iframe, 'timesheet')

        // Only these fields stay visible
        const KEEP_FIELDS = new Set(['time_logs', 'total_hours'])
        const LAYOUT_TYPES = new Set([
            'Section Break',
            'Column Break',
            'Tab Break',
        ])

        function trimForm(form) {
            form.meta.fields.forEach((df) => {
                if (
                    LAYOUT_TYPES.has(df.fieldtype) ||
                    KEEP_FIELDS.has(df.fieldname)
                ) return

                form.toggle_display(df.fieldname, false)
            })
        }

        // Largest frame height that still fits the dialog on screen
        function maxFrameHeight() {
            const $w = dialog.$wrapper
            const header = $w.find('.modal-header').outerHeight() || 0
            const footer = $w.find('.modal-footer').outerHeight() || 0
            const modalDialog = $w.find('.modal-dialog')[0]

            const margins = modalDialog
                ? parseFloat(getComputedStyle(modalDialog).marginTop) +
                  parseFloat(getComputedStyle(modalDialog).marginBottom)
                : 56

            return Math.max(
                window.innerHeight - header - footer - margins - 2,
                300
            )
        }

        const EDITOR_SELECTOR = '.grid-row-open, .modal.show'

        let waitForm = null
        let dockObserver = null
        let sizeObserver = null
        let editorObserver = null

        iframe.addEventListener('load', () => {
            const doc = iframe.contentDocument
            const win = iframe.contentWindow

            if (!doc || !win?.frappe) return

            const style = doc.createElement('style')

            style.textContent = `
                /* Desk chrome */
                .dock,
                .body-sidebar-container,
                .navbar,
                header.navbar,
                .layout-side-section,
                .page-head,
                .form-tabs-list,
                .form-dashboard,
                .form-message,
                .form-footer {
                    display: none !important;
                }

                /* No reserved heights */
                html,
                body,
                .main-section,
                .page-container,
                .page-body,
                .page-wrapper,
                .page-content,
                .layout-main {
                    min-height: 0 !important;
                }

                body {
                    padding-top: 0 !important;
                    overflow-x: hidden;
                }
            `

            doc.head.appendChild(style)

            // Dock classes reserve space for the dock;
            // remove only when present
            const dockClasses = [
                'dock-active',
                'dock-pinned',
                'dock-open',
            ]

            const stripDock = () => {
                if (
                    dockClasses.some((c) =>
                        doc.body.classList.contains(c)
                    )
                ) {
                    doc.body.classList.remove(...dockClasses)
                }
            }

            stripDock()

            dockObserver = new MutationObserver(stripDock)
            dockObserver.observe(doc.body, {
                attributes: true,
                attributeFilter: ['class'],
            })

            // Show frame messages in the main page, on top
            win.frappe.msgprint = (...args) => frappe.msgprint(...args)

            // Row editor or any modal open inside the frame?
            const isEditorOpen = () =>
                !!doc.querySelector(EDITOR_SELECTOR)

            // Adjust iframe height
            let fitQueued = false

            const fitFrame = () => {
                if (fitQueued) return

                fitQueued = true

                requestAnimationFrame(() => {
                    fitQueued = false

                    if (isEditorOpen()) {
                        iframe.style.height =
                            `${maxFrameHeight()}px`
                        return
                    }

                    const layout = doc.querySelector('.form-layout')
                    if (!layout) return

                    const contentHeight = Math.ceil(
                        layout.getBoundingClientRect().bottom +
                        win.scrollY
                    ) + 12

                    const cap = Math.min(
                        Math.round(window.innerHeight * 0.7),
                        maxFrameHeight()
                    )

                    iframe.style.height =
                        `${Math.min(
                            Math.max(contentHeight, 160),
                            cap
                        )}px`
                })
            }

            waitForm = setInterval(() => {
                const form = win.cur_frm

                if (
                    form?.doc?.name === name &&
                    form.fields_dict?.time_logs
                ) {
                    clearInterval(waitForm)

                    frm = form
                    trimForm(frm)
                    win.scrollTo(0, 0)

                    // Remove the line under Total Working Hours
                    const totalSection = doc
                        .querySelector('[data-fieldname="total_hours"]')
                        ?.closest('.form-section')

                    if (totalSection) {
                        totalSection.style.borderBottom = '0'
                    }

                    fitFrame()

                    // Reveal once the trimmed form has been laid out
                    requestAnimationFrame(() =>
                        requestAnimationFrame(loader.reveal)
                    )

                    // Refit when rows are added or removed
                    const layout = doc.querySelector('.form-layout')

                    if (layout) {
                        sizeObserver = new ResizeObserver(fitFrame)
                        sizeObserver.observe(layout)
                    }

                    // Refit when row editor or modal opens/closes
                    editorObserver = new MutationObserver(fitFrame)

                    editorObserver.observe(doc.body, {
                        subtree: true,
                        childList: true,
                        attributes: true,
                        attributeFilter: ['class'],
                    })
                }
            }, 300)

            setTimeout(() => clearInterval(waitForm), 10000)
        })

        // Refit if browser window is resized
        const onResize = () => {
            const editorOpen =
                iframe.contentDocument?.querySelector(EDITOR_SELECTOR)

            if (editorOpen) {
                iframe.style.height = `${maxFrameHeight()}px`
            }
        }

        window.addEventListener('resize', onResize)

        // Close and resolve true as soon as document becomes submitted
        const timer = setInterval(() => {
            const form = iframe.contentWindow?.cur_frm

            if (
                form?.doc?.name === name &&
                form.doc.docstatus === 1
            ) {
                submitted = true
                dialog.hide()
            }
        }, 500)

        dialog.onhide = () => {
            clearInterval(timer)
            clearInterval(waitForm)

            dockObserver?.disconnect()
            sizeObserver?.disconnect()
            editorObserver?.disconnect()

            window.removeEventListener('resize', onResize)

            // Remove the blur class from the backdrop
            popupBackdrop?.classList.remove('timesheet-popup-backdrop')

            resolve(submitted)

            // Free the embedded Desk page and drop dialog from DOM
            setTimeout(() => {
                iframe.src = 'about:blank'
                dialog.$wrapper.remove()
            }, 400)
        }

        dialog.show()

        // Apply blur to the newly created modal backdrop
        requestAnimationFrame(() => {
            const backdrops = document.querySelectorAll('.modal-backdrop')
            popupBackdrop = backdrops[backdrops.length - 1] || null

            if (popupBackdrop) {
                popupBackdrop.classList.add('timesheet-popup-backdrop')
            }
        })
    })
}