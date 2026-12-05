frappe.pages['compliance-desk-dashboard'].on_page_load = function (wrapper) {
    const page = frappe.ui.make_app_page({
        parent: wrapper,
        title: '',
        single_column: true
    });

    // The island renders its own heading.
    $(wrapper).find('.page-head').hide();

    page.main.addClass('compliance-desk-dashboard-page');

    const mountElement = document.createElement('div');
    mountElement.className = 'compliance-desk-dashboard-island';
    page.body.empty().append(mountElement);

    wrapper.compliance_desk_island = frappe.ui.mount_island(
        'one_compliance.compliance_desk',
        mountElement,
        {}
    );

    wrapper.compliance_desk_island.ready.catch(error => {
        console.error('Compliance Desk Dashboard failed to mount:', error);
    });
};
