frappe.pages['hr-overview'].on_page_load = function (wrapper) {
    const page = frappe.ui.make_app_page({
        parent: wrapper,
        title: __('HR Dashboard'),
        single_column: true
    });

    $(wrapper).find('.page-head').hide();

    page.main.addClass('hr-overview-page');

    const mountElement = document.createElement('div');
    mountElement.className = 'hr-overview-island';

    page.body.empty().append(mountElement);

    wrapper.hr_overview_island = frappe.ui.mount_island(
        'one_compliance.hr_overview',
        mountElement,
        {}
    );

    wrapper.hr_overview_island.ready.catch(error => {
        console.error('HR Dashboard failed to mount:', error);
    });
};
