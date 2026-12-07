<template>
    <div class="project-status-cards">
        <div class="project-status-grid">
            <!-- TOTAL PROJECTS -->
            <div class="status-card" data-tour="status-cards">
                <div class="status-card-header">
                    <div class="status-heading">
                        <span class="status-icon">
                            <Icon name="lucide-folder-kanban" />
                        </span>
                        <span class="status-label">Total Projects</span>
                    </div>
                </div>
                <div class="status-value">
                    <Skeleton v-if="loading && !hasData" class="status-value-skeleton" />
                    <template v-else>{{ hasData ? totalProjects : '—' }}</template>
                </div>
            </div>
            <!-- ASSIGNED PROJECTS -->
            <div class="status-card assigned-card" data-tour="assigned-projects">
                <div class="status-card-header">
                    <div class="status-heading">
                        <span class="status-icon">
                            <Icon name="lucide-clipboard-list" />
                        </span>
                        <span class="status-label">Assigned Projects</span>
                    </div>
                </div>
                <div class="status-value">
                    <Skeleton v-if="loading && !hasData" class="status-value-skeleton" />
                    <template v-else>{{ hasData ? assignedProjectsCount : '—' }}</template>
                </div>
                <!-- PROJECT PROGRESS POPUP -->
                <div class="project-progress-popup">
                    <div class="popup-header">
                        <span class="popup-title">Project Progress</span>
                        <div class="popup-status-group">
                            <button
                                type="button"
                                class="popup-count all-count"
                                :class="{ active: activeFilter === 'all' }"
                                @click="activeFilter = 'all'"
                            >
                                {{ projects.length }} All
                            </button>
                            <button
                                type="button"
                                class="popup-count working-count"
                                :class="{ active: activeFilter === 'working' }"
                                @click="activeFilter = 'working'"
                            >
                                {{ workingProjectsCount }} Working
                            </button>
                            <button
                                type="button"
                                class="popup-count completed-count"
                                :class="{ active: activeFilter === 'completed' }"
                                @click="activeFilter = 'completed'"
                            >
                                {{ completedProjectsCount }} Complete
                            </button>
                            <button
                                type="button"
                                class="popup-count overdue-count"
                                :class="{ active: activeFilter === 'overdue' }"
                                @click="activeFilter = 'overdue'"
                            >
                                {{ overdueProjectsCount }} Overdue
                            </button>
                        </div>
                    </div>
                    <!-- LOADING -->
                    <div v-if="loading && !hasData" class="popup-skeleton-list" aria-label="Loading projects">
                        <div v-for="item in 4" :key="item" class="popup-skeleton-item">
                            <div class="popup-skeleton-heading">
                                <Skeleton class="popup-skeleton-name" />
                                <Skeleton class="popup-skeleton-percent" />
                            </div>
                            <Skeleton class="popup-skeleton-progress" />
                        </div>
                    </div>
                    <!-- ERROR -->
                    <div v-else-if="errorMessage" class="popup-message error-message">
                        <span>{{ errorMessage }}</span>
                        <button
                            type="button"
                            class="retry-button"
                            @click="reloadProjects"
                        >
                            Retry
                        </button>
                    </div>
                    <!-- EMPTY -->
                    <div
                        v-else-if="filteredProjects.length === 0"
                        class="popup-message"
                    >
                        No projects found in this category.
                    </div>
                    <!-- FILTERED PROJECT LIST -->
                    <div
                        v-else
                        v-for="project in filteredProjects"
                        :key="project.name"
                        class="project-progress-item"
                    >
                        <div class="project-progress-info">
                            <span
                                class="project-name"
                                :title="project.project_name || project.name"
                            >
                                {{ project.project_name || project.name }}
                            </span>
                            <span class="project-percentage">
                                {{ formatProgress(project.progress) }}%
                            </span>
                        </div>
                        <div class="progress-track">
                            <div
                                class="progress-fill"
                                :class="{
                                    'is-completed': formatProgress(project.progress) >= 100
                                }"
                                :style="{
                                    width: formatProgress(project.progress) + '%'
                                }"
                            ></div>
                        </div>
                    </div>
                </div>
            </div>

            <!-- PERSONAL PERFORMANCE OVERVIEW CARD -->
            <div
                class="status-card performance-card"
                role="button"
                tabindex="0"
                aria-label="Open My Performance Overview"
                @click="openPerformanceDetails"
                @keydown.enter.prevent="openPerformanceDetails"
                @keydown.space.prevent="openPerformanceDetails"
            >
                <div class="status-card-header">
                    <div class="status-heading">
                        <span class="status-icon performance-icon">
                            <Icon name="lucide-chart-no-axes-column-increasing" />
                        </span>
                        <span class="status-label">Performance Overview</span>
                    </div>
                    <span class="performance-open-icon"><Icon name="lucide-arrow-up-right" /></span>
                </div>

                <div v-if="performanceLoading && !performanceData" class="performance-card-loading performance-card-skeleton" aria-label="Loading performance">
                    <Skeleton class="performance-card-number-skeleton" />
                    <Skeleton class="performance-card-caption-skeleton" />
                    <div class="performance-card-summary-skeleton">
                        <Skeleton class="performance-summary-skeleton" />
                        <Skeleton class="performance-summary-skeleton" />
                    </div>
                </div>
                <div v-else-if="performanceError" class="performance-card-loading error-text">
                    Unable to load performance
                </div>
                <template v-else-if="performanceData">
                    <div class="performance-card-value">
                        {{ performanceData.summary?.overdue_tasks ?? 0 }}
                    </div>
                    <div class="performance-card-caption">Overdue Tasks</div>
                    <div class="performance-card-summary">
                        <span>
                            <span class="summary-dot overdue-dot"></span>
                            Late check-ins
                            <strong>{{ performanceData.summary?.late_checkins ?? 0 }}</strong>
                        </span>
                        <span>
                            <span class="summary-dot collections-dot"></span>
                            Early check-outs
                            <strong>{{ performanceData.summary?.early_checkouts ?? 0 }}</strong>
                        </span>
                    </div>
                </template>
                <div v-else class="performance-card-loading">Performance data is unavailable</div>
            </div>
        </div>

        <!-- PERSONAL PERFORMANCE DETAILS MODAL -->
        <div v-if="showPerformanceModal" class="performance-modal-backdrop" @click.self="closePerformanceDetails">
            <section class="performance-modal" role="dialog" aria-modal="true" aria-labelledby="performance-modal-title">
                <header class="performance-modal-header">
                    <div>
                        <div class="performance-modal-heading">
                            <span class="performance-modal-icon"><Icon name="lucide-chart-no-axes-column-increasing" /></span>
                            <h2 id="performance-modal-title">My Performance Overview</h2>
                        </div>
                        <p class="performance-modal-subtitle">Your attendance, leave and task performance</p>
                    </div>
                    <button type="button" class="performance-modal-close" aria-label="Close performance overview" @click="closePerformanceDetails"><Icon name="lucide-x" /></button>
                </header>

                <div id="performance-filters" class="performance-filters" ref="performanceFiltersRef">
                    <div class="performance-period-controls">
                        <TabButtons
                            v-model="performancePeriodMode"
                            :options="performancePeriodOptions"
                            class="performance-period-tabs"
                            aria-label="Performance period"
                            @update:model-value="handlePerformanceModeChange"
                        />

                        <div v-if="performancePeriodMode === 'monthly' && !performanceAdvancedActive" class="performance-period-selects">
                            <Select
                                :model-value="performanceSelectedMonth"
                                :options="performanceMonthOptions"
                                placeholder="Month"
                                aria-label="Select month"
                                class="performance-select-month"
                                size="md"
                                side="bottom"
                                align="start"
                                @update:model-value="handlePerformanceMonthChange"
                            />
                            <Select
                                :model-value="performanceSelectedYear"
                                :options="performanceYearOptions"
                                placeholder="Year"
                                aria-label="Select year"
                                class="performance-select-year"
                                size="md"
                                side="bottom"
                                align="start"
                                @update:model-value="handlePerformanceYearChange"
                            />
                        </div>
                        <div v-else-if="performancePeriodMode === 'yearly' && !performanceAdvancedActive" class="performance-period-selects">
                            <Select
                                :model-value="performanceSelectedYear"
                                :options="performanceYearOptions"
                                placeholder="Year"
                                aria-label="Select year"
                                class="performance-select-year"
                                size="md"
                                side="bottom"
                                align="start"
                                @update:model-value="handlePerformanceYearChange"
                            />
                        </div>

                        <button type="button" class="performance-calendar-button" aria-label="Open advanced date range" title="Advanced date range" @click="toggleAdvancedPerformanceRange">
                            <Icon name="lucide-calendar-days" />
                        </button>
                    </div>

                    <div
                        v-if="performanceAdvancedOpen"
                        class="performance-advanced-panel"
                        @pointerdown.stop
                        @click.stop
                    >
                        <div class="performance-advanced-title">Advanced date range</div>
                        <div class="performance-advanced-date-field">
                            <span>From</span>
                            <DatePicker
                                v-model="performanceAdvancedFrom"
                                placeholder="Start date"
                                format="DD MMM YYYY"
                                :max="performanceTodayString"
                                side="bottom"
                                align="start"
                                size="md"
                            />
                        </div>
                        <div class="performance-advanced-date-field">
                            <span>To</span>
                            <DatePicker
                                v-model="performanceAdvancedTo"
                                placeholder="End date"
                                format="DD MMM YYYY"
                                :min="performanceAdvancedFrom || undefined"
                                :max="performanceTodayString"
                                side="bottom"
                                align="start"
                                size="md"
                            />
                        </div>
                        <Button
                            class="performance-apply-button"
                            :disabled="performanceLoading || !!performanceAdvancedDateError"
                            :loading="performanceLoading"
                            size="md"
                            variant="solid"
                            theme="gray"
                            @click="applyAdvancedPerformanceRange"
                        >
                            Apply range
                        </Button>
                        <p v-if="performanceAdvancedDateError" class="performance-date-error">{{ performanceAdvancedDateError }}</p>
                    </div>

                    <span v-if="performanceData?.period" class="performance-period-caption">
                        {{ performanceAdvancedActive ? 'Custom range' : performancePeriodLabel }}:
                        {{ formatDate(performanceData.period.from_date) }} – {{ formatDate(performanceData.period.to_date) }}
                    </span>
                </div>

                <div v-if="performanceError" class="performance-empty error-text">
                    {{ performanceError }}
                    <button type="button" class="retry-button" @click="reloadPerformance">Retry</button>
                </div>
                <div v-else-if="performanceLoading && !performanceData" class="performance-loading-skeleton" aria-label="Loading performance metrics">
                    <div class="performance-kpi-grid">
                        <article v-for="item in 8" :key="item" class="performance-kpi performance-kpi-skeleton">
                            <Skeleton class="performance-kpi-label-skeleton" />
                            <Skeleton class="performance-kpi-value-skeleton" />
                            <Skeleton class="performance-kpi-caption-skeleton" />
                        </article>
                    </div>
                    <section class="performance-table-section">
                        <div class="performance-table-heading">
                            <h3>My Performance</h3>
                        </div>
                        <div class="performance-table-wrap">
                            <table class="performance-table">
                                <thead>
                                    <tr>
                                        <th v-for="item in 12" :key="item"><Skeleton class="performance-table-heading-skeleton" /></th>
                                    </tr>
                                </thead>
                                <tbody>
                                    <tr v-for="row in 4" :key="row">
                                        <td v-for="column in 12" :key="column"><Skeleton class="performance-table-cell-skeleton" /></td>
                                    </tr>
                                </tbody>
                            </table>
                        </div>
                    </section>
                </div>
                <template v-else-if="performanceData">
                    <div class="performance-kpi-grid">
                        <article class="performance-kpi">
                            <span>Employee</span>
                            <strong>{{ performanceData.summary?.employees ?? performanceData.employees?.length ?? 0 }}</strong>
                            <small>Your linked employee record</small>
                        </article>
                        <article class="performance-kpi">
                            <span>Late check-ins</span>
                            <strong>{{ performanceData.summary?.late_checkins ?? 0 }}</strong>
                            <small>Attendance days</small>
                        </article>
                        <article class="performance-kpi">
                            <span>Early check-outs</span>
                            <strong>{{ performanceData.summary?.early_checkouts ?? 0 }}</strong>
                            <small>Attendance days</small>
                        </article>
                        <article class="performance-kpi">
                            <span>On-time attendance</span>
                            <strong>{{ performanceData.summary?.on_time_days ?? 0 }}</strong>
                            <small>Present days not flagged late</small>
                        </article>
                        <article class="performance-kpi">
                            <span>LOP leave</span>
                            <strong>{{ formatPerformanceNumber(performanceData.summary?.lop_days) }}</strong>
                            <small>Approved leave days</small>
                        </article>
                        <article class="performance-kpi">
                            <span>Overdue tasks</span>
                            <strong>{{ performanceData.summary?.overdue_tasks ?? 0 }}</strong>
                            <small>Late-completed and still-pending tasks</small>
                        </article>
                        <article class="performance-kpi">
                            <span>Pending overdue tasks</span>
                            <strong>{{ performanceData.summary?.pending_overdue_tasks ?? 0 }}</strong>
                            <small>Overdue tasks not yet completed</small>
                        </article>
                        <article class="performance-kpi">
                            <span>Overdue projects</span>
                            <strong>{{ performanceData.summary?.overdue_projects ?? 0 }}</strong>
                            <small>Active projects past expected end date</small>
                        </article>
                    </div>

                    <section class="performance-table-section">
                        <div class="performance-table-heading">
                            <h3>My Performance</h3>
                        </div>
                        <div class="performance-table-wrap">
                            <table class="performance-table">
                                <thead>
                                    <tr>
                                        <th>Employee</th>
                                        <th>Department</th>
                                        <th>Late</th>
                                        <th>Early</th>
                                        <th>On time</th>
                                        <th>LOP</th>
                                        <th>Assigned tasks</th>
                                        <th>Completed</th>
                                        <th>Completed on time</th>
                                        <th>Overdue</th>
                                        <th>Pending overdue</th>
                                        <th>Completion rate</th>
                                    </tr>
                                </thead>
                                <tbody>
                                    <tr v-for="employee in performanceData.employees" :key="employee.employee">
                                        <td>
                                            <strong>{{ employee.employee_name }}</strong>
                                            <small>{{ employee.designation || employee.employee }}</small>
                                        </td>
                                        <td>{{ employee.department || '—' }}</td>
                                        <td>{{ employee.attendance?.late ?? 0 }}</td>
                                        <td>{{ employee.attendance?.early ?? 0 }}</td>
                                        <td>{{ employee.attendance?.on_time ?? 0 }}</td>
                                        <td>{{ formatPerformanceNumber(employee.attendance?.lop_days) }}</td>
                                        <td>{{ employee.tasks?.assigned ?? 0 }}</td>
                                        <td>{{ employee.tasks?.completed ?? 0 }}</td>
                                        <td>{{ employee.tasks?.completed_on_time ?? 0 }}</td>
                                        <td>{{ employee.tasks?.overdue ?? 0 }}</td>
                                        <td>{{ employee.tasks?.pending_overdue ?? 0 }}</td>
                                        <td>
                                            <span
                                                :class="{ 'completion-rate-low': Number(employee.tasks?.completion_rate ?? 0) < 40 }"
                                            >
                                                {{ formatPerformanceNumber(employee.tasks?.completion_rate) }}%
                                            </span>
                                        </td>
                                    </tr>
                                    <tr v-if="!performanceData.employees?.length">
                                        <td colspan="12" class="performance-empty-cell">No employee performance data found.</td>
                                    </tr>
                                </tbody>
                            </table>
                        </div>
                    </section>
                </template>
            </section>
        </div>
    </div>
</template>
<script setup>
import {
    matchesProjectFilter,
    isProjectWorking,
    isProjectCompleted,
} from '../utils/projectFilters' 
import { computed, onMounted, onBeforeUnmount, ref } from 'vue'
import { Button, DatePicker, Icon, Select, Skeleton, TabButtons, createResource } from 'frappe-ui'
const projectResource = createResource({
    url: '/api/method/one_compliance.one_compliance.api.executive_dashboard.get_project_status_cards',
    auto: true,
})
// Frappe API responses are wrapped inside a "message" property.
// Support both wrapped and unwrapped responses.
const projectData = computed(() => {
    const response = projectResource.data
    return response?.message ?? response ?? null
})
const hasData = computed(() => {
    return projectData.value !== null &&
        projectData.value !== undefined
})
const loading = computed(() => projectResource.loading)
const errorMessage = computed(() => {
    const error = projectResource.error
    if (!error) {
        return ''
    }
    return error.message || 'Unable to load project information.'
})
const totalProjects = computed(() => {
    return projectData.value?.total_projects ?? 0
})
const assignedProjectsCount = computed(() => {
    return projectData.value?.assigned_projects_count ?? 0
})
const projects = computed(() =>
    projectData.value?.projects ?? []
)
function formatProgress(value) {
    const progress = Number(value) || 0
    return Math.min(100, Math.max(0, progress))
}
function reloadProjects() {
    projectResource.reload()
}
const workingProjectsCount = computed(() =>
    projects.value.filter(isProjectWorking).length
)
const completedProjectsCount = computed(() =>
    projects.value.filter(isProjectCompleted).length
)
const overdueProjectsCount = computed(() =>
    projects.value.filter(project =>
        matchesProjectFilter(project, 'Overdue')
    ).length
)
const activeFilter = ref('all')
const filteredProjects = computed(() => {
    const filterMap = {
        all: 'All',
        working: 'Working',
        completed: 'Completed',
        overdue: 'Overdue',
    }
    return projects.value.filter(project =>
        matchesProjectFilter(
            project,
            filterMap[activeFilter.value] || 'All'
        )
    )
})


// ============================================================
// PERSONAL PERFORMANCE OVERVIEW
// ============================================================

const showPerformanceModal = ref(false)
const performanceToday = new Date()
const performanceTodayString = `${performanceToday.getFullYear()}-${String(performanceToday.getMonth() + 1).padStart(2, '0')}-${String(performanceToday.getDate()).padStart(2, '0')}`
const performanceCurrentYear = performanceToday.getFullYear()
const performanceMonths = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December']
const performanceYears = computed(() => Array.from({ length: 7 }, (_, index) => performanceCurrentYear - index))
const performancePeriodMode = ref('monthly')
const performancePeriodOptions = [
    { label: 'Monthly', value: 'monthly' },
    { label: '6 Months', value: 'six-month' },
    { label: 'Yearly', value: 'yearly' },
]
const performanceMonthOptions = computed(() => performanceMonths.map((month, index) => ({
    label: month,
    value: month,
    disabled: Number(performanceSelectedYear.value) === performanceCurrentYear && index > performanceToday.getMonth(),
})))
const performanceYearOptions = computed(() => performanceYears.value.map(year => ({ label: String(year), value: String(year) })))
const performanceSelectedMonth = ref(performanceMonths[performanceToday.getMonth()])
const performanceSelectedYear = ref(String(performanceCurrentYear))
const performanceAdvancedOpen = ref(false)
const performanceFiltersRef = ref(null)
const performanceAdvancedActive = ref(false)
const performanceFromDate = ref(`${performanceCurrentYear}-${String(performanceToday.getMonth() + 1).padStart(2, '0')}-01`)
const performanceToDate = ref(performanceTodayString)
const performanceAdvancedFrom = ref(performanceFromDate.value)
const performanceAdvancedTo = ref(performanceToDate.value)
const performanceResource = createResource({
    url: '/api/method/one_compliance.one_compliance.api.manager_performance.get_my_performance',
    auto: false,
})

const performanceData = computed(() => {
    const response = performanceResource.data
    return response?.message ?? response ?? null
})
const performanceLoading = computed(() => performanceResource.loading)
const performanceError = computed(() => {
    const error = performanceResource.error
    return error ? (error.message || 'Unable to load performance information.') : ''
})
const performanceAdvancedDateError = computed(() => {
    if (!performanceAdvancedFrom.value || !performanceAdvancedTo.value) return 'Please select both dates.'
    if (performanceAdvancedFrom.value > performanceAdvancedTo.value) return 'From Date cannot be later than To Date.'
    return ''
})
const performancePeriodLabel = computed(() => {
    if (performancePeriodMode.value === 'monthly') return `${performanceSelectedMonth.value} ${performanceSelectedYear.value}`
    if (performancePeriodMode.value === 'six-month') return 'Last 6 months'
    return `Year ${performanceSelectedYear.value}`
})

function localDateString(date) {
    return `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, '0')}-${String(date.getDate()).padStart(2, '0')}`
}

function setPerformanceMode(mode) {
    performancePeriodMode.value = mode
    performanceAdvancedActive.value = false
    performanceAdvancedOpen.value = false
    applyPerformancePreset()
}

function handlePerformanceModeChange(mode) {
    setPerformanceMode(mode)
}

function handlePerformanceMonthChange(month) {
    if (!month) return
    performanceSelectedMonth.value = month
    applyPerformancePreset()
}

function handlePerformanceYearChange(year) {
    if (!year) return
    performanceSelectedYear.value = String(year)
    applyPerformancePreset()
}

function toggleAdvancedPerformanceRange() {
    performanceAdvancedOpen.value = !performanceAdvancedOpen.value
    if (performanceAdvancedOpen.value) {
        performanceAdvancedFrom.value = performanceFromDate.value
        performanceAdvancedTo.value = performanceToDate.value
    }
}

function handlePerformanceFilterOutsideClick(event) {
    if (!performanceAdvancedOpen.value) return

    const container = performanceFiltersRef.value
    if (!container) return

    // DatePicker calendars may be teleported outside the filter panel.
    const path = typeof event.composedPath === 'function'
        ? event.composedPath()
        : [event.target]

    const isElement = node => node instanceof Element
    const isDatePickerLayer = node => {
        if (!isElement(node)) return false

        const selectors = [
            '.flatpickr-calendar',
            '.v-popper__popper',
            '.v-popper__wrapper',
            '[data-popper-placement]',
            '[data-floating-ui-portal]',
            '[data-radix-popper-content-wrapper]',
            '[role="dialog"]',
            '[role="grid"]',
            '.frappe-ui-popover',
        ].join(', ')

        return node.matches(selectors) || Boolean(node.closest(selectors))
    }

    const clickedInsidePanel = path.some(node => isElement(node) && container.contains(node))
    const clickedInsideDatePickerLayer = path.some(isDatePickerLayer)

    if (!clickedInsidePanel && !clickedInsideDatePickerLayer) {
        performanceAdvancedOpen.value = false
    }
}

function applyPerformancePreset() {
    const selectedMonthIndex = performanceMonths.indexOf(performanceSelectedMonth.value)
    if (Number(performanceSelectedYear.value) === performanceCurrentYear && selectedMonthIndex > performanceToday.getMonth()) {
        performanceSelectedMonth.value = performanceMonths[performanceToday.getMonth()]
    }
    performanceAdvancedActive.value = false
    let fromDate
    let toDate

    if (performancePeriodMode.value === 'monthly') {
        const monthIndex = performanceMonths.indexOf(performanceSelectedMonth.value)
        const selectedYear = Number(performanceSelectedYear.value)
        fromDate = new Date(selectedYear, monthIndex, 1)
        const monthEnd = new Date(selectedYear, monthIndex + 1, 0)
        toDate = monthEnd > performanceToday ? performanceToday : monthEnd
    } else if (performancePeriodMode.value === 'six-month') {
        fromDate = new Date(performanceToday.getFullYear(), performanceToday.getMonth() - 5, 1)
        toDate = performanceToday
    } else {
        const selectedYear = Number(performanceSelectedYear.value)
        fromDate = new Date(selectedYear, 0, 1)
        const yearEnd = new Date(selectedYear, 11, 31)
        toDate = yearEnd > performanceToday ? performanceToday : yearEnd
    }

    performanceFromDate.value = localDateString(fromDate)
    performanceToDate.value = localDateString(toDate)
    reloadPerformance()
}

function applyAdvancedPerformanceRange() {
    if (performanceAdvancedDateError.value) return
    performanceFromDate.value = performanceAdvancedFrom.value
    performanceToDate.value = performanceAdvancedTo.value
    performanceAdvancedActive.value = true
    performanceAdvancedOpen.value = false
    reloadPerformance()
}

function formatPerformanceNumber(value) {
    const number = Number(value)
    if (!Number.isFinite(number)) return '0'
    return number.toLocaleString('en-IN', { maximumFractionDigits: 2 })
}

function formatDate(value) {
    if (!value) return '—'
    const date = new Date(`${value}T00:00:00`)
    if (Number.isNaN(date.getTime())) return value
    return date.toLocaleDateString('en-IN', { day: '2-digit', month: 'short', year: 'numeric' })
}

function openPerformanceDetails() {
    showPerformanceModal.value = true
    if (!performanceData.value && !performanceLoading.value) reloadPerformance()
}

function closePerformanceDetails() {
    showPerformanceModal.value = false
}

function reloadPerformance() {
    performanceResource.fetch({
        from_date: performanceFromDate.value,
        to_date: performanceToDate.value,
    })
}

onMounted(() => {
    reloadPerformance()
    document.addEventListener('pointerdown', handlePerformanceFilterOutsideClick)
})

onBeforeUnmount(() => {
    document.removeEventListener('pointerdown', handlePerformanceFilterOutsideClick)
})

</script>
<style scoped>
.project-status-grid {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 16px;
    width: 100%;
    padding: 20px 0;
    box-sizing: border-box;
    position: relative;
    z-index: 20;
}
.status-card {
    position: relative;
    min-width: 0;
    min-height: 126px;
    padding: 16px 18px;
    background: var(--surface-card);
    border: 1px solid var(--border-color);
    border-radius: 4px;
    display: flex;
    flex-direction: column;
    align-items: flex-start;
    gap: 0;
    box-shadow:
        0 1px 2px rgba(15, 23, 42, 0.035),
        0 4px 10px rgba(15, 23, 42, 0.045),
        0 10px 24px rgba(15, 23, 42, 0.035);
    transition:
        box-shadow 0.25s ease,
        transform 0.25s ease,
        border-color 0.25s ease;
}
.status-card:hover {
    border-color: #dce4ec;
    box-shadow:
        0 1px 3px rgba(15, 23, 42, 0.045),
        0 4px 10px rgba(15, 23, 42, 0.05),
        0 8px 18px rgba(15, 23, 42, 0.025);
    transform: translateY(-1px);
}
/* STATUS CARD HEADING */
.status-card-header {
    display: flex;
    align-items: center;
    width: 100%;
}
.status-heading {
    display: inline-flex;
    align-items: center;
    gap: 11px;
}
.status-label {
    font-size: 14px;
    font-weight: 500;
    color: #1e293b;
    letter-spacing: -0.015em;
}
/* ICON CONTAINER — MATCHES EMPLOYEE TOOLBAR */
.status-icon {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 29px;
    height: 29px;
    padding: 4px;
    box-sizing: border-box;
    flex-shrink: 0;
    color: #334155;
    background: #eff6ff;
    border: 1px solid #dbeafe;
    border-radius: 4px;
}
/* ACTUAL SVG ICON */
.status-icon :deep(svg) {
    width: 18px !important;
    height: 18px !important;
    color: #334155 !important;
    stroke: #334155 !important;
    opacity: 1 !important;
}
.status-icon :deep(svg path),
.status-icon :deep(svg line),
.status-icon :deep(svg circle),
.status-icon :deep(svg rect),
.status-icon :deep(svg polyline) {
    stroke: #334155 !important;
    opacity: 1 !important;
}
.status-value {
    margin-top: 15px;
    font-size: 30px;
    line-height: 1.2;
    font-weight: 700;
    color: var(--text-color);
    font-variant-numeric: tabular-nums;
}
/* PROJECT PROGRESS POPUP */
.project-progress-popup {
    position: absolute;
    top: calc(100% + 8px);
    left: 0;
    padding-top: 10px;
    width: 520px;
    min-width: 520px;
    max-width: min(520px, calc(100vw - 30px));
    max-height: 500px;
    overflow-y: auto;
    padding: 22px;
    background: #ffffff;
    opacity: 0;
    visibility: hidden;
    border: 1px solid #e5eaf0;
    border-radius: 4px;
    z-index: 9999;
    isolation: isolate;
    box-shadow:
        0 4px 10px rgba(15, 23, 42, 0.06),
        0 12px 28px rgba(15, 23, 42, 0.10),
        0 22px 45px rgba(15, 23, 42, 0.08);
    box-sizing: border-box;
    transform: translateY(-5px);
    transition:
        opacity 0.18s ease,
        transform 0.18s ease,
        visibility 0.18s ease;
}
.assigned-card::after {
    content: "";
    position: absolute;
    top: 100%;
    left: 0;
    width: 100%;
    height: 8px;
}
.assigned-card:hover .project-progress-popup,
.assigned-card:focus-within .project-progress-popup {
    opacity: 1;
    visibility: visible;
    transform: translateY(0);
}
.assigned-card:hover {
    z-index: 30;
}
.popup-header {
    display: flex;
    flex-direction: column;
    align-items: flex-start;
    gap: 13px;
    margin-bottom: 22px;
    padding-bottom: 16px;
    border-bottom: 1px solid #edf0f4;
}
.popup-title {
    font-size: 15px;
    font-weight: 450;
    color: #1f2937;
}
.popup-status-group {
    display: flex;
    align-items: center;
    flex-wrap: wrap;
    gap: 8px;
}
.popup-count {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    padding: 6px 11px;
    border: 1px solid transparent;
    border-radius: 20px;
    font-family: inherit;
    font-size: 11px;
    font-weight: 600;
    white-space: nowrap;
    cursor: pointer;
    transition:
        background 0.18s ease,
        border-color 0.18s ease,
        box-shadow 0.18s ease;
}
.popup-count.active {
    border-color: currentColor;
    box-shadow: 0 0 0 2px rgba(148, 163, 184, 0.10);
}
.popup-count:hover {
    filter: brightness(0.96);
}
.all-count {
    color: #2563eb;
    background: #eff6ff;
}
.overdue-count {
    color: #b91c1c;
    background: #fee2e2;
    border-color: #fecaca;
}
.completed-count {
    color: #15803d;
    background: #dcfce7;
}
.working-count {
    color: #b45309;
    background: #fef3c7;
}
.progress-fill.is-completed {
    background-color: #16a34a !important;
}
.project-progress-item {
    margin-bottom: 23px;
}
.project-progress-item:last-child {
    margin-bottom: 0;
}
.project-progress-info {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 14px;
    margin-bottom: 9px;
}
.project-name {
    font-size: 12px;
    font-weight: 450;
    color: #374151;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
}
.project-percentage {
    flex-shrink: 0;
    font-size: 12px;
    font-weight: 500;
    color: #334155;
    font-variant-numeric: tabular-nums;
}
.progress-track {
    width: 100%;
    height: 7px;
    background: #eef0f3;
    border-radius: 10px;
    overflow: hidden;
}
.progress-fill {
    height: 100%;
    background: #3b82f6;
    border-radius: 10px;
    transition: width 0.3s ease;
}
@media (max-width: 600px) {
    .project-status-grid {
        grid-template-columns: minmax(0, 1fr);
        gap: 10px;
        padding: 14px 0;
    }
}


/* PERSONAL PERFORMANCE OVERVIEW */
.error-text { color: #b91c1c; }
.performance-card { cursor: pointer; }
.performance-card:focus-visible { outline: 2px solid #64748b; outline-offset: 2px; }
.performance-icon { background: #f0fdf4; border-color: #dcfce7; }
.performance-open-icon { display: inline-flex; color: #94a3b8; }
.performance-open-icon :deep(svg) { width: 15px; height: 15px; }
.performance-card-loading { margin-top: 14px; color: #94a3b8; font-size: 12px; }
.performance-card-value { margin-top: 13px; color: #1e293b; font-size: 29px; line-height: 1.1; font-weight: 650; font-variant-numeric: tabular-nums; }
.performance-card-caption { margin-top: 4px; color: #64748b; font-size: 12px; }
.performance-card-summary { display: flex; flex-wrap: wrap; gap: 7px 14px; margin-top: 13px; color: #64748b; font-size: 11px; }
.performance-card-summary > span { display: inline-flex; align-items: center; gap: 5px; }
.performance-card-summary strong { color: #334155; font-weight: 600; }
.summary-dot { width: 6px; height: 6px; flex: 0 0 6px; border-radius: 50%; }
.overdue-dot { background: #ef4444; }
.collections-dot { background: #16a34a; }
.performance-modal-backdrop {
    position: fixed;
    inset: 0;
    z-index: 10050;
    display: flex;
    align-items: center;
    justify-content: center;
    box-sizing: border-box;
    padding: 24px;
    /* Stop parent page layout rules from pushing or shrinking it */
    margin: 0 !important;
    width: auto !important;
    height: auto !important;
    max-width: none !important;
    background: rgba(0, 0, 0, 0.5);
    backdrop-filter: blur(4px);
}
.performance-modal {
    position: relative;
    width: min(1400px, 100%); max-height: min(90vh, 900px); overflow: auto;
    background: #fff; border: 1px solid #e5eaf0; border-radius: 6px;
    box-shadow: 0 24px 70px rgba(15, 23, 42, 0.24);
}
.performance-modal-header { display: flex; justify-content: space-between; gap: 20px; padding: 22px 26px; border-bottom: 1px solid #edf0f4; }
.performance-modal-heading { display: flex; align-items: center; gap: 11px; }
.performance-modal-heading h2 { margin: 0; font-size: 19px; font-weight: 650; color: #172033; }
.performance-modal-icon { width: 34px; height: 34px; display: inline-flex; align-items: center; justify-content: center; background: #f0fdf4; border: 1px solid #dcfce7; border-radius: 5px; color: #166534; }
.performance-modal-icon :deep(svg) { width: 19px; height: 19px; }
.performance-modal-subtitle { margin: 7px 0 0 45px; font-size: 12px; color: #94a3b8; }
.performance-modal-close {
    position: absolute;
    top: 17px;
    right: 17px;
    width: 30px;
    height: 30px;
    display: flex;
    align-items: center;
    justify-content: center;
    padding: 0;
    border: 0;
    border-radius: 6px;
    background-color: #f3f4f6;
    color: #374151;
    cursor: pointer;
    flex-shrink: 0;
}
.performance-modal-close:hover { background-color: #e5e7eb; }
.performance-modal-close :deep(svg) { width: 16px; height: 16px; }
.performance-filters { position: relative; display: flex; align-items: center; flex-wrap: wrap; gap: 14px; padding: 18px 26px; border-bottom: 1px solid #edf0f4; overflow: visible; }
.performance-period-controls { display: flex; align-items: center; flex-wrap: wrap; gap: 12px; }
.performance-period-tabs { flex: 0 0 auto; height: 40px; box-sizing: border-box; }
.performance-period-tabs :deep(button) { display: inline-flex; align-items: center; justify-content: center; height: 38px; padding: 0 16px; font-size: 13px; line-height: 1; white-space: nowrap; }
.performance-period-tabs :deep(button > span), .performance-period-tabs :deep(button span), .performance-period-tabs :deep(button .truncate) { display: inline-flex; align-items: center; justify-content: center; width: auto; min-width: max-content; max-width: none; text-align: center; white-space: nowrap; overflow: visible; text-overflow: clip; }
.performance-period-tabs :deep(button *) { max-width: none !important; white-space: nowrap !important; overflow: visible !important; text-overflow: clip !important; }
.performance-period-selects { display: flex; align-items: center; gap: 10px; min-width: 0; }
.performance-period-selects :deep(button), .performance-period-selects :deep([data-slot="control"]) { min-width: 132px; min-height: 40px; height: 40px; font-size: 13px; }
.performance-calendar-button { display: inline-flex; align-items: center; justify-content: center; width: 40px; height: 40px; flex: 0 0 40px; border: 1px solid #dbe2ea; border-radius: 5px; background: #fff; color: #475569; cursor: pointer; }
.performance-calendar-button:hover { background: #f8fafc; }
.performance-calendar-button :deep(svg) { width: 17px; height: 17px; }
.performance-period-caption { margin-left: auto; color: #64748b; font-size: 12px; }
.performance-advanced-panel { position: absolute; top: calc(100% - 2px); left: 26px; z-index: 30; display: flex; align-items: end; flex-wrap: wrap; gap: 12px; width: min(760px, calc(100% - 52px)); max-width: calc(100% - 52px); padding: 18px; border: 1px solid #e2e8f0; border-radius: 7px; background: #fff; box-shadow: 0 12px 30px rgba(15, 23, 42, .16); }
.performance-advanced-title { flex-basis: 100%; color: #334155; font-size: 14px; font-weight: 600; }
.performance-advanced-date-field { display: grid; gap: 7px; min-width: 190px; color: #64748b; font-size: 12px; }
.performance-advanced-date-field :deep(button), .performance-advanced-date-field :deep([data-slot="control"]) { min-width: 190px; min-height: 40px; height: 40px; font-size: 13px; }
.performance-apply-button { flex: 0 0 auto; min-height: 40px; }
.performance-date-error { flex-basis: 100%; margin: 0; color: #b91c1c; font-size: 12px; }
.performance-table { min-width: 1120px; }
.performance-kpi-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 12px; padding: 22px 26px; }
.performance-kpi {
    display: flex;
    flex-direction: column;
    gap: 7px;
    min-height: 104px;
    padding: 15px;
    border: 1px solid #e8edf2;
    border-radius: 4px;
    background: #fbfcfd;
    box-shadow: 0 1px 3px rgba(15, 23, 42, 0.045), 0 3px 8px rgba(15, 23, 42, 0.035);
    transition: box-shadow 0.2s ease, transform 0.2s ease, border-color 0.2s ease;
}
.performance-kpi:hover {
    border-color: #dce4ec;
    box-shadow: 0 3px 7px rgba(15, 23, 42, 0.07), 0 7px 14px rgba(15, 23, 42, 0.045);
    transform: translateY(-2px);
}

.performance-table-wrap {
    overflow-x: auto;
    border: 1px solid #e8edf2;
    border-radius: 5px;
    background: #fff;
    box-shadow:
        0 1px 3px rgba(15, 23, 42, 0.045),
        0 4px 10px rgba(15, 23, 42, 0.04);
    transition:
        box-shadow 0.2s ease,
        border-color 0.2s ease;
}

.performance-table-wrap:hover {
    border-color: #dce4ec;
    box-shadow:
        0 2px 5px rgba(15, 23, 42, 0.06),
        0 6px 14px rgba(15, 23, 42, 0.055);
}
.performance-kpi span { color: #64748b; font-size: 13px; }
.performance-kpi strong { color: #1e293b; font-size: 27px; line-height: 1.1; font-variant-numeric: tabular-nums; }
.performance-kpi small { color: #94a3b8; font-size: 11px; }
.performance-table-section { padding: 0 26px 26px; }
.performance-table-heading { display: flex; align-items: center; justify-content: space-between; gap: 12px; margin: 4px 0 14px; }
.performance-table-heading h3 { margin: 0; color: #1e293b; font-size: 15px; font-weight: 600; }
.performance-table-heading span { color: #94a3b8; font-size: 12px; }
.performance-table { width: 100%; border-collapse: collapse; white-space: nowrap; font-size: 12px; }
.performance-table th { padding: 12px 13px; text-align: left; color: #64748b; background: #f8fafc; font-weight: 600; border-bottom: 1px solid #e8edf2; }
.performance-table td { padding: 12px 13px; color: #334155; border-bottom: 1px solid #f0f2f5; }
.performance-table tbody tr:last-child td { border-bottom: 0; }
.performance-table td:first-child { min-width: 180px; }
.performance-table td:first-child small { display: block; margin-top: 3px; color: #94a3b8; }
.performance-table .completion-rate-low {
    color: #dc2626;
    font-weight: 600;
}
.performance-empty, .performance-empty-cell { padding: 28px; text-align: center; color: #64748b; }
.performance-empty-cell { text-align: center !important; }
@media (max-width: 700px) {
    .performance-modal-backdrop { padding: 10px; }
    .performance-modal-header { padding: 16px; }
    .performance-filters { padding: 14px 16px; align-items: flex-start; }
    .performance-period-controls { width: 100%; }
    .performance-period-caption { width: 100%; margin-left: 0; }
    .performance-advanced-panel { left: 16px; width: calc(100% - 32px); max-width: calc(100% - 32px); }
    .performance-advanced-date-field, .performance-advanced-date-field :deep(button), .performance-advanced-date-field :deep([data-slot="control"]) { min-width: min(190px, 100%); }
    .performance-kpi-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); padding: 16px; gap: 8px; }
    .performance-table-section { padding: 0 16px 16px; }
}


/* SKELETON LOADING */
.status-value-skeleton {
    display: inline-block;
    width: 72px;
    height: 30px;
    vertical-align: middle;
    border-radius: 4px;
}

.popup-skeleton-list {
    display: flex;
    flex-direction: column;
    gap: 22px;
}

.popup-skeleton-item {
    display: flex;
    flex-direction: column;
    gap: 9px;
}

.popup-skeleton-heading {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 14px;
}

.popup-skeleton-name {
    width: 58%;
    height: 12px;
}

.popup-skeleton-percent {
    width: 34px;
    height: 12px;
}

.popup-skeleton-progress {
    width: 100%;
    height: 7px;
    border-radius: 10px;
}

.performance-card-skeleton {
    display: flex;
    flex-direction: column;
    gap: 8px;
}

.performance-card-number-skeleton {
    width: 54px;
    height: 29px;
    margin-top: 5px;
}

.performance-card-caption-skeleton {
    width: 92px;
    height: 12px;
}

.performance-card-summary-skeleton {
    display: flex;
    flex-wrap: wrap;
    gap: 7px 14px;
    margin-top: 5px;
}

.performance-summary-skeleton {
    width: 104px;
    height: 11px;
}

.performance-kpi-skeleton {
    justify-content: space-between;
}

.performance-kpi-label-skeleton {
    width: 58%;
    height: 13px;
}

.performance-kpi-value-skeleton {
    width: 48px;
    height: 27px;
}

.performance-kpi-caption-skeleton {
    width: 76%;
    height: 11px;
}

.performance-table-heading-skeleton {
    display: block;
    width: 62px;
    height: 12px;
}

.performance-table-cell-skeleton {
    display: block;
    width: 54px;
    height: 12px;
}

.performance-table td:first-child .performance-table-cell-skeleton {
    width: 110px;
}

</style>
