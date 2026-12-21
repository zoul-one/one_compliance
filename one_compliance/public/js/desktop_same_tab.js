// Open One Compliance dashboard desktop icons in the same tab.
//
// Frappe v16 turns every "External" desktop icon link into a full URL and
// gives it target="_blank" (desktop_icons.bundle.js get_route / icon render),
// so our dashboard icons would open a new tab. For our own pages only, this
// cancels that and routes inside the desk instead.
(function () {
    const SAME_TAB_PAGES = [
        "employee-executive-dashboard",
        "employee-associate-dashboard",
        "employee-manager-dashboard",
        "hr-overview",
        "compliance-desk-dashboard",
    ];

    function pageFromLink(anchor) {
        let url;
        try {
            url = new URL(anchor.href, window.location.origin);
        } catch (e) {
            return null;
        }
        if (url.origin !== window.location.origin) return null;
        const match = url.pathname.match(/^\/(?:app|desk)\/([^/?#]+)\/?$/);
        return match && SAME_TAB_PAGES.includes(match[1]) ? match[1] : null;
    }

    function closeOpenDialogs() {
        // The desktop folder popup is a modal; close it before routing.
        (frappe.ui.open_dialogs || []).slice().forEach((dialog) => dialog.hide && dialog.hide());
        $(".modal.show").modal("hide");
    }

    document.addEventListener(
        "click",
        function (event) {
            // Keep the browser's own new-tab gestures working.
            if (event.defaultPrevented || event.button !== 0) return;
            if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;

            const anchor = event.target.closest && event.target.closest("a[href]");
            if (!anchor || anchor.target !== "_blank") return;

            const page = pageFromLink(anchor);
            if (!page) return;

            event.preventDefault();
            event.stopPropagation();
            closeOpenDialogs();
            frappe.set_route(page);
        },
        true
    );
})();
