<template>
    <div class="project-status-cards">
        <div class="project-status-grid">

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
                    <Skeleton v-if="loading && !hasData" class="manager-card-value-skeleton" />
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

                    <div v-if="loading && !hasData" class="manager-project-skeleton-list">
                        <div v-for="row in 4" :key="row" class="manager-project-skeleton-row">
                            <div class="manager-project-skeleton-heading">
                                <Skeleton class="manager-project-skeleton-name" />
                                <Skeleton class="manager-project-skeleton-percent" />
                            </div>
                            <Skeleton class="manager-project-skeleton-progress" />
                        </div>
                    </div>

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

                    <div
                        v-else-if="filteredProjects.length === 0"
                        class="popup-message"
                    >
                        No projects found in this category.
                    </div>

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

            <!-- SALES OVERVIEW CARD -->
            <div
                class="status-card sales-card"
                role="button"
                tabindex="0"
                aria-label="Open Sales Overview"
                @click="openSalesDetails"
                @keydown.enter.prevent="openSalesDetails"
                @keydown.space.prevent="openSalesDetails"
            >
                <div class="status-card-header">
                    <div class="status-heading">
                        <span class="status-icon sales-icon">
                            <Icon name="lucide-chart-no-axes-combined" />
                        </span>

                        <span class="status-label">Sales Overview</span>
                    </div>

                    <span class="sales-open-icon">
                        <Icon name="lucide-arrow-up-right" />
                    </span>
                </div>

                <div v-if="salesLoading && !salesData" class="manager-sales-card-skeleton">
                    <Skeleton class="manager-sales-value-skeleton" />
                    <Skeleton class="manager-sales-caption-skeleton" />
                    <div class="manager-sales-summary-skeleton">
                        <Skeleton class="manager-sales-line-skeleton" />
                        <Skeleton class="manager-sales-line-skeleton short" />
                    </div>
                </div>

                <div v-else-if="salesError" class="sales-card-loading error-text">
                    Unable to load sales
                </div>

                <template v-else-if="selectedCompanyOverviews.length">
                    <template v-if="selectedCompany">
                        <div class="sales-card-value">
                            {{ formatCurrency(selectedCompany.sales.net_sales) }}
                        </div>
                        <div class="sales-card-caption">Net Sales</div>
                        <div class="sales-card-summary">
                            <span><span class="summary-dot collections-dot"></span>Collections <strong>{{ formatCompactCurrency(selectedCompany.collections.amount) }}</strong></span>
                            <span><span class="summary-dot overdue-dot"></span>Overdue <strong>{{ formatCompactCurrency(selectedCompany.receivables.overdue_amount) }}</strong></span>
                        </div>
                    </template>
                    <template v-else>
                        <div class="sales-card-caption">All Companies · by currency</div>
                        <div v-for="overview in selectedCompanyOverviews" :key="overview.currency" class="sales-card-summary">
                            <strong>{{ overview.currency }} {{ formatNumber(overview.sales.net_sales) }}</strong>
                            <span>Collections {{ formatNumber(overview.collections.amount) }}</span>
                            <span>Overdue {{ formatNumber(overview.receivables.overdue_amount) }}</span>
                        </div>
                    </template>
                </template>

                <div v-else class="sales-card-loading">
                    No sales data available
                </div>
            </div>
            <!-- COMPANY-WIDE PERFORMANCE CARD -->
            <div
                class="status-card performance-card"
                role="button"
                tabindex="0"
                aria-label="Open Company-wide Performance Overview"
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
                    <span class="sales-open-icon"><Icon name="lucide-arrow-up-right" /></span>
                </div>

                <div v-if="performanceLoading && !performanceData" class="manager-sales-card-skeleton">
                    <Skeleton class="manager-sales-value-skeleton" />
                    <Skeleton class="manager-sales-caption-skeleton" />
                    <div class="manager-sales-summary-skeleton">
                        <Skeleton class="manager-sales-line-skeleton" />
                        <Skeleton class="manager-sales-line-skeleton short" />
                    </div>
                </div>
                <div v-else-if="performanceError" class="sales-card-loading error-text">
                    Unable to load performance
                </div>
                <template v-else-if="performanceData">
                    <div class="sales-card-value">
                        {{ performanceData.summary?.overdue_tasks ?? 0 }}
                    </div>
                    <div class="sales-card-caption">Overdue Tasks</div>
                    <div class="sales-card-summary">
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
                <div v-else class="sales-card-loading">Performance data is unavailable</div>
            </div>
        </div>

        <!-- SALES DETAILS MODAL -->
        <template v-if="showSalesModal">
            <div
                class="sales-modal-backdrop"
                @click.self="closeSalesDetails"
            >
                <div
                    class="sales-modal"
                    role="dialog"
                    aria-modal="true"
                    aria-labelledby="sales-modal-title"
                >
                    <!-- MODAL HEADER -->
                    <div class="sales-modal-header">
                        <div>
                            <div class="sales-modal-heading">
                                <span class="sales-modal-icon">
                                    <Icon name="lucide-chart-no-axes-combined" />
                                </span>

                                <h2 id="sales-modal-title">Sales Overview</h2>
                            </div>

                            <p class="sales-modal-subtitle">
                                Company-wide sales and financial performance
                            </p>
                        </div>

                        <button
                            type="button"
                            class="modal-close-button"
                            aria-label="Close Sales Overview"
                            @click="closeSalesDetails"
                        >
                            <Icon name="lucide-x" />
                        </button>
                    </div>

                    <!-- CLIENT, COMPANY AND PERIOD -->
                    <div class="sales-filter-row">
                        <div class="company-selector client-selector">
                            <label for="sales-client">Client</label>
                            <div class="client-select-control">
                                <Select
                                    input-id="sales-client"
                                    :model-value="selectedClient?.customer || ''"
                                    :options="clientSelectOptions"
                                    :disabled="showAllClients || !companyClients.length"
                                    placeholder="No linked clients"
                                    class="sales-filter-combobox client-combobox"
                                    size="sm"
                                    aria-label="Select client"
                                    @update:model-value="changeClient"
                                />
                                <button
                                    type="button"
                                    class="all-clients-button"
                                    :class="{ active: showAllClients }"
                                    :aria-pressed="showAllClients"
                                    @click="showAllClients = !showAllClients"
                                >
                                    All
                                </button>
                            </div>
                        </div>

                        <div class="company-selector">
                            <label for="sales-company">Company</label>
                            <Select
                                input-id="sales-company"
                                :model-value="activeCompanyName"
                                :options="companySelectOptions"
                                placeholder="Select company"
                                class="sales-filter-combobox"
                                size="sm"
                                aria-label="Select company"
                                @update:model-value="changeCompany"
                            />
                        </div>

                        <div class="sales-period">
                            <span>Financial Year</span>
                            <strong>
                                {{
                                    salesData?.period?.from_date
                                        ? `FY ${salesData.period.from_date.slice(0, 4)}–${String(
                                            (Number(salesData.period.from_date.slice(0, 4)) + 1) % 100
                                        ).padStart(2, '0')}`
                                        : '—'
                                }}
                            </strong>
                        </div>
                    </div>

                    <!-- LOADING -->
                    <div v-if="salesLoading && !salesData" class="manager-sales-modal-skeleton">
                        <div class="manager-sales-modal-kpis">
                            <div v-for="item in 4" :key="item" class="manager-sales-modal-kpi">
                                <Skeleton class="manager-sales-modal-label" />
                                <Skeleton class="manager-sales-modal-value" />
                            </div>
                        </div>
                        <Skeleton class="manager-sales-modal-section-title" />
                        <div v-for="row in 5" :key="row" class="manager-sales-modal-row">
                            <Skeleton class="manager-sales-modal-cell wide" />
                            <Skeleton class="manager-sales-modal-cell" />
                            <Skeleton class="manager-sales-modal-cell" />
                        </div>
                    </div>

                    <!-- ERROR -->
                    <div v-else-if="salesError" class="modal-state error-text">
                        <span>{{ salesError }}</span>

                        <button
                            type="button"
                            class="retry-button"
                            @click="reloadSales"
                        >
                            Retry
                        </button>
                    </div>

                    <!-- EMPTY -->
                    <div v-else-if="!selectedCompanyOverviews.length" class="modal-state">
                        No company information available.
                    </div>

                    <!-- DASHBOARD CONTENT: ALL COMPANIES ARE RENDERED SEPARATELY BY CURRENCY -->
                    <div v-else class="sales-modal-content">
                        <template v-for="overview in selectedCompanyOverviews" :key="overview.company || overview.currency">

                        <!-- SALES SUMMARY -->
                        <section class="sales-section">
                            <div class="section-heading">
                                <h3>Sales Performance</h3>
                                <span>{{ overview.currency }}</span>
                            </div>

                            <div class="sales-metric-grid">
                                <div class="sales-metric">
                                    <span class="metric-label">Gross Sales</span>

                                    <strong>
                                        {{ formatCurrencyFor(overview.sales.gross_sales, overview.currency) }}
                                    </strong>

                                    <small>
                                        {{ overview.sales.invoice_count }}
                                        invoices
                                    </small>
                                </div>

                                <div class="sales-metric">
                                    <span class="metric-label">Sales Returns</span>

                                    <strong class="negative-value">
                                        {{ formatCurrencyFor(overview.sales.sales_returns, overview.currency) }}
                                    </strong>

                                    <small>Returns during the period</small>
                                </div>

                                <div class="sales-metric primary-metric">
                                    <span class="metric-label">Net Sales</span>

                                    <strong>
                                        {{ formatCurrencyFor(overview.sales.net_sales, overview.currency) }}
                                    </strong>

                                    <small>Gross sales less returns</small>
                                </div>

                                <div class="sales-metric">
                                    <span class="metric-label">Collections</span>

                                    <strong class="positive-value">
                                        {{ formatCurrencyFor(overview.collections.amount, overview.currency) }}
                                    </strong>

                                    <small>
                                        {{ overview.collections.payment_entry_count }}
                                        payment entries
                                    </small>
                                </div>
                            </div>
                        </section>

                        <!-- RECEIVABLES -->
                        <section class="sales-section">
                            <div class="section-heading">
                                <h3>Receivables</h3>
                                <span>Current outstanding position</span>
                            </div>

                            <div class="receivables-grid">
                                <div class="receivable-card">
                                    <span class="metric-label">Pending Receivables</span>

                                    <strong>
                                        {{ formatCurrencyFor(overview.receivables.pending_amount, overview.currency) }}
                                    </strong>

                                    <small>
                                        {{ overview.receivables.pending_invoice_count }}
                                        pending invoices
                                    </small>
                                </div>

                                <div class="receivable-card overdue-receivable">
                                    <span class="metric-label">Overdue Receivables</span>

                                    <strong>
                                        {{ formatCurrencyFor(overview.receivables.overdue_amount, overview.currency) }}
                                    </strong>

                                    <small>
                                        {{ overview.receivables.overdue_invoice_count }}
                                        overdue invoices
                                    </small>
                                </div>
                            </div>
                        </section>

                        <!-- RECEIVABLE AGEING -->
                        <section class="sales-section">
                            <div class="section-heading">
                                <h3>Receivables Ageing</h3>
                                <span>Based on invoice due dates</span>
                            </div>

                            <div class="ageing-grid">
                                <div class="ageing-item">
                                    <span>0–30 Days</span>
                                    <strong>
                                        {{ formatCurrencyFor(overview.receivables.ageing.days_0_30, overview.currency) }}
                                    </strong>
                                </div>

                                <div class="ageing-item">
                                    <span>31–60 Days</span>
                                    <strong>
                                        {{ formatCurrencyFor(overview.receivables.ageing.days_31_60, overview.currency) }}
                                    </strong>
                                </div>

                                <div class="ageing-item">
                                    <span>61–90 Days</span>
                                    <strong>
                                        {{ formatCurrencyFor(overview.receivables.ageing.days_61_90, overview.currency) }}
                                    </strong>
                                </div>

                                <div class="ageing-item ageing-critical">
                                    <span>90+ Days</span>
                                    <strong>
                                        {{ formatCurrencyFor(overview.receivables.ageing.days_90_plus, overview.currency) }}
                                    </strong>
                                </div>
                            </div>
                        </section>

                        <!-- UNBILLED SALES ORDERS -->
                        <section class="sales-section">
                            <div class="section-heading">
                                <h3>Unbilled Sales Orders</h3>
                                <span>Sales Orders</span>
                            </div>

                            <div class="unbilled-grid">
                                <div class="unbilled-item">
                                    <span class="metric-label">Order Count</span>

                                    <strong>
                                        {{ overview.unbilled_sales_orders.order_count }}
                                    </strong>
                                </div>

                                <div class="unbilled-item">
                                    <span class="metric-label">Order Value</span>

                                    <strong>
                                        {{ formatCurrencyFor(overview.unbilled_sales_orders.order_value, overview.currency) }}
                                    </strong>
                                </div>

                                <div class="unbilled-item">
                                    <span class="metric-label">Advances Received</span>

                                    <strong class="positive-value">
                                        {{ formatCurrencyFor(overview.unbilled_sales_orders.advance_received, overview.currency) }}
                                    </strong>
                                </div>

                                <div class="unbilled-item unbilled-total">
                                    <span class="metric-label">Net Unbilled Amount</span>

                                    <strong>
                                        {{ formatCurrencyFor(overview.unbilled_sales_orders.amount, overview.currency) }}
                                    </strong>
                                </div>
                            </div>
                        </section>

                        <!-- MONTHLY SALES VS COLLECTIONS -->
                        <section class="sales-section">
                            <div class="section-heading">
                                <h3>Monthly Sales vs Collections</h3>
                                <span>{{ overview.currency }}</span>
                            </div>

                            <div
                                v-if="monthlyTrendForOverview(overview).length === 0"
                                class="empty-section"
                            >
                                No monthly trend data available.
                            </div>

                            <div v-else class="monthly-chart">
                                <div class="chart-legend">
                                    <span>
                                        <i class="legend-dot sales-legend"></i>
                                        Sales
                                    </span>

                                    <span>
                                        <i class="legend-dot collections-legend"></i>
                                        Collections
                                    </span>
                                </div>

                                <div class="chart-area">
                                    <div
                                        v-for="row in monthlyTrendForOverview(overview)"
                                        :key="row.month"
                                        class="chart-month"
                                    >
                                        <div class="chart-bars">
                                            <div
                                                class="chart-bar sales-bar"
                                                :style="{
                                                    height: chartBarHeight(row.sales, monthlyTrendForOverview(overview)) + '%'
                                                }"
                                                :title="'Sales: ' + formatCurrencyFor(row.sales, overview.currency)"
                                            ></div>

                                            <div
                                                class="chart-bar collections-bar"
                                                :style="{
                                                    height: chartBarHeight(row.collections, monthlyTrendForOverview(overview)) + '%'
                                                }"
                                                :title="'Collections: ' + formatCurrencyFor(row.collections, overview.currency)"
                                            ></div>
                                        </div>

                                        <span class="chart-month-label">
                                            {{ formatMonth(row.month) }}
                                        </span>
                                    </div>
                                </div>
                            </div>
                        </section>
                        </template>
                    </div>
                </div>
            </div>
        </template>

        <!-- COMPANY-WIDE PERFORMANCE DETAILS MODAL -->
        <div v-if="showPerformanceModal" class="performance-modal-backdrop" @click.self="closePerformanceDetails">
            <section class="performance-modal" role="dialog" aria-modal="true" aria-labelledby="performance-modal-title">
                <header class="performance-modal-header">
                    <div>
                        <div class="sales-modal-heading">
                            <span class="sales-modal-icon performance-icon"><Icon name="lucide-chart-no-axes-column-increasing" /></span>
                            <h2 id="performance-modal-title">Company-wide Performance Overview</h2>
                        </div>
                        <p class="sales-modal-subtitle">Attendance, leave and task performance across active employees</p>
                    </div>
                    <button type="button" class="sales-modal-close" aria-label="Close performance overview" @click="closePerformanceDetails"><Icon name="lucide-x" /></button>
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
                <div v-else-if="performanceLoading && !performanceData" class="manager-performance-modal-skeleton">
                    <!-- Same grid + cards as the real KPIs -->
                    <div class="performance-kpi-grid">
                        <div v-for="item in 8" :key="item" class="performance-kpi performance-kpi-skeleton">
                            <Skeleton class="manager-performance-kpi-label" />
                            <Skeleton class="manager-performance-kpi-value" />
                            <Skeleton class="manager-performance-kpi-caption" />
                        </div>
                    </div>

                    <!-- Same section + bordered table box as the real table -->
                    <section class="performance-table-section">
                        <div class="performance-table-heading">
                            <Skeleton class="manager-performance-table-title" />
                            <Skeleton class="manager-performance-table-count" />
                        </div>
                        <div class="performance-table-wrap">
                            <div class="manager-performance-table-row is-head">
                                <Skeleton v-for="col in 6" :key="col" class="manager-performance-table-cell" />
                            </div>
                            <div v-for="row in 5" :key="row" class="manager-performance-table-row">
                                <div class="manager-performance-table-employee">
                                    <Skeleton class="manager-performance-table-name" />
                                    <Skeleton class="manager-performance-table-sub" />
                                </div>
                                <Skeleton v-for="col in 5" :key="col" class="manager-performance-table-cell" />
                            </div>
                        </div>
                    </section>
                </div>
                <template v-else-if="performanceData">
                    <div class="performance-kpi-grid">
                        <article class="performance-kpi">
                            <span>Active employees</span>
                            <strong>{{ performanceData.summary?.employees ?? performanceData.employees?.length ?? 0 }}</strong>
                            <small>Currently active employees</small>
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
                            <h3>Employee-wise Performance</h3>
                            <span>{{ performanceData.employees?.length ?? 0 }} active employees</span>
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
                                        <td colspan="12" class="performance-empty-cell">No active employees found.</td>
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
} from '../../utils/projectFilters'

import { computed, onMounted, onBeforeUnmount, ref } from 'vue'
import { Button, DatePicker, Icon, Select, Skeleton, TabButtons, createResource } from 'frappe-ui'


// ============================================================
// PROJECT STATUS DATA
// ============================================================

const projectResource = createResource({
    url: '/api/method/one_compliance.one_compliance.api.executive_dashboard.get_project_status_cards',
    auto: true,
})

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

const projects = computed(() => {
    return projectData.value?.projects ?? []
})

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
// MANAGER SALES DASHBOARD DATA
// ============================================================

const salesResource = createResource({
    url: '/api/method/one_compliance.one_compliance.api.manager_dashboard.get_dashboard_data',
    auto: true,
})

const salesData = computed(() => {
    const response = salesResource.data
    return response?.message ?? response ?? null
})

const salesLoading = computed(() => salesResource.loading)

const salesError = computed(() => {
    const error = salesResource.error

    if (!error) {
        return ''
    }

    return error.message || 'Unable to load sales information.'
})

// Client choices are restricted to customers linked to the selected Company
// through Projects. The All button bypasses this client-level view and uses
// company-wide totals from the API, including customers without Projects.
const clients = computed(() => salesData.value?.clients ?? [])
const companyOptions = computed(() =>
    (salesData.value?.company_options ?? []).filter(option => option.value !== 'ALL')
)
const companySelectOptions = computed(() =>
    companyOptions.value.map(option => ({ label: option.label, value: option.value }))
)
const companyOverview = computed(() => salesData.value?.company_overview ?? [])

const selectedCompanyName = ref('')

const activeCompanyName = computed(() =>
    companyOptions.value.some(option => option.value === selectedCompanyName.value)
        ? selectedCompanyName.value
        : companyOptions.value[0]?.value || ''
)

const companyClients = computed(() =>
    clients.value.filter(client =>
        (client.companies ?? []).some(company => company.company === activeCompanyName.value)
    )
)

const clientSelectOptions = computed(() =>
    companyClients.value.map(client => ({
        label: client.customer_name || client.customer,
        value: client.customer,
    }))
)

const selectedClientName = ref('')

const selectedClient = computed(() => {
    if (selectedClientName.value) {
        const selected = companyClients.value.find(
            client => client.customer === selectedClientName.value
        )
        if (selected) return selected
    }
    return companyClients.value[0] || null
})

const showAllClients = ref(false)

const selectedCompany = computed(() => {
    if (!activeCompanyName.value) return null

    if (showAllClients.value) {
        return companyOverview.value.find(
            company => company.company === activeCompanyName.value
        ) || null
    }

    return selectedClient.value?.companies?.find(
        company => company.company === activeCompanyName.value
    ) || null
})

const selectedCompanyOverviews = computed(() =>
    selectedCompany.value ? [selectedCompany.value] : []
)

const showSalesModal = ref(false)

function openSalesDetails() {
    showSalesModal.value = true
}

function closeSalesDetails() {
    showSalesModal.value = false
}

function changeClient(customer) {
    selectedClientName.value = customer
    showAllClients.value = false
}

function changeCompany(company) {
    selectedCompanyName.value = company
    selectedClientName.value = ''
    showAllClients.value = false
}

function reloadSales() {
    salesResource.reload()
}


// ============================================================
// COMPANY-WIDE PERFORMANCE OVERVIEW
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
    url: '/api/method/one_compliance.one_compliance.api.manager_dashboard.get_company_performance',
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

    // Frappe UI DatePicker renders its calendar in a floating/teleported
    // layer. That layer is outside the advanced panel in the DOM, so treat
    // interactions with known calendar/popover layers as inside clicks.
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

        return node.matches(selectors) ||
            Boolean(node.closest(selectors))
    }

    const clickedInsidePanel = path.some(node =>
        isElement(node) && container.contains(node)
    )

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
        const selectedMonthIndex = performanceMonths.indexOf(performanceSelectedMonth.value)
        const selectedYear = Number(performanceSelectedYear.value)
        fromDate = new Date(selectedYear, selectedMonthIndex, 1)
        const monthEnd = new Date(selectedYear, selectedMonthIndex + 1, 0)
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

function openPerformanceDetails() {
    showPerformanceModal.value = true
    if (!performanceData.value && !performanceLoading.value) {
        reloadPerformance()
    }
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
    // pointerdown handles mouse, touch, and pen consistently. The handler
    // explicitly ignores the teleported DatePicker calendar layer.
    document.addEventListener('pointerdown', handlePerformanceFilterOutsideClick)
})

onBeforeUnmount(() => {
    document.removeEventListener('pointerdown', handlePerformanceFilterOutsideClick)
})


// ============================================================
// MONTHLY TREND
// ============================================================

function monthlyTrendForOverview(overview) {
    if (!overview.company) return []

    // In client mode, use the selected client's own company-level monthly rows.
    if (!showAllClients.value && selectedClient.value) {
        return (salesData.value?.monthly_trend ?? [])
            .filter(row =>
                row.customer === selectedClient.value.customer &&
                row.company === overview.company
            )
            .sort((a, b) => a.month.localeCompare(b.month))
    }

    // All mode uses company-wide monthly totals, covering every customer.
    return (salesData.value?.company_monthly_trend ?? [])
        .filter(row => row.company === overview.company)
        .sort((a, b) => a.month.localeCompare(b.month))
}

const companyMonthlyTrend = computed(() => {
    if (!selectedCompany.value) return []
    return monthlyTrendForOverview(selectedCompany.value)
})

const monthlyMaximum = computed(() => {
    if (companyMonthlyTrend.value.length === 0) return 0
    return Math.max(...companyMonthlyTrend.value.flatMap(row => [
        Number(row.sales) || 0,
        Number(row.collections) || 0,
    ]))
})

function chartBarHeight(value, rows = companyMonthlyTrend.value) {
    const maximum = rows.length
        ? Math.max(...rows.flatMap(row => [Number(row.sales) || 0, Number(row.collections) || 0]))
        : monthlyMaximum.value

    if (!maximum) {
        return 0
    }

    const percentage = (Number(value || 0) / maximum) * 100

    return Math.max(percentage > 0 ? 3 : 0, percentage)
}


// ============================================================
// FORMATTING HELPERS
// ============================================================

function formatCurrency(value) {
    return formatCurrencyFor(
        value,
        selectedCompany.value?.currency || 'INR'
    )
}

function formatCurrencyFor(value, currency = 'INR') {
    try {
        return new Intl.NumberFormat('en-IN', {
            style: 'currency',
            currency: currency || 'INR',
            maximumFractionDigits: 0,
        }).format(Number(value) || 0)
    } catch {
        return `${currency || 'INR'} ${formatNumber(value)}`
    }
}

function formatCompactCurrency(value, currency = selectedCompany.value?.currency || 'INR') {
    const amount = Number(value) || 0

    const compactAmount = new Intl.NumberFormat('en-IN', {
        notation: 'compact',
        maximumFractionDigits: 1,
    }).format(amount)

    return `${currency} ${compactAmount}`
}

function formatNumber(value) {
    return new Intl.NumberFormat('en-IN', {
        maximumFractionDigits: 0,
    }).format(Number(value) || 0)
}

function formatDate(value) {
    if (!value) {
        return '—'
    }

    const date = new Date(`${value}T00:00:00`)

    if (Number.isNaN(date.getTime())) {
        return value
    }

    return date.toLocaleDateString('en-IN', {
        day: '2-digit',
        month: 'short',
        year: 'numeric',
    })
}

function formatMonth(value) {
    if (!value) {
        return ''
    }

    const [year, month] = value.split('-')

    const date = new Date(
        Number(year),
        Number(month) - 1,
        1
    )

    return date.toLocaleDateString('en-IN', {
        month: 'short',
    })
}
</script>

<style scoped>
/* ============================================================
   PROJECT STATUS GRID
============================================================ */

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

/* CARD HEADING */

.status-card-header {
    display: flex;
    align-items: center;
    justify-content: space-between;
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

/* ICON */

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


/* ============================================================
   PROJECT PROGRESS POPUP
============================================================ */

.project-progress-popup {
    position: absolute;
    top: calc(100% + 8px);
    left: 0;
    padding: 22px;
    width: 520px;
    min-width: 520px;
    max-width: min(520px, calc(100vw - 30px));
    max-height: 500px;
    overflow-y: auto;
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

.popup-message {
    padding: 22px 0;
    text-align: center;
    font-size: 13px;
    color: #64748b;
}

.error-message {
    color: #b91c1c;
}

.retry-button {
    margin-left: 10px;
    padding: 5px 11px;
    border: 1px solid #dbe2ea;
    border-radius: 4px;
    background: #ffffff;
    color: #334155;
    font-size: 12px;
    cursor: pointer;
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

.progress-fill.is-completed {
    background-color: #16a34a !important;
}


/* ============================================================
   SALES OVERVIEW CARD
============================================================ */

.sales-card {
    cursor: pointer;
    outline: none;
}

.sales-card:focus-visible {
    border-color: #64748b;
    box-shadow: 0 0 0 3px rgba(59, 130, 246, 0.14);
}

.sales-icon {
    color: #166534;
    background: #f0fdf4;
    border-color: #dcfce7;
}

.sales-icon :deep(svg),
.sales-icon :deep(svg path),
.sales-icon :deep(svg line),
.sales-icon :deep(svg circle) {
    color: #166534 !important;
    stroke: #166534 !important;
}

.sales-open-icon {
    color: #94a3b8;
    display: inline-flex;
    align-items: center;
    justify-content: center;
}

.sales-open-icon :deep(svg) {
    width: 16px;
    height: 16px;
}

.sales-card-value {
    margin-top: 13px;
    font-size: 25px;
    line-height: 1.2;
    font-weight: 700;
    color: #0f172a;
    font-variant-numeric: tabular-nums;
    overflow-wrap: anywhere;
}

.sales-card-caption {
    margin-top: 3px;
    color: #64748b;
    font-size: 11px;
}

.sales-card-summary {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 12px;
    margin-top: 13px;
    color: #64748b;
    font-size: 10px;
}

.sales-card-summary > span {
    display: inline-flex;
    align-items: center;
    gap: 4px;
}

.sales-card-summary strong {
    color: #334155;
    font-weight: 600;
}

.summary-dot {
    width: 6px;
    height: 6px;
    border-radius: 50%;
    display: inline-block;
}

.collections-dot {
    background: #16a34a;
}

.overdue-dot {
    background: #dc2626;
}

.sales-card-loading {
    margin-top: 20px;
    font-size: 13px;
    color: #94a3b8;
}

.error-text {
    color: #b91c1c;
}


/* ============================================================
   SALES MODAL BACKDROP AND CONTAINER
============================================================ */

.sales-modal-backdrop {
    position: fixed;
    inset: 0;
    box-sizing: border-box;

    display: flex;
    align-items: center;
    justify-content: center;

    padding: 20px;
    overflow-y: auto;

    background: rgba(0, 0, 0, 0.5);
    backdrop-filter: blur(3px);

    z-index: 99999;
}

.sales-modal {
    position: relative;
    display: flex;
    flex-direction: column;
    width: 100%;
    max-width: 1050px;
    max-height: calc(100vh - 48px);
    background: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 8px;
    box-shadow: 0 24px 70px rgba(15, 23, 42, 0.24);
    overflow: hidden;
}

.sales-modal-header {
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    gap: 20px;
    padding: 23px 26px 18px;
    border-bottom: 1px solid #edf0f4;
    flex-shrink: 0;
}

.sales-modal-heading {
    display: flex;
    align-items: center;
    gap: 11px;
}

.sales-modal-heading h2 {
    margin: 0;
    font-size: 19px;
    font-weight: 550;
    color: #172033;
}

.sales-modal-icon {
    width: 34px;
    height: 34px;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    background: #f0fdf4;
    border: 1px solid #dcfce7;
    border-radius: 5px;
    color: #166534;
}

.sales-modal-icon :deep(svg) {
    width: 19px;
    height: 19px;
}

.sales-modal-subtitle {
    margin: 7px 0 0 45px;
    font-size: 12px;
    color: #94a3b8;
}

.modal-close-button,
.sales-modal-close {
    position: absolute;
    top: 17px;
    right: 17px;
    z-index: 1;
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

.modal-close-button:hover,
.sales-modal-close:hover {
    background-color: #e5e7eb;
}

.modal-close-button :deep(svg),
.sales-modal-close :deep(svg) {
    width: 16px;
    height: 16px;
}


/* ============================================================
   COMPANY SELECTOR AND REPORTING PERIOD
============================================================ */

.sales-filter-row {
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 14px;
    padding: 16px 26px;
    background: #ffffff;
    border-bottom: 1px solid #edf0f4;
    flex-shrink: 0;
}

.company-selector {
    display: flex;
    flex-direction: column;
    gap: 6px;
    min-width: 180px;
    flex: 1 1 0;
    max-width: 34%;
}

.company-selector label,
.sales-period > span {
    font-size: 11px;
    font-weight: 600;
    color: #64748b;
}

.sales-filter-combobox {
    width: 100%;
    min-width: 0;
}

.sales-filter-combobox :deep(button),
.sales-filter-combobox :deep(input) {
    min-height: 32px !important;
    height: 32px !important;
    font-size: 12px;
}

.client-select-control {
    display: flex;
    align-items: center;
    gap: 7px;
    min-width: 0;
}

.client-select-control .client-combobox {
    flex: 1 1 auto;
    min-width: 0;
}

.all-clients-button {
    flex: 0 0 auto;
    height: 32px;
    min-height: 32px;
    padding: 0 13px;
    border: 1px solid #dbe2ea;
    border-radius: 4px;
    background: #ffffff;
    color: #475569;
    font-size: 12px;
    font-weight: 600;
    cursor: pointer;
    transition: background 0.15s ease, border-color 0.15s ease, color 0.15s ease;
}

.all-clients-button:hover {
    border-color: #94a3b8;
    background: #f8fafc;
}

.all-clients-button.active {
    border-color: #2563eb;
    background: #eff6ff;
    color: #1d4ed8;
}

.sales-period {
    display: flex;
    flex-direction: column;
    align-items: flex-end;
    gap: 6px;
}

.sales-period strong {
    font-size: 12px;
    font-weight: 600;
    color: #334155;
}


/* ============================================================
   MODAL CONTENT
============================================================ */

.sales-modal-content {
    padding: 22px 26px;
    overflow-y: auto;
    flex: 1;
    min-height: 0;
}

.sales-section {
    margin-bottom: 27px;
}

.sales-section:last-child {
    margin-bottom: 5px;
}

.section-heading {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 12px;
    margin-bottom: 13px;
}

.section-heading h3 {
    margin: 0;
    font-size: 14px;
    font-weight: 500;
    color: #1e293b;
}

.section-heading > span {
    color: #94a3b8;
    font-size: 11px;
}


/* ============================================================
   SALES METRICS
============================================================ */

.sales-metric-grid {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 12px;
}

.sales-metric {
    display: flex;
    flex-direction: column;
    gap: 8px;
    padding: 16px;
    min-width: 0;
    border: 1px solid #e9edf2;
    border-radius: 5px;
    background: #ffffff;
}

.metric-label {
    font-size: 11px;
    color: #34383d;
    font-weight: 500;
}

.sales-metric strong {
    font-size: 18px;
    line-height: 1.3;
    font-weight: 700;
    color: #1e293b;
    overflow-wrap: anywhere;
    font-variant-numeric: tabular-nums;
}

.sales-metric small {
    font-size: 10px;
    color: #94a3b8;
}

.primary-metric {
    background: #f8fafc;
    border-color: #dbe4ee;
}

.primary-metric strong {
    color: #166534;
}

.negative-value {
    color: #b91c1c !important;
}

.positive-value {
    color: #15803d !important;
}


/* ============================================================
   RECEIVABLES
============================================================ */

.receivables-grid {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 12px;
}

.receivable-card {
    display: flex;
    flex-direction: column;
    gap: 8px;
    padding: 16px;
    border: 1px solid #e9edf2;
    border-radius: 5px;
    background: #ffffff;
}

.receivable-card strong {
    font-size: 19px;
    font-weight: 650;
    color: #334155;
    font-variant-numeric: tabular-nums;
}

.receivable-card small {
    color: #b91c1c;
    font-size: 10px;
}

.overdue-receivable {
    background: #fffafa;
    border-color: #fee2e2;
}

.overdue-receivable strong {
    color: #b91c1c;
}


/* ============================================================
   RECEIVABLE AGEING
============================================================ */

.ageing-grid {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 10px;
}

.ageing-item {
    display: flex;
    flex-direction: column;
    gap: 9px;
    padding: 14px;
    border: 1px solid #e9edf2;
    border-radius: 5px;
    background: #fafbfc;
}

.ageing-item span {
    font-size: 11px;
    color: #31353b;
}

.ageing-item strong {
    font-size: 14px;
    color: #334155;
    font-weight: 650;
    overflow-wrap: anywhere;
}

.ageing-critical {
    background: #fffafa;
    border-color: #fee2e2;
}

.ageing-critical strong {
    color: #b91c1c;
}


/* ============================================================
   UNBILLED SALES ORDERS
============================================================ */

.unbilled-grid {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 10px;
}

.unbilled-item {
    display: flex;
    flex-direction: column;
    gap: 9px;
    padding: 14px;
    border: 1px solid #e9edf2;
    border-radius: 5px;
    background: #ffffff;
    min-width: 0;
}

.unbilled-item strong {
    font-size: 15px;
    font-weight: 650;
    color: #334155;
    overflow-wrap: anywhere;
}

.unbilled-total {
    background: #f8fafc;
    border-color: #dbe4ee;
}

.unbilled-total strong {
    color: #166534;
}


/* ============================================================
   TOP CUSTOMERS TABLE
============================================================ */

.customer-table-wrapper {
    width: 100%;
    overflow-x: auto;
    border: 1px solid #e9edf2;
    border-radius: 5px;
}

.customer-table {
    width: 100%;
    border-collapse: collapse;
    font-size: 12px;
}

.customer-table th {
    padding: 11px 13px;
    text-align: left;
    font-size: 10px;
    font-weight: 650;
    color: #64748b;
    background: #f8fafc;
    border-bottom: 1px solid #e9edf2;
    white-space: nowrap;
}

.customer-table td {
    padding: 12px 13px;
    color: #334155;
    border-bottom: 1px solid #f1f3f6;
}

.customer-table tbody tr:last-child td {
    border-bottom: none;
}

.customer-table tbody tr:hover {
    background: #fafbfc;
}

.customer-rank {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 21px;
    height: 21px;
    margin-right: 8px;
    border-radius: 4px;
    background: #f1f5f9;
    color: #64748b;
    font-size: 10px;
    font-weight: 650;
}

.amount-column {
    text-align: right !important;
    font-variant-numeric: tabular-nums;
}


/* ============================================================
   MONTHLY SALES VS COLLECTIONS CHART
============================================================ */

.monthly-chart {
    padding: 17px 15px 12px;
    border: 1px solid #e9edf2;
    border-radius: 5px;
    background: #ffffff;
}

.chart-legend {
    display: flex;
    align-items: center;
    gap: 18px;
    margin-bottom: 17px;
    font-size: 10px;
    color: #64748b;
}

.chart-legend span {
    display: inline-flex;
    align-items: center;
    gap: 6px;
}

.legend-dot {
    width: 8px;
    height: 8px;
    border-radius: 2px;
    display: inline-block;
}

.sales-legend {
    background: #3b82f6;
}

.collections-legend {
    background: #16a34a;
}

.chart-area {
    display: grid;
    grid-template-columns: repeat(12, minmax(0, 1fr));
    gap: 8px;
    min-height: 155px;
    align-items: stretch;
}

.chart-month {
    display: flex;
    flex-direction: column;
    align-items: center;
    min-width: 0;
    gap: 9px;
}

.chart-bars {
    height: 125px;
    width: 100%;
    display: flex;
    align-items: flex-end;
    justify-content: center;
    gap: 3px;
    border-bottom: 1px solid #e2e8f0;
}

.chart-bar {
    width: min(13px, 38%);
    min-height: 0;
    border-radius: 3px 3px 0 0;
    transition: height 0.2s ease;
}

.sales-bar {
    background: #3b82f6;
}

.collections-bar {
    background: #16a34a;
}

.chart-month-label {
    font-size: 10px;
    color: #64748b;
    white-space: nowrap;
}

.empty-section {
    padding: 18px;
    text-align: center;
    font-size: 12px;
    color: #94a3b8;
    border: 1px dashed #e2e8f0;
    border-radius: 5px;
}


/* ============================================================
   MODAL FOOTER AND STATES
============================================================ */

.modal-state {
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 10px;
    padding: 55px 20px;
    color: #64748b;
    font-size: 13px;
}

.modal-state :deep(svg) {
    width: 18px;
    height: 18px;
}


/* ============================================================
   RESPONSIVE LAYOUT
============================================================ */

/* ============================================================
   COMPANY-WIDE PERFORMANCE MODAL
============================================================ */
.performance-card { cursor: pointer; }
.performance-card:focus-visible { outline: 2px solid #64748b; outline-offset: 2px; }
.performance-icon { background: #f0fdf4; border-color: #dcfce7; }
.performance-modal-backdrop {
    position: fixed; inset: 0; z-index: 10050; display: flex; align-items: center;
    justify-content: center; padding: 24px;
    background: rgba(0, 0, 0, 0.5);
    backdrop-filter: blur(3px);
}
.performance-modal {
    position: relative;
    width: min(1400px, 100%); max-height: min(90vh, 900px); overflow: auto;
    background: #fff; border: 1px solid #e5eaf0; border-radius: 6px;
    box-shadow: 0 24px 70px rgba(15, 23, 42, 0.24);
}
.performance-modal-header { display: flex; justify-content: space-between; gap: 20px; padding: 22px 26px; border-bottom: 1px solid #edf0f4; }
.performance-filters {
    position: relative;
    display: flex;
    align-items: center;
    flex-wrap: wrap;
    gap: 14px;
    padding: 18px 26px;
    border-bottom: 1px solid #edf0f4;
    overflow: visible;
}
.performance-period-controls {
    display: flex;
    align-items: center;
    flex-wrap: wrap;
    gap: 12px;
}
.performance-period-tabs {
    flex: 0 0 auto;
    height: 40px;
    box-sizing: border-box;
}

/* 38px = 40px bar minus Frappe UI's 1px padding top and bottom */
.performance-period-tabs :deep(button) {
    display: inline-flex;
    align-items: center;      /* center text up/down */
    justify-content: center;  /* center text left/right */
    height: 38px;
    padding: 0 16px;
    font-size: 13px;
    line-height: 1;
    white-space: nowrap;
}
.performance-period-tabs :deep(button > span),
.performance-period-tabs :deep(button span),
.performance-period-tabs :deep(button .truncate) {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: auto;
    min-width: max-content;
    max-width: none;
    text-align: center;
    white-space: nowrap;
    overflow: visible;
    text-overflow: clip;
}
.performance-period-tabs :deep(button *) {
    max-width: none !important;
    white-space: nowrap !important;
    overflow: visible !important;
    text-overflow: clip !important;
}
.performance-period-selects {
    display: flex;
    align-items: center;
    gap: 10px;
    min-width: 0;
}
.performance-period-selects :deep(button),
.performance-period-selects :deep([data-slot="control"]) {
    min-width: 132px;
    min-height: 40px;
    height: 40px;
    font-size: 13px;
}
.performance-calendar-button {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 40px;
    height: 40px;
    flex: 0 0 40px;
    border: 1px solid #dbe2ea;
    border-radius: 5px;
    background: #fff;
    color: #475569;
    cursor: pointer;
}
.performance-calendar-button:hover { background: #f8fafc; }
.performance-calendar-button :deep(svg) { width: 17px; height: 17px; }
.performance-period-caption {
    margin-left: auto;
    color: #64748b;
    font-size: 12px;
}
.performance-advanced-panel {
    position: absolute;
    top: calc(100% - 2px);
    left: 26px;
    z-index: 30;
    display: flex;
    align-items: end;
    flex-wrap: wrap;
    gap: 12px;
    width: min(760px, calc(100% - 52px));
    max-width: calc(100% - 52px);
    padding: 18px;
    border: 1px solid #e2e8f0;
    border-radius: 7px;
    background: #fff;
    box-shadow: 0 12px 30px rgba(15, 23, 42, .16);
}
.performance-advanced-title {
    flex-basis: 100%;
    color: #334155;
    font-size: 14px;
    font-weight: 600;
}
.performance-advanced-date-field {
    display: grid;
    gap: 7px;
    min-width: 190px;
    color: #64748b;
    font-size: 12px;
}
.performance-advanced-date-field :deep(button),
.performance-advanced-date-field :deep([data-slot="control"]) {
    min-width: 190px;
    min-height: 40px;
    height: 40px;
    font-size: 13px;
}
.performance-apply-button {
    flex: 0 0 auto;
    min-height: 40px;
}
.performance-date-error {
    flex-basis: 100%;
    margin: 0;
    color: #b91c1c;
    font-size: 12px;
}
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
.performance-table { min-width: 1120px; }
.performance-kpi-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 12px; padding: 22px 26px; }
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
.performance-table .completion-rate-low { color: #dc2626; font-weight: 600; }
.performance-empty, .performance-empty-cell { padding: 28px; text-align: center; color: #64748b; }
.performance-empty-cell { text-align: center !important; }

@media (max-width: 1000px) {
    .project-status-grid {
        grid-template-columns: repeat(2, minmax(0, 1fr));
    }

    .sales-metric-grid {
        grid-template-columns: repeat(2, minmax(0, 1fr));
    }

    .ageing-grid,
    .unbilled-grid {
        grid-template-columns: repeat(2, minmax(0, 1fr));
    }
}

@media (max-width: 700px) {
    .performance-modal-backdrop { padding: 10px; }
    .performance-modal-header { padding: 16px; }
    .performance-filters { padding: 14px 16px; align-items: flex-start; }
    .performance-period-controls { width: 100%; }
    .performance-period-caption { width: 100%; margin-left: 0; }
    .performance-advanced-panel { left: 16px; width: calc(100% - 32px); max-width: calc(100% - 32px); }
    .performance-advanced-date-field,
    .performance-advanced-date-field :deep(button),
    .performance-advanced-date-field :deep([data-slot="control"]) { min-width: min(190px, 100%); }
    .performance-kpi-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); padding: 16px; gap: 8px; }
    .performance-table-section { padding: 0 16px 16px; }
    .sales-modal-backdrop {
        padding: 10px;
    }

    .sales-modal {
        max-height: calc(100vh - 20px);
    }

    .sales-modal-header,
    .sales-modal-content {
        padding-left: 16px;
        padding-right: 16px;
    }

    .sales-filter-row {
        padding: 13px 16px;
        flex-direction: column;
        align-items: stretch;
    }

    .company-selector {
        max-width: 100%;
        width: 100%;
    }

    .sales-period {
        align-items: flex-start;
    }

    .receivables-grid {
        grid-template-columns: minmax(0, 1fr);
    }

    .chart-area {
        grid-template-columns: repeat(6, minmax(0, 1fr));
        row-gap: 15px;
    }

    .sales-modal-footer {
        padding: 12px 16px;
    }
}

@media (max-width: 600px) {
    .project-status-grid {
        grid-template-columns: minmax(0, 1fr);
        gap: 10px;
        padding: 14px 0;
    }

    .project-progress-popup {
        width: calc(100vw - 30px);
        min-width: 0;
        left: 0;
    }

    .sales-card-value {
        font-size: 24px;
    }

    .sales-metric-grid {
        grid-template-columns: repeat(2, minmax(0, 1fr));
    }

    .ageing-grid,
    .unbilled-grid {
        grid-template-columns: repeat(2, minmax(0, 1fr));
    }

    .sales-modal-heading h2 {
        font-size: 16px;
    }

    .sales-modal-subtitle {
        margin-left: 0;
    }

    .section-heading {
        align-items: flex-start;
        flex-direction: column;
        gap: 4px;
    }
}

/* ============================================================
   MANAGER DASHBOARD LOADING SKELETONS
============================================================ */
.manager-card-value-skeleton {
    display: inline-block;
    width: 58px;
    height: 30px;
    border-radius: 5px;
}

.manager-project-skeleton-list {
    display: flex;
    flex-direction: column;
    gap: 17px;
    padding: 16px 18px;
}
.manager-project-skeleton-row {
    display: flex;
    flex-direction: column;
    gap: 8px;
}
.manager-project-skeleton-heading {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
}
.manager-project-skeleton-name {
    width: 55%;
    height: 13px;
}
.manager-project-skeleton-percent {
    width: 34px;
    height: 12px;
}
.manager-project-skeleton-progress {
    width: 100%;
    height: 7px;
    border-radius: 999px;
}

.manager-sales-card-skeleton,
.manager-performance-card-skeleton {
    display: flex;
    flex-direction: column;
    align-items: flex-start;
    gap: 10px;
    width: 100%;
    padding-top: 10px;
}
.manager-sales-value-skeleton {
    width: 125px;
    height: 27px;
}
.manager-sales-caption-skeleton {
    width: 72px;
    height: 12px;
}
.manager-sales-summary-skeleton {
    display: flex;
    flex-direction: column;
    gap: 8px;
    width: 100%;
    margin-top: 3px;
}
.manager-sales-line-skeleton {
    width: 88%;
    height: 11px;
}
.manager-sales-line-skeleton.short {
    width: 68%;
}
.manager-performance-value-skeleton {
    width: 52px;
    height: 27px;
}
.manager-performance-caption-skeleton {
    width: 105px;
    height: 12px;
}
.manager-performance-line-skeleton {
    width: 78%;
    height: 11px;
}

.manager-sales-modal-skeleton {
    display: flex;
    flex-direction: column;
    gap: 18px;
    padding: 20px;
}
.manager-sales-modal-kpis {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 12px;
}
.manager-sales-modal-kpi {
    display: flex;
    flex-direction: column;
    gap: 9px;
    padding: 14px;
    border: 1px solid var(--border-color);
    border-radius: 6px;
}
.manager-sales-modal-label {
    width: 65%;
    height: 11px;
}
.manager-sales-modal-value {
    width: 82%;
    height: 22px;
}
.manager-sales-modal-section-title {
    width: 155px;
    height: 17px;
}
.manager-sales-modal-row {
    display: grid;
    grid-template-columns: 2fr 1fr 1fr;
    gap: 14px;
    padding: 11px 0;
    border-bottom: 1px solid var(--border-color);
}
.manager-sales-modal-cell {
    width: 75%;
    height: 13px;
}
.manager-sales-modal-cell.wide {
    width: 90%;
}

/* Layout comes from the real classes (performance-kpi-grid, performance-kpi,
   performance-table-section, performance-table-wrap). Only bar sizes here. */
.manager-performance-modal-skeleton {
    display: flex;
    flex-direction: column;
}
.performance-kpi-skeleton,
.performance-kpi-skeleton:hover {
    transform: none;
    cursor: default;
}
.manager-performance-kpi-label {
    width: 60%;
    height: 13px;
}
.manager-performance-kpi-value {
    width: 56px;
    height: 28px;
}
.manager-performance-kpi-caption {
    width: 75%;
    height: 11px;
}
.manager-performance-table-title {
    width: 190px;
    height: 16px;
}
.manager-performance-table-count {
    width: 120px;
    height: 12px;
}
.manager-performance-table-row {
    display: grid;
    grid-template-columns: minmax(180px, 2fr) repeat(5, minmax(0, 1fr));
    align-items: center;
    gap: 16px;
    padding: 14px 13px;
    border-bottom: 1px solid #f0f2f5;
}
.manager-performance-table-row:last-child {
    border-bottom: 0;
}
.manager-performance-table-row.is-head {
    padding: 13px;
    background: #f8fafc;
    border-bottom: 1px solid #e8edf2;
}
.manager-performance-table-employee {
    display: flex;
    flex-direction: column;
    gap: 6px;
}
.manager-performance-table-name {
    width: 110px;
    height: 13px;
}
.manager-performance-table-sub {
    width: 80px;
    height: 10px;
}
.manager-performance-table-cell {
    width: 60%;
    height: 12px;
}
.manager-performance-table-row.is-head .manager-performance-table-cell {
    width: 70%;
    height: 11px;
}

@media (max-width: 640px) {
    .manager-sales-modal-kpis {
        grid-template-columns: repeat(2, minmax(0, 1fr));
    }
}

</style>