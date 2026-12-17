

import { attachFrameLoader } from './frameLoader'

function ensurePopupStyle() {
    if (document.getElementById('document-comments-popup-style')) return
    const style = document.createElement('style')
    style.id = 'document-comments-popup-style'
    style.textContent = `
        .document-comments-dialog .modal-content {
            border: 0 !important;
            overflow: hidden;
        }
        .document-comments-dialog .modal-body { padding: 0 !important; }
        .document-comments-dialog .modal-body .form-section,
        .document-comments-dialog .modal-body .section-body,
        .document-comments-dialog .modal-body .form-column,
        .document-comments-dialog .modal-body .frappe-control,
        .document-comments-dialog .modal-body .form-group {
            padding: 0 !important;
            margin: 0 !important;
        }
        body.document-comments-backdrop-active .modal-backdrop {
            background-color: rgba(0, 0, 0, 0.5) !important;
            backdrop-filter: blur(1px) !important;
        }
        /* Standard One Compliance modal close button */
        .document-comments-dialog .modal-header {
            position: relative;
            min-height: 56px !important;
            box-sizing: border-box;
            padding: 18px 64px 10px 16px !important;
            display: flex;
            align-items: center;
        }

        /* Move the heading down without changing the header layout */
        .document-comments-dialog .modal-header .modal-title {
            position: relative;
            top: 0;
        }

        .document-comments-dialog .modal-header .btn-modal-close,
        .document-comments-dialog .modal-header button.close,
        .document-comments-dialog .modal-header .btn-close {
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

        .document-comments-dialog .modal-header .btn-modal-close:hover,
        .document-comments-dialog .modal-header button.close:hover,
        .document-comments-dialog .modal-header .btn-close:hover {
            background: #e5e7eb !important;
        }

        .document-comments-dialog .modal-header .btn-modal-close svg,
        .document-comments-dialog .modal-header button.close svg,
        .document-comments-dialog .modal-header .btn-close svg {
            width: 16px !important;
            height: 16px !important;
            color: #374151 !important;
        }

        /* Linked project strip (Task popups), right under the heading line */
        .document-comments-dialog .document-comments-context {
            display: flex;
            align-items: center;
            gap: 6px;
            padding: 10px 16px;
            border-bottom: 1px solid var(--border-color, #ededed);
            color: var(--text-muted, #6b7280);
            font-size: var(--text-sm, 12px);
            overflow-wrap: anywhere;
        }
        .document-comments-dialog .document-comments-context strong {
            color: var(--text-color, #1f2937);
            font-weight: 500;
        }
        .document-comments-dialog .document-comments-context svg {
            width: 14px;
            height: 14px;
            flex-shrink: 0;
        }
    `
    document.head.appendChild(style)
}

function routeSlug(doctype) {
    return doctype.toLowerCase().replace(/ /g, '-')
}

/**
 * @param {string} doctype  'Project' | 'Task'
 * @param {string} name     document name
 * @param {string} subject  shown in the dialog title
 * @param {{ project?: string, projectName?: string }} context
 *        Task only: linked project (looked up if not given)
 */
export function openDocumentCommentsPopup(doctype, name, subject = '', context = {}) {
    const frappe = window.frappe
    if (!doctype || !name) return
    ensurePopupStyle()

    const dialog = new frappe.ui.Dialog({
        title: subject
            ? `${__(doctype)}: ${subject}`
            : `${__(doctype)} ${name}`,
        size: 'large',
        fields: [
            { fieldtype: 'HTML', fieldname: 'context' },
            { fieldtype: 'HTML', fieldname: 'frame' },
        ],
    })
    dialog.$wrapper.addClass('document-comments-dialog')
    // Apply standard close button styling while preserving Frappe's click handler
    const closeButton = dialog.$wrapper[0].querySelector(
        '.modal-header .btn-modal-close, .modal-header button.close, .modal-header .btn-close'
    )

    if (closeButton) {
        closeButton.setAttribute('aria-label', __('Close dialog'))

        closeButton.innerHTML = `
            <svg
                xmlns="http://www.w3.org/2000/svg"
                width="16"
                height="16"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                stroke-width="2"
                stroke-linecap="round"
                stroke-linejoin="round"
            >
                <path d="M18 6 6 18"></path>
                <path d="m6 6 12 12"></path>
            </svg>
        `
    }

    // ----- Linked project strip (Task only) -----
    const $context = dialog.fields_dict.context.$wrapper

    function renderProjectContext(projectId, projectName) {
        if (!projectId && !projectName) return
        const esc = frappe.utils.escape_html
        $context.html(`
            <div class="document-comments-context">
                <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none"
                    stroke="currentColor" stroke-width="2" stroke-linecap="round"
                    stroke-linejoin="round" aria-hidden="true">
                    <path d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"></path>
                </svg>
                <span>${esc(__('Project'))}:</span>
                <strong>${esc(projectName || projectId)}</strong>
                ${projectName && projectId && projectName !== projectId
                    ? `<span>(${esc(projectId)})</span>`
                    : ''}
            </div>
        `)
    }

    if (doctype === 'Task') {
        if (context.project || context.projectName) {
            renderProjectContext(context.project, context.projectName)
        } else {
            // Not passed in: look up the Task's project
            frappe.db.get_value('Task', name, 'project')
                .then(async ({ message }) => {
                    const projectId = message?.project
                    if (!projectId) return
                    const { message: project } = await frappe.db.get_value(
                        'Project', projectId, 'project_name'
                    )
                    renderProjectContext(projectId, project?.project_name)
                })
                .catch(() => { /* strip simply stays hidden */ })
        }
    }

    // ----- Native footer in an iframe -----
    const iframe = document.createElement('iframe')
    iframe.className = 'document-comments-frame'
    iframe.src = `/app/${routeSlug(doctype)}/${encodeURIComponent(name)}`
    Object.assign(iframe.style, {
        width: '100%',
        height: '320px',      // skeleton height until the footer is measured
        border: '0',
        display: 'block',
        transition: 'height 0.15s ease, opacity 0.2s ease',
    })
    const host = dialog.fields_dict.frame.$wrapper[0]
    host.appendChild(iframe)

    // Skeleton over the frame until the footer is ready
    const loader = attachFrameLoader(host, iframe, 'comments')

    const LAYOUT_TYPES = new Set(['Section Break', 'Column Break', 'Tab Break'])

    // Hide every field: view only, the document is untouched
    function hideAllFields(form) {
        form.meta.fields.forEach((df) => {
            if (LAYOUT_TYPES.has(df.fieldtype)) return
            form.toggle_display(df.fieldname, false)
        })
    }

    let waitForm = null
    let dockObserver = null
    let sizeObserver = null

    iframe.addEventListener('load', () => {
        const doc = iframe.contentDocument
        const win = iframe.contentWindow
        if (!doc || !win?.frappe) return   // blanked on close

        const noComments = __('No comments yet').replace(/"/g, '\\"')
        const style = doc.createElement('style')
        style.textContent = `
            /* Desk chrome + form header and body: only the footer stays */
            .dock,
            .body-sidebar-container,
            .navbar, header.navbar,
            .layout-side-section,
            .page-head,
            .form-tabs-list,
            .form-dashboard,
            .form-message { display: none !important; }

            html, body,
            .main-section, .page-container, .page-body,
            .page-wrapper, .page-content, .layout-main {
                min-height: 0 !important;
            }
            body { padding-top: 0 !important; overflow-x: hidden; }

            /* ---- Comments only: comment box + comment cards ---- */
            /* Hide every timeline row that is not a comment,
               but never the row holding the comment box */
            .form-footer .timeline-item:not([data-doctype="Comment"]):not(:has(.comment-input-wrapper, .comment-box)) {
                display: none !important;
            }

            /* Empty state when there are no comments yet */
            .form-footer .timeline-items:not(:has(.timeline-item[data-doctype="Comment"]))::after {
                content: "${noComments}";
                display: block;
                padding: 12px 0 4px;
                color: var(--text-muted);
                font-size: var(--text-sm);
            }
        `
        doc.head.appendChild(style)

        // Dock classes reserve space for the dock; remove only when present
        const dockClasses = ['dock-active', 'dock-pinned', 'dock-open']
        const stripDock = () => {
            if (dockClasses.some((c) => doc.body.classList.contains(c))) {
                doc.body.classList.remove(...dockClasses)
            }
        }
        stripDock()
        dockObserver = new MutationObserver(stripDock)
        dockObserver.observe(doc.body, { attributes: true, attributeFilter: ['class'] })

        // Frame messages (errors, confirms) show in the main page, on top
        win.frappe.msgprint = (...args) => frappe.msgprint(...args)

        // Frame height = footer bottom, capped at 75% of the screen
        let fitQueued = false
        const fitFrame = () => {
            if (fitQueued) return
            fitQueued = true
            requestAnimationFrame(() => {
                fitQueued = false
                const footer = doc.querySelector('.form-footer')
                if (!footer) return
                const contentHeight = Math.ceil(
                    footer.getBoundingClientRect().bottom + win.scrollY
                ) + 16
                const maxHeight = Math.round(window.innerHeight * 0.75)
                iframe.style.height = `${Math.min(Math.max(contentHeight, 200), maxHeight)}px`
            })
        }

        waitForm = setInterval(() => {
            const form = win.cur_frm
            if (form?.doc?.name === name && doc.querySelector('.form-footer')) {
                clearInterval(waitForm)
                hideAllFields(form)
                win.scrollTo(0, 0)
                fitFrame()

                // Reveal once the trimmed footer has been laid out
                requestAnimationFrame(() => requestAnimationFrame(loader.reveal))

                // Refit when comments are added, edited or activity is toggled
                const footer = doc.querySelector('.form-footer')
                sizeObserver = new ResizeObserver(fitFrame)
                sizeObserver.observe(footer)

                // Focus the native comment box
                setTimeout(() => {
                    doc.querySelector('.form-footer .comment-input-wrapper .ql-editor')?.focus()
                }, 250)
            }
        }, 300)
        setTimeout(() => clearInterval(waitForm), 10000)
    })

    dialog.onhide = () => {
        document.body.classList.remove('document-comments-backdrop-active')
        clearInterval(waitForm)
        dockObserver?.disconnect()
        sizeObserver?.disconnect()

        // Free the embedded Desk page and drop the dialog from the DOM
        setTimeout(() => {
            iframe.src = 'about:blank'
            dialog.$wrapper.remove()
        }, 400)
    }
    document.body.classList.add('document-comments-backdrop-active')
    dialog.show()
}