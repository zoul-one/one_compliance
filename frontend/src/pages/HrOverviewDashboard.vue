<template>
    <div class="hr-dashboard">
        <!-- HEADER -->
        <header class="hr-header">
            <div class="hr-title">
                <span class="title-icon">
                    <img :src="HR_ICON" alt="" />
                </span>
                <div>
                    <h2>HR Dashboard</h2>
                    <p>{{ todayLabel }}</p>
                </div>
            </div>
            <div class="hr-actions">
                <!-- NEW RECORD DROPDOWN (custom, keeps the action icons) -->
                <div ref="newMenuRef" class="new-menu" @keydown.esc="closeNewMenu">
                    <Button
                        size="sm"
                        variant="solid"
                        aria-haspopup="menu"
                        :aria-expanded="showNewMenu"
                        @click="toggleNewMenu"
                    >
                        <template #prefix>
                            <Icon name="lucide-plus" />
                        </template>
                        Quick Actions
                        <template #suffix>
                            <Icon
                                :name="showNewMenu ? 'lucide-chevron-up' : 'lucide-chevron-down'"
                                class="new-menu-chevron"
                            />
                        </template>
                    </Button>
                    <div v-if="showNewMenu" class="new-menu-panel" role="menu">
                        <button
                            v-for="action in quickActions"
                            :key="action.label"
                            type="button"
                            role="menuitem"
                            class="new-menu-item"
                            @click="runQuickAction(action)"
                        >
                            <span class="quick-icon" :class="`tone-${action.tone}`">
                                <Icon :name="action.icon" />
                            </span>
                            <span class="quick-text">
                                <span class="quick-label">{{ action.label }}</span>
                                <span class="quick-hint">{{ action.hint }}</span>
                            </span>
                        </button>
                    </div>
                </div>
                <Button
                    size="sm"
                    variant="subtle"
                    @click="openList('Employee', { status: 'Active' })"
                >
                    <template #prefix>
                        <Icon name="lucide-contact" />
                    </template>
                    Employees
                </Button>
                <Button
                    size="sm"
                    variant="ghost"
                    title="Refresh"
                    aria-label="Refresh"
                    :loading="anyLoading"
                    @click="reloadAll"
                >
                    <Icon name="lucide-refresh-cw" />
                </Button>
            </div>
        </header>

        <!-- ERROR -->
        <div v-if="dashboardError" class="hr-error">
            <span>{{ dashboardError }}</span>
            <Button size="sm" @click="dashboardResource.reload()">Retry</Button>
        </div>

        <!-- KPI CARDS -->
        <section class="stat-grid">
            <div
                v-for="(card, index) in statCards"
                :key="card.key"
                class="stat-card"
                :class="[`tone-${card.tone}`, { 'align-right': index === statCards.length - 1 }]"
                tabindex="0"
            >
                <div class="stat-card-header">
                    <span class="stat-icon">
                        <Icon :name="card.icon" />
                    </span>
                    <span class="stat-label">{{ card.label }}</span>
                </div>

                <template v-if="dashboardLoading && !hasData">
                    <Skeleton class="stat-value-skeleton" />
                    <Skeleton class="stat-caption-skeleton" />
                    <Skeleton class="stat-bar-skeleton" />
                </template>
                <template v-else>
                    <div class="stat-value">{{ hasData ? card.value : '—' }}</div>
                    <div class="stat-caption">
                        of {{ totalEmployees }} employees
                        <span class="stat-percent">{{ card.percent }}%</span>
                    </div>
                    <div class="stat-track">
                        <div class="stat-fill" :style="{ width: `${card.percent}%` }"></div>
                    </div>
                </template>

                <!-- HOVER LIST -->
                <div v-if="hasData" class="stat-popup">
                    <div class="stat-popup-title">
                        {{ card.label }}
                        <span class="stat-popup-count">{{ card.rows.length }}</span>
                    </div>
                    <div v-if="!card.rows.length" class="stat-popup-empty">
                        {{ card.empty }}
                    </div>
                    <template v-else>
                        <button
                            v-for="row in card.rows"
                            :key="row.name || row.employee"
                            type="button"
                            class="stat-popup-row"
                            @click="openDoc(card.doctype, card.docName(row))"
                        >
                            <span class="avatar small" :class="avatarTone(row.employee_name)">
                                {{ initials(row.employee_name) }}
                            </span>
                            <span class="stat-popup-main">
                                <span class="person-name">{{ row.employee_name || row.employee }}</span>
                                <span class="person-meta">{{ card.meta(row) }}</span>
                            </span>
                        </button>
                    </template>
                </div>
            </div>
        </section>

        <!-- TABLE PANELS: 3 per row on wide screens, 2 per row below -->
        <div class="panel-area">
        <!-- ROW 1: PRESENT / NOT CHECKED IN / LEAVE REQUESTS -->
        <section class="panel-grid">
            <!-- PRESENT EMPLOYEES -->
            <div class="hr-panel">
                <div class="panel-header">
                    <div class="panel-heading">
                        <span class="panel-icon tone-green"><Icon name="lucide-user-check" /></span>
                        <div>
                            <h3>Present Employees</h3>
                            <p>Latest check-in or check-out today</p>
                        </div>
                    </div>
                    <button
                        type="button"
                        class="panel-link"
                        @click="openList('Employee Checkin', todayCheckinFilters())"
                    >
                        View all
                    </button>
                </div>
                <div class="panel-body">
                    <div class="table-head cols-present">
                        <span>Employee</span>
                        <span>Time</span>
                        <span>Location</span>
                        <span>Type</span>
                    </div>
                    <template v-if="dashboardLoading && !hasData">
                        <div v-for="n in 5" :key="n" class="table-row cols-present skeleton-row">
                            <span class="person-cell">
                                <Skeleton class="avatar-skeleton" />
                                <Skeleton class="name-skeleton" />
                            </span>
                            <Skeleton class="cell-skeleton" />
                            <Skeleton class="cell-skeleton" />
                            <Skeleton class="badge-skeleton" />
                        </div>
                    </template>
                    <template v-else-if="presentRows.length">
                        <button
                            v-for="row in presentRows"
                            :key="row.employee"
                            type="button"
                            class="table-row cols-present"
                            @click="openDoc('Employee Checkin', row.name)"
                        >
                            <span class="person-cell">
                                <span class="avatar" :class="avatarTone(row.employee_name)">
                                    {{ initials(row.employee_name) }}
                                </span>
                                <span class="person-name">{{ row.employee_name }}</span>
                            </span>
                            <span class="cell-muted">{{ formatTime(row.time) }}</span>
                            <span class="cell-muted" :title="row.device_id || ''">{{ row.device_id || '—' }}</span>
                            <span>
                                <Badge :theme="row.log_type === 'IN' ? 'green' : 'gray'">
                                    {{ row.log_type === 'IN' ? 'In' : 'Out' }}
                                </Badge>
                            </span>
                        </button>
                    </template>
                    <div v-else class="empty-state">
                        <Icon name="lucide-clock" />
                        No check-ins yet today.
                    </div>
                </div>
            </div>

            <!-- EMPLOYEES NOT CHECKED IN -->
            <div class="hr-panel">
                <div class="panel-header">
                    <div class="panel-heading">
                        <span class="panel-icon tone-red"><Icon name="lucide-user-x" /></span>
                        <div>
                            <h3>Employees Not Checked In</h3>
                            <p>Active, not on leave</p>
                        </div>
                    </div>
                    <span v-if="hasData" class="panel-count tone-red">{{ absentRows.length }}</span>
                </div>
                <div class="panel-body">
                    <div class="table-head cols-absent">
                        <span>Employee</span>
                        <span>Department</span>
                        <span>Designation</span>
                    </div>
                    <template v-if="dashboardLoading && !hasData">
                        <div v-for="n in 5" :key="n" class="table-row cols-absent skeleton-row">
                            <span class="person-cell">
                                <Skeleton class="avatar-skeleton" />
                                <Skeleton class="name-skeleton" />
                            </span>
                            <Skeleton class="cell-skeleton" />
                            <Skeleton class="cell-skeleton" />
                        </div>
                    </template>
                    <template v-else-if="absentRows.length">
                        <button
                            v-for="row in absentRows"
                            :key="row.employee"
                            type="button"
                            class="table-row cols-absent"
                            @click="openDoc('Employee', row.employee)"
                        >
                            <span class="person-cell">
                                <span class="avatar" :class="avatarTone(row.employee_name)">
                                    {{ initials(row.employee_name) }}
                                </span>
                                <span class="person-name">{{ row.employee_name }}</span>
                            </span>
                            <span class="cell-muted cell-wrap">{{ row.department || '—' }}</span>
                            <span class="cell-muted cell-wrap">{{ row.designation || '—' }}</span>
                        </button>
                    </template>
                    <div v-else class="empty-state">
                        <Icon name="lucide-circle-check-big" />
                        Everyone is checked in or on leave.
                    </div>
                </div>
            </div>

            <!-- LEAVE REQUESTS -->
            <div class="hr-panel">
                <div class="panel-header">
                    <div class="panel-heading">
                        <span class="panel-icon tone-amber"><Icon name="lucide-calendar-days" /></span>
                        <div>
                            <h3>Leave Requests</h3>
                            <p>Latest applications</p>
                        </div>
                    </div>
                    <div class="panel-header-actions">
                        <Select
                            v-model="activeLeaveFilter"
                            :options="leaveFilterOptions"
                            class="leave-filter-select"
                            size="sm"
                            aria-label="Filter leave requests by status"
                        />
                        <button type="button" class="panel-link" @click="openList('Leave Application', leaveListFilters())">
                            View all
                        </button>
                    </div>
                </div>
                <div class="panel-body">
                    <div class="table-head cols-leave">
                        <span>Employee</span>
                        <span>Leave Type</span>
                        <span>Status</span>
                        <span class="col-actions">Actions</span>
                    </div>
                    <template v-if="dashboardLoading && !hasData">
                        <div v-for="n in 4" :key="n" class="table-row cols-leave skeleton-row">
                            <span class="person-cell">
                                <Skeleton class="avatar-skeleton" />
                                <Skeleton class="name-skeleton" />
                            </span>
                            <Skeleton class="cell-skeleton" />
                            <Skeleton class="badge-skeleton" />
                            <span class="col-actions">
                                <Skeleton class="action-skeleton" />
                                <Skeleton class="action-skeleton" />
                            </span>
                        </div>
                    </template>
                    <template v-else-if="filteredLeaveRequests.length">
                        <div
                            v-for="row in filteredLeaveRequests"
                            :key="row.name"
                            class="table-row cols-leave"
                            role="button"
                            tabindex="0"
                            @click="openDoc('Leave Application', row.name)"
                            @keydown.enter.self="openDoc('Leave Application', row.name)"
                        >
                            <span class="person-cell">
                                <span class="avatar" :class="avatarTone(row.employee_name)">
                                    {{ initials(row.employee_name) }}
                                </span>
                                <span class="person-text">
                                    <span class="person-name">{{ row.employee_name }}</span>
                                    <span class="person-meta">{{ formatRange(row.from_date, row.to_date) }}</span>
                                </span>
                            </span>
                            <span class="cell-muted cell-wrap">{{ row.leave_type }}</span>
                            <span>
                                <Badge :theme="leaveTheme(row.status)">{{ row.status }}</Badge>
                            </span>
                            <span class="col-actions">
                                <template v-if="canDecideLeave(row)">
                                    <button
                                        type="button"
                                        class="leave-action approve"
                                        title="Approve"
                                        :aria-label="`Approve leave for ${row.employee_name}`"
                                        :disabled="Boolean(leaveActionBusy)"
                                        @click.stop="decideLeave(row, 'Approved')"
                                    >
                                        <Icon
                                            :name="leaveActionBusy === `${row.name}:Approved` ? 'lucide-loader-circle' : 'lucide-check'"
                                        />
                                    </button>
                                    <button
                                        type="button"
                                        class="leave-action reject"
                                        title="Reject"
                                        :aria-label="`Reject leave for ${row.employee_name}`"
                                        :disabled="Boolean(leaveActionBusy)"
                                        @click.stop="decideLeave(row, 'Rejected')"
                                    >
                                        <Icon
                                            :name="leaveActionBusy === `${row.name}:Rejected` ? 'lucide-loader-circle' : 'lucide-x'"
                                        />
                                    </button>
                                </template>
                                <span v-else class="cell-muted">—</span>
                            </span>
                        </div>
                    </template>
                    <div v-else class="empty-state">
                        <Icon name="lucide-calendar-check" />
                        No leave requests here.
                    </div>
                </div>
            </div>
        </section>

        <!-- ROW 2: ATTENDANCE / EXPENSE / LATE OF THE MONTH -->
        <section class="panel-grid">
            <!-- ATTENDANCE REQUESTS -->
            <div class="hr-panel">
                <div class="panel-header">
                    <div class="panel-heading">
                        <span class="panel-icon tone-blue"><Icon name="lucide-clipboard-check" /></span>
                        <div>
                            <h3>Attendance Requests</h3>
                            <p>Latest requests</p>
                        </div>
                    </div>
                    <button type="button" class="panel-link" @click="openList('Attendance Request')">
                        View all
                    </button>
                </div>
                <div class="panel-body">
                    <div class="table-head cols-attendance">
                        <span>Employee</span>
                        <span>Reason</span>
                        <span>Date</span>
                    </div>
                    <template v-if="dashboardLoading && !hasData">
                        <div v-for="n in 4" :key="n" class="table-row cols-attendance skeleton-row">
                            <span class="person-cell">
                                <Skeleton class="avatar-skeleton" />
                                <Skeleton class="name-skeleton" />
                            </span>
                            <Skeleton class="cell-skeleton" />
                            <Skeleton class="cell-skeleton" />
                        </div>
                    </template>
                    <template v-else-if="attendanceRequests.length">
                        <button
                            v-for="row in attendanceRequests"
                            :key="row.name"
                            type="button"
                            class="table-row cols-attendance"
                            :title="row.explanation || ''"
                            @click="openDoc('Attendance Request', row.name)"
                        >
                            <span class="person-cell">
                                <span class="avatar" :class="avatarTone(row.employee_name)">
                                    {{ initials(row.employee_name) }}
                                </span>
                                <span class="person-name">{{ row.employee_name }}</span>
                            </span>
                            <span class="cell-muted cell-wrap">{{ row.reason || '—' }}</span>
                            <span class="cell-muted">{{ formatRange(row.from_date, row.to_date) }}</span>
                        </button>
                    </template>
                    <div v-else class="empty-state">
                        <Icon name="lucide-clipboard-check" />
                        No attendance requests.
                    </div>
                </div>
            </div>

            <!-- EXPENSE REQUESTS -->
            <div class="hr-panel">
                <div class="panel-header">
                    <div class="panel-heading">
                        <span class="panel-icon tone-green"><Icon name="lucide-receipt-text" /></span>
                        <div>
                            <h3>Expense Requests</h3>
                            <p>Latest claims</p>
                        </div>
                    </div>
                    <button type="button" class="panel-link" @click="openList('Expense Claim')">
                        View all
                    </button>
                </div>
                <div class="panel-body">
                    <div class="table-head cols-expense">
                        <span>Employee</span>
                        <span>Amount</span>
                        <span>Status</span>
                    </div>
                    <template v-if="dashboardLoading && !hasData">
                        <div v-for="n in 4" :key="n" class="table-row cols-expense skeleton-row">
                            <span class="person-cell">
                                <Skeleton class="avatar-skeleton" />
                                <Skeleton class="name-skeleton" />
                            </span>
                            <Skeleton class="cell-skeleton" />
                            <Skeleton class="badge-skeleton" />
                        </div>
                    </template>
                    <template v-else-if="expenseClaims.length">
                        <button
                            v-for="row in expenseClaims"
                            :key="row.name"
                            type="button"
                            class="table-row cols-expense"
                            @click="openDoc('Expense Claim', row.name)"
                        >
                            <span class="person-cell">
                                <span class="avatar" :class="avatarTone(row.employee_name)">
                                    {{ initials(row.employee_name) }}
                                </span>
                                <span class="person-text">
                                    <span class="person-name">{{ row.employee_name }}</span>
                                    <span class="person-meta">{{ formatDate(row.posting_date) }}</span>
                                </span>
                            </span>
                            <span class="cell-amount">{{ formatMoney(row.total_claimed_amount, row.currency) }}</span>
                            <span>
                                <Badge
                                    :theme="expenseTheme(row.status)"
                                    :title="row.approval_status ? `Approval: ${row.approval_status}` : ''"
                                >
                                    {{ row.status }}
                                </Badge>
                            </span>
                        </button>
                    </template>
                    <div v-else class="empty-state">
                        <Icon name="lucide-receipt-text" />
                        No expense claims.
                    </div>
                </div>
            </div>

            <!-- LATE CHECK-INS OF THE MONTH -->
            <div class="hr-panel">
                <div class="panel-header">
                    <div class="panel-heading">
                        <span class="panel-icon tone-purple"><Icon name="lucide-alarm-clock" /></span>
                        <div>
                            <h3>Late Check-ins of the Month</h3>
                            <p v-if="lateData">
                                {{ formatDate(lateData.from_date) }} – {{ formatDate(lateData.to_date) }}
                                · more than {{ lateData.threshold }}
                            </p>
                            <p v-else>Last month</p>
                        </div>
                    </div>
                    <span v-if="lateData" class="panel-count tone-purple">{{ lateEmployees.length }}</span>
                </div>
                <div class="panel-body">
                    <template v-if="lateLoading && !lateData">
                        <div v-for="n in 4" :key="n" class="late-row skeleton-row">
                            <span class="person-cell">
                                <Skeleton class="avatar-skeleton" />
                                <Skeleton class="name-skeleton" />
                            </span>
                            <Skeleton class="badge-skeleton" />
                        </div>
                    </template>
                    <div v-else-if="lateError" class="empty-state error-text">
                        Unable to load late check-ins.
                        <button type="button" class="panel-link" @click="lateResource.reload()">Retry</button>
                    </div>
                    <template v-else-if="lateEmployees.length">
                        <div v-for="row in lateEmployees" :key="row.employee" class="late-item">
                            <button
                                type="button"
                                class="late-row"
                                :aria-expanded="openLateEmployee === row.employee"
                                @click="toggleLateEmployee(row.employee)"
                            >
                                <span class="person-cell">
                                    <span class="avatar" :class="avatarTone(row.employee_name)">
                                        {{ initials(row.employee_name) }}
                                    </span>
                                    <span class="person-name">{{ row.employee_name }}</span>
                                </span>
                                <span class="late-count">
                                    {{ row.late_count }} late
                                    <Icon
                                        :name="openLateEmployee === row.employee ? 'lucide-chevron-up' : 'lucide-chevron-down'"
                                        class="chevron"
                                    />
                                </span>
                            </button>
                            <div v-if="openLateEmployee === row.employee" class="late-records">
                                <button
                                    v-for="record in row.records"
                                    :key="record.checkin_name"
                                    type="button"
                                    class="late-record"
                                    :class="{ 'beyond-threshold': record.beyond_threshold }"
                                    @click="openDoc('Employee Checkin', record.checkin_name)"
                                >
                                    <span class="late-record-no">#{{ record.late_number }}</span>
                                    <span class="late-record-date">{{ formatDate(record.date) }} · {{ formatClock(record.time) }}</span>
                                </button>
                            </div>
                        </div>
                    </template>
                    <div v-else class="empty-state">
                        <Icon name="lucide-circle-check-big" />
                        Nobody is over the late check-in limit.
                    </div>
                </div>
            </div>
        </section>
        </div>

        <!-- PENDING WORK HOURS OF PREVIOUS WEEK (full width) -->
        <section class="hr-panel auto-height">
                <div class="panel-header">
                    <div class="panel-heading">
                        <span class="panel-icon tone-amber"><Icon name="lucide-hourglass" /></span>
                        <div>
                            <h3>Pending Work Hours of Previous Week</h3>
                            <p v-if="pendingData">
                                {{ formatDate(pendingData.week.from_date) }} – {{ formatDate(pendingData.week.to_date) }}
                                · {{ formatHours(pendingData.daily_target) }}/day, excluding holidays and approved leave
                            </p>
                            <p v-else>Previous week</p>
                        </div>
                    </div>
                </div>
                <div class="pending-body">
                    <template v-if="pendingLoading && !pendingData">
                        <div v-for="n in 3" :key="n" class="pending-row skeleton-row">
                            <Skeleton class="name-skeleton" />
                            <Skeleton class="badge-skeleton" />
                        </div>
                    </template>
                    <div v-else-if="pendingError" class="empty-state error-text">
                        Unable to load pending hours.
                        <button type="button" class="panel-link" @click="pendingResource.reload()">Retry</button>
                    </div>
                    <template v-else-if="pendingData">
                        <div v-for="group in pendingGroups" :key="group.status" class="pending-group">
                            <button
                                type="button"
                                class="pending-row"
                                :class="`tone-${group.tone}`"
                                :disabled="!group.count"
                                :aria-expanded="openPendingStatus === group.status"
                                @click="togglePendingStatus(group.status)"
                            >
                                <span class="pending-label">
                                    <span class="pending-dot"></span>
                                    {{ group.label }}
                                    <span class="pending-hint">{{ group.hint }}</span>
                                </span>
                                <span class="pending-count">
                                    {{ group.count }}
                                    <Icon
                                        v-if="group.count"
                                        :name="openPendingStatus === group.status ? 'lucide-chevron-up' : 'lucide-chevron-down'"
                                        class="chevron"
                                    />
                                </span>
                            </button>
                            <div v-if="openPendingStatus === group.status && group.rows.length" class="pending-list">
                                <div class="pending-list-head">
                                    <span>Employee</span>
                                    <span>Target</span>
                                    <span>Worked</span>
                                    <span>Short</span>
                                </div>
                                <button
                                    v-for="row in group.rows"
                                    :key="row.employee"
                                    type="button"
                                    class="pending-list-row"
                                    @click="openDoc('Employee', row.employee)"
                                >
                                    <span class="person-cell">
                                        <span class="avatar small" :class="avatarTone(row.employee_name)">
                                            {{ initials(row.employee_name) }}
                                        </span>
                                        <span class="person-text">
                                            <span class="person-name">{{ row.employee_name }}</span>
                                            <span class="person-meta">{{ row.department || '—' }}</span>
                                        </span>
                                    </span>
                                    <span
                                        class="cell-muted"
                                        :title="`${row.working_days} working day(s)${row.leave_days ? `, ${row.leave_days} on leave` : ''}${row.no_holiday_list ? ' · no Holiday List, Mon–Fri assumed' : ''}`"
                                    >
                                        {{ formatHours(row.target_hours) }}
                                    </span>
                                    <span class="cell-muted">{{ formatHours(row.worked_hours) }}</span>
                                    <span class="cell-strong">{{ formatHours(row.short_hours) }}</span>
                                </button>
                            </div>
                        </div>
                    </template>
                </div>
        </section>
    </div>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { Badge, Button, Icon, Select, Skeleton, createResource } from 'frappe-ui'

const API = '/api/method/one_compliance.one_compliance.api.hr_dashboard'
// Served by Frappe, not bundled: a bound :src keeps Vite from trying to import it.
const HR_ICON = '/assets/one_compliance/images/desk-icons/hr-dashboard.svg'

// --------------------------------------------------
// DATA
// --------------------------------------------------
const dashboardResource = createResource({
    url: `${API}.get_hr_dashboard_data`,
    auto: true,
})
const pendingResource = createResource({
    url: `${API}.get_previous_week_hours`,
    auto: true,
})
const lateResource = createResource({
    url: `${API}.get_late_checkins_of_month`,
    auto: true,
})

// Frappe responses may arrive wrapped in "message".
function unwrap(resource) {
    const data = resource.data
    return data?.message ?? data ?? null
}

const data = computed(() => unwrap(dashboardResource))
const hasData = computed(() => data.value !== null && data.value !== undefined)
const dashboardLoading = computed(() => dashboardResource.loading)
const dashboardError = computed(() => {
    const error = dashboardResource.error
    return error ? (error.message || 'Unable to load the HR Dashboard.') : ''
})

const pendingData = computed(() => unwrap(pendingResource))
const pendingLoading = computed(() => pendingResource.loading)
const pendingError = computed(() => Boolean(pendingResource.error))

const lateData = computed(() => unwrap(lateResource))
const lateLoading = computed(() => lateResource.loading)
const lateError = computed(() => Boolean(lateResource.error))

const anyLoading = computed(() =>
    dashboardLoading.value || pendingLoading.value || lateLoading.value
)

function reloadAll() {
    dashboardResource.reload()
    pendingResource.reload()
    lateResource.reload()
}

const totalEmployees = computed(() => data.value?.total_employees ?? 0)
const presentRows = computed(() => data.value?.present ?? [])
const absentRows = computed(() => data.value?.absent ?? [])
const onLeaveRows = computed(() => data.value?.on_leave ?? [])
const lateRows = computed(() => data.value?.late ?? [])
const leaveRequests = computed(() => data.value?.leave_requests ?? [])
const attendanceRequests = computed(() => data.value?.attendance_requests ?? [])
const expenseClaims = computed(() => data.value?.expense_claims ?? [])
const lateEmployees = computed(() => lateData.value?.employees ?? [])

// --------------------------------------------------
// KPI CARDS
// Icons stay written out here so the icon classes get generated.
// --------------------------------------------------
function percentOf(value) {
    const total = totalEmployees.value
    return total ? Math.min(100, Math.round((value / total) * 100)) : 0
}

const statCards = computed(() => {
    const kpi = data.value?.kpi ?? {}
    return [
        {
            key: 'present',
            label: 'Present Today',
            icon: 'lucide-user-check',
            tone: 'green',
            value: kpi.present ?? 0,
            rows: presentRows.value,
            empty: 'Nobody has checked in yet.',
            doctype: 'Employee Checkin',
            docName: row => row.name,
            meta: row => `${row.log_type === 'IN' ? 'Checked in' : 'Checked out'} · ${formatTime(row.time)}`,
        },
        {
            key: 'absent',
            label: 'Absent Today',
            icon: 'lucide-user-x',
            tone: 'red',
            value: kpi.absent ?? 0,
            rows: absentRows.value,
            empty: 'Everyone is checked in or on leave.',
            doctype: 'Employee',
            docName: row => row.employee,
            meta: row => row.department || row.designation || '—',
        },
        {
            key: 'on_leave',
            label: 'On Leave',
            icon: 'lucide-plane',
            tone: 'amber',
            value: kpi.on_leave ?? 0,
            rows: onLeaveRows.value,
            empty: 'Nobody is on leave today.',
            doctype: 'Leave Application',
            docName: row => row.name,
            meta: row => `${row.leave_type} · ${formatRange(row.from_date, row.to_date)}`,
        },
        {
            key: 'late',
            label: 'Late Check-ins',
            icon: 'lucide-alarm-clock',
            tone: 'purple',
            value: kpi.late ?? 0,
            rows: lateRows.value,
            empty: 'No late check-ins today.',
            doctype: 'Employee Checkin',
            docName: row => row.name,
            meta: row => formatTime(row.time),
        },
    ].map(card => ({ ...card, percent: percentOf(card.value) }))
})

// --------------------------------------------------
// LEAVE REQUEST FILTER
// --------------------------------------------------
const leaveFilters = ['All', 'Open', 'Approved', 'Rejected']
const activeLeaveFilter = ref('All')

const leaveFilterOptions = computed(() =>
    leaveFilters.map(value => ({
        label: hasData.value ? `${value} (${leaveFilterCount(value)})` : value,
        value,
    }))
)

const filteredLeaveRequests = computed(() =>
    activeLeaveFilter.value === 'All'
        ? leaveRequests.value
        : leaveRequests.value.filter(row => row.status === activeLeaveFilter.value)
)

function leaveFilterCount(value) {
    return value === 'All'
        ? leaveRequests.value.length
        : leaveRequests.value.filter(row => row.status === value).length
}

function leaveListFilters() {
    return activeLeaveFilter.value === 'All' ? {} : { status: activeLeaveFilter.value }
}

// --------------------------------------------------
// APPROVE / REJECT LEAVE
// Only Open drafts can be decided; HRMS rules still run on submit.
// --------------------------------------------------
const leaveActionBusy = ref(null)

function canDecideLeave(row) {
    return row.status === 'Open' && Number(row.docstatus || 0) === 0
}

function decideLeave(row, status) {
    const frappe = window.frappe
    const verb = status === 'Approved' ? 'Approve' : 'Reject'
    const dates = formatRange(row.from_date, row.to_date)

    frappe.confirm(
        `${verb} ${frappe.utils.escape_html(row.leave_type || 'leave')} for <b>${frappe.utils.escape_html(row.employee_name || row.employee)}</b> (${dates})?`,
        async () => {
            leaveActionBusy.value = `${row.name}:${status}`
            try {
                await frappe.xcall(
                    'one_compliance.one_compliance.api.hr_dashboard.set_leave_application_status',
                    { leave_application: row.name, status }
                )
                frappe.show_alert({
                    message: `Leave ${status.toLowerCase()} for ${row.employee_name || row.employee}`,
                    indicator: status === 'Approved' ? 'green' : 'red',
                })
                await dashboardResource.reload()
            } catch (error) {
                // xcall already shows the server message (permissions, balance, approver).
                console.error('Unable to update leave application:', error)
            } finally {
                leaveActionBusy.value = null
            }
        }
    )
}

// --------------------------------------------------
// LATE CHECK-INS / PENDING HOURS EXPANDERS
// --------------------------------------------------
const openLateEmployee = ref(null)
function toggleLateEmployee(employee) {
    openLateEmployee.value = openLateEmployee.value === employee ? null : employee
}

const openPendingStatus = ref(null)
function togglePendingStatus(status) {
    openPendingStatus.value = openPendingStatus.value === status ? null : status
}

const pendingGroups = computed(() => {
    const summary = pendingData.value?.summary ?? {}
    const details = pendingData.value?.details ?? []
    return [
        {
            status: 'NO_HOURS',
            label: 'No Hours Logged',
            hint: 'No check-ins on their working days',
            tone: 'red',
            count: summary.no_hours ?? 0,
        },
        {
            status: 'BELOW_TARGET',
            label: 'Below Target',
            hint: 'Worked less than their target for the week',
            tone: 'amber',
            count: summary.below_target ?? 0,
        },
    ].map(group => ({
        ...group,
        rows: details.filter(row => row.status === group.status),
    }))
})

// --------------------------------------------------
// QUICK ACTIONS
// --------------------------------------------------
const quickActions = [
    {
        label: 'Apply Leave',
        hint: 'Submit a leave request',
        icon: 'lucide-calendar-plus',
        tone: 'blue',
        run: () => newDoc('Leave Application'),
    },
    {
        label: 'Attendance Request',
        hint: 'Regularise attendance',
        icon: 'lucide-clipboard-check',
        tone: 'amber',
        run: () => newDoc('Attendance Request'),
    },
    {
        label: 'Expense Claim',
        hint: 'Submit a reimbursement',
        icon: 'lucide-wallet',
        tone: 'green',
        run: () => newDoc('Expense Claim'),
    },
    {
        label: 'Add Check-in',
        hint: 'Record a late or missed check-in',
        icon: 'lucide-log-in',
        tone: 'purple',
        run: () => newDoc('Employee Checkin'),
    },
]

// --------------------------------------------------
// NEW RECORD DROPDOWN
// Inside the island's shadow root, so outside clicks are checked
// against the event's composed path, not event.target.
// --------------------------------------------------
const showNewMenu = ref(false)
const newMenuRef = ref(null)

function toggleNewMenu() {
    showNewMenu.value = !showNewMenu.value
}

function closeNewMenu() {
    showNewMenu.value = false
}

function runQuickAction(action) {
    closeNewMenu()
    action.run()
}

function handleNewMenuOutsideClick(event) {
    if (!showNewMenu.value || !newMenuRef.value) return
    const path = typeof event.composedPath === 'function' ? event.composedPath() : [event.target]
    if (!path.includes(newMenuRef.value)) closeNewMenu()
}

onMounted(() => {
    document.addEventListener('pointerdown', handleNewMenuOutsideClick)
})

onBeforeUnmount(() => {
    document.removeEventListener('pointerdown', handleNewMenuOutsideClick)
})

// --------------------------------------------------
// NAVIGATION (Desk router)
// --------------------------------------------------
function openDoc(doctype, name) {
    if (!doctype || !name) return
    window.frappe.set_route('Form', doctype, name)
}

function openList(doctype, filters = {}) {
    window.frappe.route_options = { ...filters }
    window.frappe.set_route('List', doctype)
}

function newDoc(doctype) {
    window.frappe.new_doc(doctype)
}

function todayCheckinFilters() {
    const date = data.value?.date || localToday()
    return { time: ['Between', [date, date]] }
}

// --------------------------------------------------
// AVATARS
// --------------------------------------------------
function initials(name) {
    const parts = String(name || '?').trim().split(/\s+/).filter(Boolean)
    if (!parts.length) return '?'
    if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase()
    return (parts[0][0] + parts[parts.length - 1][0]).toUpperCase()
}

function avatarTone(name) {
    const text = String(name || '')
    let hash = 0
    for (let i = 0; i < text.length; i++) {
        hash = (hash * 31 + text.charCodeAt(i)) >>> 0
    }
    return `avatar-tone-${hash % 6}`
}

// --------------------------------------------------
// BADGE THEMES
// --------------------------------------------------
function leaveTheme(status) {
    return {
        Approved: 'green',
        Open: 'blue',
        Rejected: 'red',
        Cancelled: 'gray',
    }[status] || 'gray'
}

function expenseTheme(status) {
    return {
        Paid: 'green',
        Unpaid: 'orange',
        Submitted: 'blue',
        Draft: 'gray',
        Rejected: 'red',
        Cancelled: 'gray',
    }[status] || 'gray'
}

// --------------------------------------------------
// FORMATTING
// --------------------------------------------------
function localToday() {
    const now = new Date()
    return `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, '0')}-${String(now.getDate()).padStart(2, '0')}`
}

const todayLabel = new Date().toLocaleDateString('en-IN', {
    weekday: 'long',
    day: 'numeric',
    month: 'long',
    year: 'numeric',
})

function parseDate(value) {
    if (!value) return null
    const date = new Date(`${String(value).slice(0, 10)}T00:00:00`)
    return Number.isNaN(date.getTime()) ? null : date
}

function formatDate(value) {
    const date = parseDate(value)
    if (!date) return '—'
    return date.toLocaleDateString('en-IN', { day: 'numeric', month: 'short' })
}

function formatRange(from, to) {
    if (!from) return '—'
    if (!to || String(from).slice(0, 10) === String(to).slice(0, 10)) return formatDate(from)
    return `${formatDate(from)} – ${formatDate(to)}`
}

function formatTime(value) {
    if (!value) return '—'
    const date = new Date(String(value).replace(' ', 'T'))
    if (Number.isNaN(date.getTime())) return String(value)
    return date.toLocaleTimeString('en-IN', { hour: '2-digit', minute: '2-digit', hour12: true })
}

function formatClock(value) {
    if (!value) return '—'
    const [hours, minutes] = String(value).split(':')
    const date = new Date()
    date.setHours(Number(hours) || 0, Number(minutes) || 0, 0, 0)
    return date.toLocaleTimeString('en-IN', { hour: '2-digit', minute: '2-digit', hour12: true })
}

function formatHours(value) {
    const number = Number(value) || 0
    return `${number.toLocaleString('en-IN', { maximumFractionDigits: 2 })}h`
}

function formatMoney(value, currency) {
    const number = Number(value) || 0
    try {
        return number.toLocaleString('en-IN', {
            style: 'currency',
            currency: currency || 'INR',
            maximumFractionDigits: 2,
        })
    } catch {
        return number.toLocaleString('en-IN', { maximumFractionDigits: 2 })
    }
}
</script>

<style scoped>
.hr-dashboard {
    width: 100%;
    padding: 20px 16px 28px;
    box-sizing: border-box;
    display: flex;
    flex-direction: column;
    gap: 16px;
    color: var(--text-color);
}

/* ---------- HEADER ---------- */
.hr-header {
    position: relative;
    z-index: 40;
    display: flex;
    align-items: center;
    justify-content: space-between;
    flex-wrap: wrap;
    gap: 14px;
}

.hr-title {
    display: flex;
    align-items: center;
    gap: 12px;
}

.hr-title h2 {
    margin: 0;
    font-size: 20px;
    font-weight: 600;
    letter-spacing: -0.02em;
    color: #1e293b;
}

.hr-title p {
    margin: 2px 0 0;
    font-size: 13px;
    color: #64748b;
}

.title-icon {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 40px;
    height: 40px;
    flex-shrink: 0;
}

.title-icon img {
    width: 40px;
    height: 40px;
    display: block;
}

.hr-actions {
    display: flex;
    align-items: center;
    gap: 8px;
}

/* ---------- NEW RECORD DROPDOWN ---------- */
.new-menu {
    position: relative;
}

.new-menu-chevron {
    width: 13px;
    height: 13px;
}

.new-menu-panel {
    position: absolute;
    top: calc(100% + 6px);
    right: 0;
    z-index: 9999;
    width: 290px;
    padding: 6px;
    background: #ffffff;
    border: 1px solid #e5eaf0;
    border-radius: 6px;
    box-shadow:
        0 4px 10px rgba(15, 23, 42, 0.06),
        0 12px 28px rgba(15, 23, 42, 0.10),
        0 22px 45px rgba(15, 23, 42, 0.08);
    box-sizing: border-box;
    animation: new-menu-in 0.14s ease-out;
}

@keyframes new-menu-in {
    from { opacity: 0; transform: translateY(-4px); }
    to { opacity: 1; transform: translateY(0); }
}

.new-menu-item {
    display: flex;
    align-items: center;
    gap: 11px;
    width: 100%;
    padding: 8px;
    font-family: inherit;
    text-align: left;
    background: transparent;
    border: 0;
    border-radius: 4px;
    cursor: pointer;
    transition: background 0.15s ease;
}

.new-menu-item:hover,
.new-menu-item:focus-visible {
    background: #f8fafc;
    outline: none;
}

.hr-error {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    padding: 10px 14px;
    font-size: 13px;
    color: #b91c1c;
    background: #fef2f2;
    border: 1px solid #fecaca;
    border-radius: 4px;
}

.error-text {
    color: #b91c1c;
}

/* ---------- SHARED CARD SURFACE ---------- */
.stat-card,
.hr-panel {
    background: var(--surface-card);
    border: 1px solid var(--border-color);
    border-radius: 4px;
    box-shadow:
        0 1px 2px rgba(15, 23, 42, 0.035),
        0 4px 10px rgba(15, 23, 42, 0.045),
        0 10px 24px rgba(15, 23, 42, 0.035);
    box-sizing: border-box;
}

/* Tone colours, shared by icons, bars and counts */
.tone-green { --tone: #16a34a; --tone-text: #15803d; --tone-bg: #f0fdf4; --tone-border: #dcfce7; }
.tone-red { --tone: #ef4444; --tone-text: #b91c1c; --tone-bg: #fef2f2; --tone-border: #fecaca; }
.tone-amber { --tone: #f59e0b; --tone-text: #b45309; --tone-bg: #fffbeb; --tone-border: #fde68a; }
.tone-purple { --tone: #8b5cf6; --tone-text: #6d28d9; --tone-bg: #f5f3ff; --tone-border: #ddd6fe; }
.tone-blue { --tone: #3b82f6; --tone-text: #1d4ed8; --tone-bg: #eff6ff; --tone-border: #dbeafe; }

/* ---------- KPI CARDS ---------- */
.stat-grid {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 16px;
    position: relative;
    z-index: 20;
}

.stat-card {
    position: relative;
    min-width: 0;
    min-height: 138px;
    padding: 16px 18px;
    display: flex;
    flex-direction: column;
    transition:
        box-shadow 0.25s ease,
        transform 0.25s ease,
        border-color 0.25s ease;
}

.stat-card:hover,
.stat-card:focus-within {
    border-color: #dce4ec;
    transform: translateY(-1px);
    z-index: 30;
}

.stat-card:focus-visible {
    outline: 2px solid #64748b;
    outline-offset: 2px;
}

/* Hover bridge so the gap doesn't close the popup */
.stat-card::after {
    content: "";
    position: absolute;
    top: 100%;
    left: 0;
    width: 100%;
    height: 8px;
}

.stat-card-header {
    display: flex;
    align-items: center;
    gap: 11px;
}

.stat-icon {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 29px;
    height: 29px;
    flex-shrink: 0;
    color: var(--tone-text);
    background: var(--tone-bg);
    border: 1px solid var(--tone-border);
    border-radius: 4px;
}

.stat-icon :deep(span),
.stat-icon :deep(svg) {
    width: 16px;
    height: 16px;
}

.stat-label {
    font-size: 14px;
    font-weight: 500;
    color: #1e293b;
    letter-spacing: -0.015em;
}

.stat-value {
    margin-top: 14px;
    font-size: 30px;
    line-height: 1.2;
    font-weight: 700;
    color: var(--text-color);
    font-variant-numeric: tabular-nums;
}

.stat-caption {
    display: flex;
    align-items: center;
    justify-content: space-between;
    margin-top: 4px;
    font-size: 12px;
    color: #64748b;
}

.stat-percent {
    font-weight: 600;
    color: var(--tone-text);
    font-variant-numeric: tabular-nums;
}

.stat-track {
    width: 100%;
    height: 6px;
    margin-top: 10px;
    background: #eef0f3;
    border-radius: 10px;
    overflow: hidden;
}

.stat-fill {
    height: 100%;
    background: var(--tone);
    border-radius: 10px;
    transition: width 0.3s ease;
}

.stat-popup {
    position: absolute;
    top: calc(100% + 8px);
    left: 0;
    z-index: 9999;
    width: 360px;
    max-width: calc(100vw - 30px);
    max-height: 380px;
    overflow-y: auto;
    padding: 16px;
    background: #ffffff;
    border: 1px solid #e5eaf0;
    border-radius: 4px;
    box-shadow:
        0 4px 10px rgba(15, 23, 42, 0.06),
        0 12px 28px rgba(15, 23, 42, 0.10),
        0 22px 45px rgba(15, 23, 42, 0.08);
    box-sizing: border-box;
    opacity: 0;
    visibility: hidden;
    transform: translateY(-5px);
    transition:
        opacity 0.18s ease,
        transform 0.18s ease,
        visibility 0.18s ease;
    scrollbar-width: thin;
    scrollbar-color: #cbd5e1 transparent;
}

.stat-card.align-right .stat-popup {
    left: auto;
    right: 0;
}

.stat-card:hover .stat-popup,
.stat-card:focus-within .stat-popup {
    opacity: 1;
    visibility: visible;
    transform: translateY(0);
}

.stat-popup-title {
    display: flex;
    align-items: center;
    justify-content: space-between;
    margin-bottom: 10px;
    padding-bottom: 10px;
    font-size: 14px;
    font-weight: 500;
    color: #1f2937;
    border-bottom: 1px solid #edf0f4;
}

.stat-popup-count {
    padding: 2px 9px;
    font-size: 11px;
    font-weight: 600;
    color: var(--tone-text);
    background: var(--tone-bg);
    border: 1px solid var(--tone-border);
    border-radius: 20px;
}

.stat-popup-empty {
    padding: 14px 2px;
    font-size: 12px;
    color: #64748b;
}

.stat-popup-row {
    display: flex;
    align-items: center;
    gap: 10px;
    width: 100%;
    padding: 7px 6px;
    font-family: inherit;
    text-align: left;
    background: none;
    border: none;
    border-radius: 4px;
    cursor: pointer;
}

.stat-popup-row:hover {
    background: #f8fafc;
}

.stat-popup-main {
    display: flex;
    flex-direction: column;
    min-width: 0;
}

/* ---------- PANELS ---------- */
.panel-area {
    display: flex;
    flex-direction: column;
    gap: 16px;
}

.panel-grid {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 16px;
}

.hr-panel {
    min-width: 0;
    height: 380px;
    display: flex;
    flex-direction: column;
    overflow: hidden;
}

.hr-panel.auto-height {
    height: auto;
}

.panel-header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
    min-height: 66px;
    padding: 14px 16px 12px;
    border-bottom: 1px solid var(--border-color);
    box-sizing: border-box;
    flex-shrink: 0;
}

.panel-heading {
    display: flex;
    align-items: center;
    gap: 10px;
    min-width: 0;
}

.panel-heading h3 {
    margin: 0;
    font-size: 14px;
    font-weight: 450;
    color: var(--text-color);
}

.panel-heading p {
    margin: 3px 0 0;
    font-size: 11px;
    color: var(--text-muted);
}

.panel-icon {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 29px;
    height: 29px;
    flex-shrink: 0;
    color: var(--tone-text);
    background: var(--tone-bg);
    border: 1px solid var(--tone-border);
    border-radius: 4px;
}

.panel-icon :deep(span),
.panel-icon :deep(svg) {
    width: 16px;
    height: 16px;
}

.panel-link {
    flex-shrink: 0;
    font-family: inherit;
    font-size: 12px;
    color: #2563eb;
    background: none;
    border: none;
    cursor: pointer;
}

.panel-link:hover {
    text-decoration: underline;
}

.panel-count {
    flex-shrink: 0;
    padding: 3px 10px;
    font-size: 12px;
    font-weight: 600;
    color: var(--tone-text);
    background: var(--tone-bg);
    border: 1px solid var(--tone-border);
    border-radius: 20px;
    font-variant-numeric: tabular-nums;
}

.panel-header-actions {
    display: flex;
    align-items: center;
    justify-content: flex-end;
    gap: 16px; 
    flex-shrink: 0;
}

.leave-filter-select {
    width: 132px;
    flex-shrink: 0;
    margin-right: 10px;
}

.panel-body {
    position: relative;
    flex: 1;
    min-height: 0;
    overflow-y: auto;
    scrollbar-width: thin;
    scrollbar-color: #cbd5e1 transparent;
}

.panel-body::-webkit-scrollbar {
    width: 5px;
}

.panel-body::-webkit-scrollbar-thumb {
    background: #cbd5e1;
    border-radius: 10px;
}

/* ---------- TABLES ---------- */
.table-head,
.table-row {
    display: grid;
    align-items: center;
    gap: 10px;
    padding: 10px 14px;
    box-sizing: border-box;
}

.table-head {
    position: sticky;
    top: 0;
    z-index: 2;
    background: var(--surface-gray-2);
    border-bottom: 1px solid var(--border-color);
}

.table-head span {
    font-size: 11px;
    font-weight: 600;
    color: var(--text-muted);
    text-transform: uppercase;
    letter-spacing: 0.04em;
}

.table-row {
    width: 100%;
    font-family: inherit;
    font-size: 12px;
    text-align: left;
    background: transparent;
    border: 0;
    border-bottom: 1px solid #edf0f2;
    cursor: pointer;
    transition: background 0.15s ease;
}

.table-row:hover {
    background: #f8fafc;
}

.cols-present { grid-template-columns: minmax(0, 1.6fr) minmax(70px, 0.8fr) minmax(0, 0.9fr) 52px; }
.cols-absent { grid-template-columns: minmax(0, 1.5fr) minmax(0, 1fr) minmax(0, 1fr); }
.cols-leave { grid-template-columns: minmax(0, 1.25fr) minmax(0, 0.9fr) 76px minmax(64px, 0.55fr); }
.cols-attendance { grid-template-columns: minmax(0, 1.5fr) minmax(0, 1fr) minmax(76px, 0.8fr); }
.cols-expense { grid-template-columns: minmax(0, 1.5fr) minmax(80px, 0.9fr) 72px; }

.person-cell {
    display: flex;
    align-items: center;
    gap: 9px;
    min-width: 0;
}

.person-text {
    display: flex;
    flex-direction: column;
    min-width: 0;
}

.person-name {
    font-size: 12px;
    font-weight: 475;
    color: #1e293b;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
}

.person-meta {
    font-size: 11px;
    color: #94a3b8;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
}

.cell-muted {
    min-width: 0;
    color: #64748b;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
}

.cell-wrap {
    white-space: normal;
    overflow-wrap: anywhere;
    line-height: 1.35;
}

.col-actions {
    display: flex;
    align-items: center;
    justify-content: flex-end;
    gap: 6px;
}

.table-head .col-actions {
    justify-content: flex-end;
}

.leave-action {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 26px;
    height: 26px;
    padding: 0;
    border: 1px solid transparent;
    border-radius: 5px;
    background: transparent;
    cursor: pointer;
    transition:
        background 0.15s ease,
        border-color 0.15s ease,
        color 0.15s ease;
}

.leave-action :deep(span),
.leave-action :deep(svg) {
    width: 15px;
    height: 15px;
}

.leave-action.approve {
    color: #15803d;
    background: #f0fdf4;
    border-color: #dcfce7;
}

.leave-action.approve:hover:not(:disabled) {
    background: #dcfce7;
    border-color: #bbf7d0;
}

.leave-action.reject {
    color: #b91c1c;
    background: #fef2f2;
    border-color: #fecaca;
}

.leave-action.reject:hover:not(:disabled) {
    background: #fee2e2;
    border-color: #fca5a5;
}

.leave-action:disabled {
    cursor: not-allowed;
    opacity: 0.5;
}

.table-row:focus-visible {
    outline: 2px solid #3b82f6;
    outline-offset: -2px;
}

.cell-amount,
.cell-strong {
    font-weight: 600;
    color: #334155;
    font-variant-numeric: tabular-nums;
}

/* ---------- AVATARS ---------- */
.avatar {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 30px;
    height: 30px;
    flex-shrink: 0;
    border-radius: 50%;
    font-size: 11px;
    font-weight: 600;
    letter-spacing: 0.02em;
}

.avatar.small {
    width: 26px;
    height: 26px;
    font-size: 10px;
}

.avatar-tone-0 { color: #1d4ed8; background: #dbeafe; }
.avatar-tone-1 { color: #15803d; background: #dcfce7; }
.avatar-tone-2 { color: #c2410c; background: #ffedd5; }
.avatar-tone-3 { color: #6d28d9; background: #ede9fe; }
.avatar-tone-4 { color: #be185d; background: #fce7f3; }
.avatar-tone-5 { color: #0f766e; background: #ccfbf1; }

/* ---------- EMPTY ---------- */
.empty-state {
    display: flex;
    align-items: center;
    justify-content: center;
    flex-wrap: wrap;
    gap: 8px;
    padding: 34px 12px;
    font-size: 12px;
    text-align: center;
    color: var(--text-muted);
}

.empty-state :deep(span),
.empty-state :deep(svg) {
    width: 15px;
    height: 15px;
}

/* ---------- LATE CHECK-INS ---------- */
.late-row {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
    width: 100%;
    padding: 10px 14px;
    font-family: inherit;
    text-align: left;
    background: transparent;
    border: 0;
    border-bottom: 1px solid #edf0f2;
    cursor: pointer;
    box-sizing: border-box;
}

.late-row:hover {
    background: #f8fafc;
}

.late-count {
    display: inline-flex;
    align-items: center;
    gap: 4px;
    flex-shrink: 0;
    padding: 3px 6px 3px 10px;
    font-size: 11px;
    font-weight: 600;
    color: #6d28d9;
    background: #f5f3ff;
    border: 1px solid #ddd6fe;
    border-radius: 20px;
}

.chevron {
    width: 13px;
    height: 13px;
}

.late-records {
    padding: 4px 14px 10px 53px;
    border-bottom: 1px solid #edf0f2;
    background: #fbfcfd;
}

.late-record {
    display: grid;
    grid-template-columns: 30px 120px minmax(0, 1fr);
    align-items: center;
    gap: 8px;
    width: 100%;
    padding: 6px 4px;
    font-family: inherit;
    font-size: 11px;
    text-align: left;
    color: #64748b;
    background: none;
    border: none;
    border-radius: 4px;
    cursor: pointer;
}

.late-record:hover {
    background: #f1f5f9;
}

.late-record.beyond-threshold .late-record-no {
    color: #b91c1c;
    font-weight: 600;
}

.late-record-no {
    font-variant-numeric: tabular-nums;
}

.late-record-date {
    color: #334155;
    white-space: nowrap;
}

.late-record-reason {
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
}

/* ---------- PENDING HOURS ---------- */
.pending-body {
    display: flex;
    flex-direction: column;
    gap: 8px;
    padding: 14px 16px 16px;
}

.pending-group {
    border: 1px solid #e8edf2;
    border-radius: 4px;
    overflow: hidden;
}

.pending-row {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
    width: 100%;
    padding: 11px 13px;
    font-family: inherit;
    text-align: left;
    background: #ffffff;
    border: 0;
    cursor: pointer;
    box-sizing: border-box;
}

.pending-row:hover:not(:disabled) {
    background: #f8fafc;
}

.pending-row:disabled {
    cursor: default;
}

.pending-group > .skeleton-row,
.pending-body > .skeleton-row {
    border: 1px solid #e8edf2;
    border-radius: 4px;
}

.pending-label {
    display: inline-flex;
    align-items: center;
    flex-wrap: wrap;
    gap: 8px;
    font-size: 13px;
    font-weight: 500;
    color: #1e293b;
}

.pending-dot {
    width: 8px;
    height: 8px;
    border-radius: 50%;
    background: var(--tone);
}

.pending-hint {
    font-size: 11px;
    font-weight: 400;
    color: #94a3b8;
}

.pending-count {
    display: inline-flex;
    align-items: center;
    gap: 4px;
    min-width: 26px;
    justify-content: center;
    padding: 3px 9px;
    font-size: 12px;
    font-weight: 600;
    color: var(--tone-text);
    background: var(--tone-bg);
    border: 1px solid var(--tone-border);
    border-radius: 20px;
    font-variant-numeric: tabular-nums;
}

.pending-list {
    max-height: 260px;
    overflow-y: auto;
    border-top: 1px solid #edf0f2;
    scrollbar-width: thin;
    scrollbar-color: #cbd5e1 transparent;
}

.pending-list-head,
.pending-list-row {
    display: grid;
    grid-template-columns: minmax(0, 1.8fr) 70px 70px 70px;
    align-items: center;
    gap: 10px;
    padding: 8px 13px;
    box-sizing: border-box;
}

.pending-list-head {
    position: sticky;
    top: 0;
    background: var(--surface-gray-2);
    border-bottom: 1px solid var(--border-color);
}

.pending-list-head span {
    font-size: 10px;
    font-weight: 600;
    color: var(--text-muted);
    text-transform: uppercase;
    letter-spacing: 0.04em;
}

.pending-list-row {
    width: 100%;
    font-family: inherit;
    font-size: 12px;
    text-align: left;
    background: transparent;
    border: 0;
    border-bottom: 1px solid #f1f5f9;
    cursor: pointer;
}

.pending-list-row:last-child {
    border-bottom: 0;
}

.pending-list-row:hover {
    background: #f8fafc;
}

/* ---------- ACTION ICONS (New dropdown) ---------- */
.quick-icon {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 32px;
    height: 32px;
    flex-shrink: 0;
    color: var(--tone-text);
    background: var(--tone-bg);
    border: 1px solid var(--tone-border);
    border-radius: 4px;
}

.quick-icon :deep(span),
.quick-icon :deep(svg) {
    width: 16px;
    height: 16px;
}

.quick-text {
    display: flex;
    flex-direction: column;
    min-width: 0;
}

.quick-label {
    font-size: 13px;
    font-weight: 500;
    color: #1e293b;
}

.quick-hint {
    font-size: 11px;
    color: #64748b;
}

/* ---------- SKELETONS ---------- */
.skeleton-row {
    pointer-events: none;
    cursor: default;
}

.stat-value-skeleton {
    width: 60px;
    height: 30px;
    margin-top: 14px;
    border-radius: 4px;
}

.stat-caption-skeleton {
    width: 120px;
    height: 12px;
    margin-top: 8px;
}

.stat-bar-skeleton {
    width: 100%;
    height: 6px;
    margin-top: 12px;
    border-radius: 10px;
}

.avatar-skeleton {
    width: 30px;
    height: 30px;
    flex-shrink: 0;
    border-radius: 50%;
}

.name-skeleton {
    width: min(130px, 80%);
    height: 12px;
}

.cell-skeleton {
    width: 70%;
    height: 11px;
}

.badge-skeleton {
    width: 52px;
    height: 20px;
    border-radius: 999px;
}

.action-skeleton {
    width: 26px;
    height: 26px;
    border-radius: 5px;
}

.pending-body > .skeleton-row {
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 12px 13px;
}

/* ---------- RESPONSIVE ---------- */
/* Below a 14" laptop: all 6 tables flow as one grid, 2 per row (3 rows) */
@media (max-width: 1500px) {
    .panel-area {
        display: grid;
        grid-template-columns: repeat(2, minmax(0, 1fr));
        gap: 16px;
    }

    .panel-grid {
        display: contents;
    }
}

@media (max-width: 1000px) {
    .stat-grid {
        grid-template-columns: repeat(2, minmax(0, 1fr));
    }

    .stat-card:nth-child(2) .stat-popup {
        left: auto;
        right: 0;
    }
}

@media (max-width: 700px) {
    .stat-grid,
    .panel-grid,
    .panel-area {
        grid-template-columns: minmax(0, 1fr);
    }

    .stat-popup,
    .stat-card.align-right .stat-popup,
    .stat-card:nth-child(2) .stat-popup {
        left: 0;
        right: auto;
        width: 100%;
    }

    .hr-panel {
        height: 340px;
    }
}
</style>