(function () {
	'use strict';

	const PREFIX = 'one-compliance-active-timer-';
	let filterWorkingStatus = false;

	// =========================
	// CSS Injection
	// =========================
	function injectStyles() {
	const Z_INDEX = 1040;
	const style = document.createElement('style');

	style.textContent = `
		#oc-timer-wrap {
		position: fixed;
		bottom: 20px;
		right: 20px;
		z-index: ${Z_INDEX};
		}

		#oc-timer-box {
		background: #ff851b;
		color: white;
		padding: 10px 15px;
		border-radius: 8px;

		display: flex;
		align-items: center;
		gap: 10px;

		font-weight: bold;
		font-size: 14px;

		cursor: pointer;

		box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);

		position: relative;
		z-index: 2;

		text-decoration: none;
		white-space: nowrap;

		font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto,
			Helvetica, Arial, sans-serif;
		}

		#oc-timer-wrap::before {
		content: '';
		position: absolute;
		top: -2px;
		left: -2px;
		right: -2px;
		bottom: -2px;

		border-radius: 10px;
		pointer-events: none;

		box-shadow: 0 0 0 2px rgba(255, 133, 27, 0.9);
		animation: oc-border-blink 1.2s infinite;
		}

		@keyframes oc-border-blink {
		0% {
			opacity: 1;
			box-shadow: 0 0 0 2px rgba(255, 133, 27, 0.9);
		}
		50% {
			opacity: 0.3;
			box-shadow: 0 0 0 2px rgba(255, 133, 27, 0.3);
		}
		100% {
			opacity: 1;
			box-shadow: 0 0 0 2px rgba(255, 133, 27, 0.9);
		}
		}
	`;

	document.documentElement.appendChild(style);
	}

	// =========================
	// Utilities
	// =========================

	/**
	 * Escape HTML to prevent XSS
	 * @param {string} str
	 * @returns {string}
	 */
	function esc(str) {
		if (!str) return '';
		return String(str)
			.replace(/&/g, '&amp;')
			.replace(/</g, '&lt;')
			.replace(/>/g, '&gt;')
			.replace(/"/g, '&quot;');
	}

	/**
	 * Get active timer data from localStorage (fallback/cache)
	 * @returns {Array<Object>}
	 */
	function getActiveData() {
		const match = document.cookie.match(/(?:^|; )user_id=([^;]*)/);
		const user = match ? decodeURIComponent(match[1]) : null;

		if (user) {
			const data = localStorage.getItem(PREFIX + user);
			if (data) {
				try {
					const parsed = JSON.parse(data);
					return Array.isArray(parsed) ? parsed : [parsed];
				} catch (e) {
					console.warn('Invalid timer data in localStorage', e);
				}
			}
		}

		for (let i = 0; i < localStorage.length; i++) {
			const key = localStorage.key(i);
			if (key && key.startsWith(PREFIX)) {
				try {
					const data = JSON.parse(localStorage.getItem(key));
					return Array.isArray(data) ? data : [data];
				} catch (e) {
					console.warn('Error parsing fallback timer data', e);
				}
			}
		}

		return [];
	}

	/**
	 * Generate HTML for timer display
	 * @param {Array<Object>} timers
	 * @returns {string}
	 */
	function getHTML(timers) {
		if (!timers || timers.length === 0) return '';

		const icon =
			'<i class="fas fa-stopwatch" style="font-size:1.2em;"></i>';

		let content = '';

		if (timers.length <= 3) {
			const lines = timers.map((d) => {
				const project = d.project ? esc(d.project) + ': ' : '';
				const time = esc(d.formatted_start_time || d.start_time);

				return (
					'<div>' +
					'Timer is ON: ' +
					project +
					esc(d.subject) +
					' (' +
					time +
					')' +
					'</div>'
				);
			});

			content =
				'<div style="display:flex;flex-direction:column;gap:2px;">' +
				lines.join('') +
				'</div>';
		} else {
			content =
				'<span>Timer is ON: ' +
				timers.length +
				' Tasks running</span>';
		}

		return icon + '<div style="margin-left:10px;">' + content + '</div>';
	}

	// =========================
	// Render
	// =========================

	/**
	 * Render floating timer UI
	 * @returns {boolean}
	 */
	function render() {
		if (document.getElementById('oc-timer-wrap')) return true;
		if (!document.body) return false;

		const wrap = document.createElement('div');
		wrap.id = 'oc-timer-wrap';

		const link = document.createElement('a');
		link.id = 'oc-timer-box';
		link.href = '/app/task-management-tool';

		const timers = getActiveData();

		if (timers.length > 0) {
			link.innerHTML = getHTML(timers);
			wrap.style.display = 'block';
		} else {
			link.style.display = 'none';
			wrap.style.display = 'none';
		}

		link.addEventListener('click', function (e) {
			if (window.frappe && frappe.set_route) {
				e.preventDefault();
				if (filterWorkingStatus) {
					frappe.route_options = {
						status: 'Working',
					};
				} else {
					frappe.route_options = null;
				}
				frappe.set_route('task-management-tool');
			}
		});

		wrap.appendChild(link);
		document.body.appendChild(wrap);

		return true;
	}

	/**
	 * Boot renderer safely
	 */
	function boot() {
		if (!render()) {
			setTimeout(boot, 10);
		}
	}

	// =========================
	// Sync with Frappe Backend
	// =========================

	/**
	 * Start real-time sync with backend
	 */
	function startSync() {
		if (!window.frappe || !frappe.call || !window.jQuery) {
			setTimeout(startSync, 100);
			return;
		}

		/**
		 * Update UI with timer data
		 * @param {Array|Object|null} data
		 */
		function update(data) {
			const el = document.getElementById('oc-timer-box');
			const wrap = document.getElementById('oc-timer-wrap');
			if (!el) return;

			const timers = Array.isArray(data)
				? data
				: data
				? [data]
				: [];

			const user =
				(frappe.session && frappe.session.user) ||
				(frappe.boot && frappe.boot.user && frappe.boot.user.name);

			if (timers.length > 0) {
				if (frappe.datetime) {
					timers.forEach((t) => {
						if (t.start_time) {
							t.formatted_start_time =
								frappe.datetime.str_to_user(t.start_time);
						}
					});
				}

				el.innerHTML = getHTML(timers);
				el.style.display = 'flex';
				if (wrap) wrap.style.display = 'block';

				if (user) {
					localStorage.setItem(PREFIX + user, JSON.stringify(timers));
				}
			} else {
				el.style.display = 'none';
				if (wrap) wrap.style.display = 'none';

				if (user) {
					localStorage.removeItem(PREFIX + user);
				}
			}
		}

		// Custom event
		$(document).on('one-compliance-timer-changed', function (e, data) {
			update(data);
		});

		// Realtime event
		if (frappe.realtime) {
			frappe.realtime.on('one_compliance_timer_update', update);
		}

		// Initial fetch
		frappe.call({
			method:
				'one_compliance.one_compliance.page.task_management_tool.task_management_tool.get_active_timer',
			callback: function (r) {
				update(r.message);
			},
		});

		frappe.call({
			method: 'one_compliance.one_compliance.page.task_management_tool.task_management_tool.get_timer_click_setting',
			callback: function (r) {
				filterWorkingStatus = !!r.message;
			}
		});
	}

	// =========================
	// Ad-hoc Events
	// =========================

	/**
	 * Start a synthetic task timer for an ad-hoc event
	 */
	window.start_active_event_timer = function () {
		frappe.call({
			method:
				'one_compliance.one_compliance.page.task_management_tool.task_management_tool.check_active_timer',
			callback: function (r) {
				if (r.message) {
					frappe.msgprint(r.message);
				} else {
					const user = frappe.session.user;
					const start_time = frappe.datetime.now_datetime();

					frappe.call({
						method:
							'one_compliance.one_compliance.page.task_management_tool.task_management_tool.start_active_timer',
						args: {
							task: '',
							project: '',
							subject: 'Ad-hoc Event',
							is_ad_hoc_event: 1,
						},
						callback: function (r) {
							$(document).trigger('one-compliance-timer-changed', [
								r.message,
							]);
							$(document).trigger('one-compliance-refresh-tools');
						},
					});
				}
			},
		});
	};

	/**
	 * Show dialog to finalize an ad-hoc event
	 * @param {string} start_time
	 * @param {string} subject
	 */
	window.show_add_event_dialog = function (start_time, subject) {
		frappe.model.with_doctype('Event', function () {
			const meta = frappe.get_meta('Event');
			const catField = meta.fields.find(
				(f) => f.fieldname === 'event_category'
			);
			const options = catField ? catField.options.split('\n') : [];

			const d = new frappe.ui.Dialog({
				title: __('Add Event'),
				fields: [
					{
						label: __('Subject'),
						fieldname: 'subject',
						fieldtype: 'Data',
						reqd: 1,
						default: subject || 'Ad-hoc Event',
					},
					{
						label: __('Starts On'),
						fieldname: 'start_time',
						fieldtype: 'Datetime',
						read_only: 1,
						default: start_time,
					},
					{
						label: __('Company'),
						fieldname: 'company',
						fieldtype: 'Link',
						options: 'Company',
						reqd: 1,
						default: frappe.defaults.get_user_default('company'),
					},
					{
						label: __('Client'),
						fieldname: 'customer',
						fieldtype: 'Link',
						options: 'Customer',
					},
					{
						label: __('Event Category'),
						fieldname: 'event_category',
						fieldtype: 'Select',
						options: options,
						reqd: 1,
					},
					{
						label: __('Description'),
						fieldname: 'description',
						fieldtype: 'Small Text',
					},
					{
						label: __('Ends On'),
						fieldname: 'ends_on',
						fieldtype: 'Datetime',
						reqd: 1,
						default: frappe.datetime.now_datetime(),
					},
				],
				primary_action_label: __('Add Timesheet'),
				primary_action(values) {
					if (values.ends_on <= values.start_time) {
						frappe.msgprint(__('Ends On must be after Starts On'));
						return;
					}
					d.disable_primary_action();
					frappe.call({
						method:
							'one_compliance.one_compliance.page.task_management_tool.task_management_tool.create_event_from_tool',
						args: values,
						callback: function (r) {
							if (r.message) {
								frappe.show_alert({
									message: __('Event and Timesheet created successfully'),
									indicator: 'green',
								});
								d.hide();
								$(document).trigger('one-compliance-timer-changed', [[]]);
								$(document).trigger('one-compliance-refresh-tools');
							}
						},
						always: function () {
							d.enable_primary_action();
						},
					});
				},
			});
			d.show();
		});
	};

	// =========================
	// Workspace Onboarding Controls
	// =========================

	function setupWorkspaceOnboardingButtons() {
		if (!window.frappe || !frappe.router) return;

		const ONBOARDING_TITLE = 'Getting Started with One Compliance';
		const ONBOARDING_NAME = 'One Compliance Onboarding';
		// progress is kept per user on the server, see one_compliance/api/onboarding.py
		const ONBOARDING_API = 'one_compliance.one_compliance.api.onboarding.';

		// Frappe's "Dismiss" hides the guide for 24 hours in this browser; undo that
		function clearDismissed() {
			try {
				let dismissed = JSON.parse(
					localStorage.getItem('dismissed-onboarding') || '{}'
				);
				if (dismissed && dismissed[ONBOARDING_TITLE]) {
					delete dismissed[ONBOARDING_TITLE];
					localStorage.setItem('dismissed-onboarding', JSON.stringify(dismissed));
				}
			} catch (err) {
				console.error('Error clearing dismissed onboarding', err);
			}
		}

		function reloadWithAlert(message) {
			frappe.show_alert({ message: message, indicator: 'green' });
			setTimeout(function () {
				window.location.reload();
			}, 300);
		}

		// Show the guide again for this user, even if they have finished it
		function restoreOnboarding() {
			frappe.call({
				method: ONBOARDING_API + 'show_onboarding',
				freeze: true,
				callback: function () {
					clearDismissed();
					reloadWithAlert(__('Onboarding guide restored'));
				},
			});
		}

		// Start the tutorial again from the first step, for this user only
		function resetOnboarding() {
			frappe.confirm(
				__('Reset your onboarding progress and start again from the first step? This only affects you.'),
				function () {
					frappe.call({
						method: ONBOARDING_API + 'reset_onboarding',
						freeze: true,
						freeze_message: __('Resetting Onboarding...'),
						callback: function () {
							clearDismissed();
							reloadWithAlert(__('Onboarding progress reset successfully'));
						},
					});
				}
			);
		}

		// The guide's "Done" button (shown once every step is finished) only hides it on the
		// page. Tell the server too, so a guide brought back with "Show Onboarding" goes away
		// again for this user.
		function patchOnboardingDone() {
			const Widget = frappe.widget && frappe.widget.widget_factory && frappe.widget.widget_factory.onboarding;
			if (!Widget || Widget.prototype.__oc_patched) return;

			const original_hide = Widget.prototype.hide;
			Widget.prototype.hide = function () {
				const finished = this.label === ONBOARDING_NAME && this.steps
					&& this.get_required_steps().every((step) => step.is_complete || step.is_skipped);
				if (finished) {
					frappe.xcall(ONBOARDING_API + 'hide_onboarding');
				}
				return original_hide.apply(this, arguments);
			};
			Widget.prototype.__oc_patched = true;
		}

		patchOnboardingDone();

		function getWorkspacePage() {
			if (frappe.workspace && frappe.workspace.page) {
				return frappe.workspace.page;
			}
			const cur_page = frappe.container && frappe.container.page;
			if (cur_page && cur_page.page) {
				return cur_page.page;
			}
			for (let key in (frappe.pages || {})) {
				if (key.toLowerCase().includes('one compliance') || key.toLowerCase().includes('one-compliance')) {
					return frappe.pages[key].page || frappe.pages[key];
				}
			}
			return null;
		}

		function checkAndAddButtons() {
			const route = (frappe.get_route && frappe.get_route()) || [];
			const route_str = ((frappe.get_route_str && frappe.get_route_str()) || route.join('/')).toLowerCase();

			const is_one_compliance =
				route_str.includes('one compliance') ||
				route_str.includes('one-compliance') ||
				(route[0] && route[0].toLowerCase() === 'workspaces' && route[1] && route[1].toLowerCase() === 'one compliance');

			if (!is_one_compliance) return;

			// Locate 3-dots menu button / menu group across Frappe header variants
			const $dots = $(
				'.page-head:visible .menu-btn-group, ' +
				'.page-head:visible [data-label="Menu"], ' +
				'.page-head:visible button[aria-label="Menu"], ' +
				'.page-head:visible button:has([href*="dot-horizontal"]), ' +
				'.page-actions:visible .menu-btn-group, ' +
				'.page-actions:visible button:has([href*="dot-horizontal"])'
			).first();

			const $custom_actions = $(
				'.page-head:visible .custom-actions, ' +
				'.layout-main-section .custom-actions:visible, ' +
				'.page-actions:visible .custom-actions'
			).first();

			const $std_actions = $(
				'.page-head:visible .standard-actions, ' +
				'.page-actions:visible .standard-actions'
			).first();

			let $btn_group = $('#oc-onboarding-btn-group');

			if ($btn_group.length) {
				// Ensure it remains positioned BEFORE the 3 dots
				if ($dots.length && ($dots.nextAll().filter('#oc-onboarding-btn-group').length || $btn_group.prevAll().filter('.menu-btn-group, button:has([href*="dot-horizontal"])').length)) {
					$dots.before($btn_group);
				}
				return;
			}

			$btn_group = $(`
				<div class="dropdown inline-block mr-2" id="oc-onboarding-btn-group" style="display: inline-flex; align-items: center; vertical-align: middle; margin-right: 8px;">
					<button class="btn btn-default btn-xs dropdown-toggle" type="button" data-toggle="dropdown" data-bs-toggle="dropdown" aria-haspopup="true" aria-expanded="false">
						${__('Onboarding')}
					</button>
					<div class="dropdown-menu dropdown-menu-right">
						<a class="dropdown-item" href="#" id="oc-show-onboarding-btn">
							<i class="fa fa-eye fa-fw mr-2"></i>${__('Show Onboarding')}
						</a>
						<a class="dropdown-item text-danger" href="#" id="oc-reset-onboarding-btn" style="color: #e24c4c !important;">
							<i class="fa fa-refresh fa-fw mr-2 text-danger" style="color: #e24c4c !important;"></i>${__('Reset Onboarding Progress')}
						</a>
					</div>
				</div>
			`);

			// Position strictly BEFORE (to the left of) the 3-dots button
			if ($custom_actions.length) {
				$custom_actions.removeClass('hide hidden-xs hidden-md');
				$custom_actions.append($btn_group);
			} else if ($dots.length) {
				$dots.before($btn_group);
			} else if ($std_actions.length) {
				$std_actions.before($btn_group);
			} else {
				const $page_actions = $(
					'.page-head:visible .page-actions, .layout-main-section .page-actions:visible'
				).first();
				if ($page_actions.length) {
					$page_actions.prepend($btn_group);
				} else {
					$('.page-head:visible').first().prepend($btn_group);
				}
			}

			$('#oc-show-onboarding-btn').on('click', function (e) {
				e.preventDefault();
				restoreOnboarding();
			});

			$('#oc-reset-onboarding-btn').on('click', function (e) {
				e.preventDefault();
				resetOnboarding();
			});
		}

		if (frappe.router && frappe.router.on) {
			frappe.router.on('change', function () {
				setTimeout(checkAndAddButtons, 200);
				setTimeout(checkAndAddButtons, 600);
				setTimeout(checkAndAddButtons, 1200);
			});
		}

		// Workspace view render hook
		$(document).on('workspace-page-loaded', function () {
			setTimeout(checkAndAddButtons, 200);
		});

		setInterval(function () {
			// frappe.get_route_str() throws while the router has no route yet (page loading).
			let route_str = '';
			try {
				const route = (frappe.get_route && frappe.get_route()) || [];
				route_str = (route.join ? route.join('/') : String(route || '')).toLowerCase();
			} catch (e) {
				return;
			}
			if ((route_str.includes('one compliance') || route_str.includes('one-compliance')) && !$('#oc-onboarding-btn-group').length) {
				checkAndAddButtons();
			}
		}, 800);
	}

	// =========================
	// Init
	// =========================
	injectStyles();
	boot();
	startSync();
	setupWorkspaceOnboardingButtons();
})();