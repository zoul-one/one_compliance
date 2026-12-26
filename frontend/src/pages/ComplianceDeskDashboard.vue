<template>
    <div class="compliance-desk">
        <!-- HEADER -->
        <header class="desk-header">
            <div class="desk-title">
                <span class="title-icon">
                    <img :src="DESK_ICON" alt="" />
                </span>
                <div>
                    <h2>Compliance Desk</h2>
                    <p>
                        {{ greeting }}<span v-if="userName">, {{ userName }}</span>
                        <span class="title-date">· {{ todayLabel }}</span>
                    </p>
                </div>
            </div>

            <div class="desk-actions">
                <!-- Always rendered at a fixed width so the header doesn't shift
                     when data arrives. Disabled while loading or when there is
                     nothing to choose. -->
                <select
                    v-model="company"
                    class="scope-select"
                    aria-label="Company"
                    title="Filters projects, tasks, agreements and sales orders"
                    :disabled="!hasData || companies.length < 2"
                    @change="changeCompany"
                >
                    <option v-if="companies.length === 1" :value="null">{{ companies[0] }}</option>
                    <option v-else :value="null">All companies</option>
                    <option
                        v-for="c in companies.length > 1 ? companies : []"
                        :key="c"
                        :value="c"
                    >
                        {{ c }}
                    </option>
                </select>
                <select
                    v-model="department"
                    :disabled="!hasData || (!departments.length && !department)"
                    class="scope-select"
                    aria-label="Department"
                    :title="company ? `Departments of ${company}` : 'Filters project and task numbers'"
                    @change="changeScope"
                >
                    <option :value="null">All departments</option>
                    <option v-for="d in departments" :key="d" :value="d">{{ d }}</option>
                </select>
                <div class="search-box">
                    <Icon name="lucide-search" class="search-icon" />
                    <input
                        v-model="search"
                        type="search"
                        placeholder="Find a shortcut or report"
                        aria-label="Find a shortcut or report"
                    />
                </div>
                <Button
                    v-for="action in quickCreate"
                    :key="action.doctype"
                    size="sm"
                    variant="subtle"
                    @click="newDoc(action.doctype)"
                >
                    <template #prefix>
                        <Icon name="lucide-plus" />
                    </template>
                    {{ action.label }}
                </Button>
                <Button
                    size="sm"
                    variant="ghost"
                    title="Refresh"
                    aria-label="Refresh"
                    :loading="loading"
                    @click="reload"
                >
                    <Icon name="lucide-refresh-cw" />
                </Button>
            </div>
        </header>

        <!-- ERROR -->
        <div v-if="errorMessage" class="desk-error">
            <span>{{ errorMessage }}</span>
            <Button size="sm" @click="reload">Retry</Button>
        </div>

        <!-- KPI CARDS -->
        <section v-if="!search" class="kpi-grid">
            <template v-if="hasData">
                <div
                    v-for="(kpi, index) in kpis"
                    :key="kpi.key"
                    class="kpi-wrap"
                    :class="{ 'is-open': openKpi === kpi.key }"
                    @mouseenter="hoverKpi(kpi.key)"
                    @mouseleave="leaveKpi"
                    @focusin="hoverKpi(kpi.key, 0)"
                    @focusout="leaveKpi"
                >
                    <button
                        type="button"
                        class="kpi-card"
                        :class="kpi.tone ? `tone-${kpi.tone}` : ''"
                        @click="openList(kpi.doctype, kpi.filters)"
                    >
                        <div class="kpi-heading">
                            <span class="chip-icon">
                                <Icon :name="iconFor(kpi.key)" />
                            </span>
                            <span class="kpi-label">{{ kpi.label }}</span>
                        </div>
                        <div class="kpi-value">{{ formatNumber(kpi.value) }}</div>
                    </button>

                    <!-- Hover overview: loaded on demand, cached per company/department -->
                    <div
                        v-if="openKpi === kpi.key"
                        class="kpi-pop"
                        :class="{ 'align-right': index % 3 === 2 }"
                        role="dialog"
                        :aria-label="`${kpi.label} overview`"
                    >
                        <template v-if="insightFor(kpi.key)?.data">
                            <div class="pop-stats">
                                <component
                                    :is="isStatClickable(stat) ? 'button' : 'div'"
                                    v-for="stat in insightFor(kpi.key).data.stats"
                                    :key="stat.label"
                                    :type="isStatClickable(stat) ? 'button' : undefined"
                                    class="pop-stat"
                                    :class="[stat.tone ? `tone-${stat.tone}` : '', { clickable: isStatClickable(stat) }]"
                                    :title="stat.hint || undefined"
                                    @click="openStat(insightFor(kpi.key).data.doctype, stat)"
                                >
                                    <span class="pop-stat-value">{{ formatStat(stat.value) }}</span>
                                    <span class="pop-stat-label">{{ stat.label }}</span>
                                </component>
                            </div>

                            <div
                                v-if="insightFor(kpi.key).data.breakdown?.rows?.length"
                                class="pop-breakdown"
                            >
                                <div class="pop-title">{{ insightFor(kpi.key).data.breakdown.title }}</div>
                                <template v-if="insightFor(kpi.key).data.breakdown.kind === 'list'">
                                    <button
                                        v-for="row in insightFor(kpi.key).data.breakdown.rows"
                                        :key="row.doc"
                                        type="button"
                                        class="pop-list-row"
                                        @click="openForm(insightFor(kpi.key).data.doctype, row.doc)"
                                    >
                                        <span class="pop-row-label">{{ row.label }}</span>
                                        <span class="pop-row-value">{{ row.value }}</span>
                                    </button>
                                </template>
                                <template v-else>
                                    <button
                                        v-for="row in insightFor(kpi.key).data.breakdown.rows"
                                        :key="row.label"
                                        type="button"
                                        class="pop-bar-row"
                                        @click="openList(insightFor(kpi.key).data.doctype, row.route_options)"
                                    >
                                        <span class="pop-row-label">{{ row.label }}</span>
                                        <span class="pop-bar-track">
                                            <span
                                                class="pop-bar-fill"
                                                :style="{ width: popBarWidth(row.value, insightFor(kpi.key).data.breakdown.rows) }"
                                            ></span>
                                        </span>
                                        <span class="pop-row-value">{{ formatNumber(row.value) }}</span>
                                    </button>
                                </template>
                            </div>
                            <div class="pop-hint">Click the card to open the full list</div>
                        </template>

                        <div v-else-if="insightFor(kpi.key)?.error" class="pop-message">
                            Couldn't load the overview.
                        </div>
                        <div v-else class="pop-loading">
                            <span v-for="n in 3" :key="n" class="skeleton pop-skeleton-stat"></span>
                            <span class="skeleton pop-skeleton-line"></span>
                            <span class="skeleton pop-skeleton-line short"></span>
                        </div>
                    </div>
                </div>
            </template>
            <template v-else>
                <div v-for="n in 9" :key="n" class="kpi-card skeleton"></div>
            </template>
        </section>

        <!-- First load only: hold the page's shape so nothing jumps when data lands -->
        <template v-if="!search && !hasData && !errorMessage">
            <div class="attention-grid placeholder-block">
                <div v-for="n in 6" :key="n" class="skeleton placeholder-panel"></div>
            </div>
            <div class="skeleton placeholder-strip"></div>
            <div class="skeleton placeholder-table"></div>
        </template>

        <!-- NEEDS ATTENTION: what a manager has to act on -->
        <section v-if="!search && hasData && attention" class="attention-section">
            <div class="attention-section-heading">
                <h3>Needs Attention</h3>
                <span v-if="scopeNote" class="scope-note">{{ scopeNote }}</span>
            </div>
            <div class="attention-grid">
                <!-- 1. APPROVALS -->
                <AttentionPanel
                    v-if="attention.approvals"
                    title="Waiting for Approval"
                    subtitle="Decisions in your hands"
                    icon="lucide-stamp"
                    tone="warning"
                    :count="attention.approvals.total"
                    empty-text="Nothing is waiting on you."
                    view-all-label=""
                >
                    <ul class="att-list">
                        <li v-for="stage in attention.approvals.stages" :key="stage.label">
                            <button
                                type="button"
                                class="att-row"
                                :class="{ 'is-info': stage.info }"
                                @click="openList(stage.doctype, stage.route_options)"
                            >
                                <span class="att-main">
                                    <span class="att-name">{{ stage.label }}</span>
                                    <span class="att-meta">
                                        Oldest {{ ageLabel(stage.oldest_days) }}
                                    </span>
                                </span>
                                <span class="att-number">{{ formatNumber(stage.count) }}</span>
                            </button>
                        </li>
                    </ul>
                </AttentionPanel>

                <!-- 2. UNASSIGNED WORK -->
                <AttentionPanel
                    v-if="attention.unassigned"
                    title="Unassigned Work"
                    subtitle="Active, with nobody on it"
                    icon="lucide-user-x"
                    tone="warning"
                    :count="attention.unassigned.total"
                    empty-text="Everything has an owner."
                    :view-all-label="unassignedPart ? `Assign ${unassignedPart.label.toLowerCase()}` : ''"
                    @view-all="openList(unassignedPart.doctype, unassignedPart.route_options)"
                >
                    <div class="kind-filter att-toggle" role="group" aria-label="Show unassigned">
                        <button
                            v-for="part in attention.unassigned.parts"
                            :key="part.doctype"
                            type="button"
                            class="kind-option"
                            :class="{ active: unassignedPart?.doctype === part.doctype }"
                            :aria-pressed="unassignedPart?.doctype === part.doctype"
                            @click="unassignedKind = part.doctype"
                        >
                            {{ part.label }}
                            <span class="kind-count">{{ formatNumber(part.count) }}</span>
                        </button>
                    </div>
                    <div v-if="unassignedPart && !unassignedPart.count" class="att-empty">
                        All {{ unassignedPart.label.toLowerCase() }} have an owner.
                    </div>
                    <ul v-else-if="unassignedPart" class="att-list">
                        <li v-for="row in unassignedPart.rows" :key="row.name">
                            <button
                                type="button"
                                class="att-row"
                                @click="openForm(unassignedPart.doctype, row.name)"
                            >
                                <span class="att-main">
                                    <template v-if="unassignedPart.doctype === 'Task'">
                                        <span class="att-name">{{ row.subject || row.name }}</span>
                                        <span class="att-meta">{{ row.project || 'No project' }}</span>
                                    </template>
                                    <template v-else>
                                        <span class="att-name">{{ row.project_name || row.name }}</span>
                                        <span class="att-meta">{{ row.customer || '—' }}</span>
                                    </template>
                                </span>
                                <Badge
                                    v-if="row.exp_end_date || row.expected_end_date"
                                    :theme="dueTheme(daysFromToday(row.exp_end_date || row.expected_end_date))"
                                >
                                    {{ dueLabel(daysFromToday(row.exp_end_date || row.expected_end_date)) }}
                                </Badge>
                            </button>
                        </li>
                    </ul>
                </AttentionPanel>

                <!-- 3. AGREEMENT RENEWALS -->
                <AttentionPanel
                    v-if="attention.renewals"
                    title="Agreement Renewals"
                    :subtitle="`Ending in ${attention.renewals.window_days} days · ${attention.renewals.within_30} within 30`"
                    icon="lucide-calendar-sync"
                    :tone="attention.renewals.within_30 ? 'danger' : 'neutral'"
                    :count="attention.renewals.total"
                    empty-text="No agreements ending soon."
                    @view-all="openList('Compliance Agreement', attention.renewals.route_options)"
                >
                    <ul class="att-list">
                        <li v-for="agreement in attention.renewals.rows" :key="agreement.name">
                            <button
                                type="button"
                                class="att-row"
                                @click="openForm('Compliance Agreement', agreement.name)"
                            >
                                <span class="att-main">
                                    <span class="att-name">{{ agreement.customer || agreement.name }}</span>
                                    <span class="att-meta">{{ agreement.name }}</span>
                                </span>
                                <Badge :theme="agreement.days_left <= 30 ? 'red' : 'orange'">
                                    {{ endsLabel(agreement.days_left) }}
                                </Badge>
                            </button>
                        </li>
                    </ul>
                </AttentionPanel>

                <!-- 4. MISSING PROJECTS -->
                <AttentionPanel
                    v-if="attention.missing_projects"
                    title="Missing Projects"
                    :subtitle="`Due in the last ${attention.missing_projects.window_days} days, not created`"
                    icon="lucide-folder-x"
                    tone="danger"
                    :count="attention.missing_projects.total"
                    empty-text="Every expected project exists."
                    view-all-label="Open report"
                    @view-all="openReportWith(attention.missing_projects.report, attention.missing_projects.route_options)"
                >
                    <ul class="att-list">
                        <li
                            v-for="row in attention.missing_projects.rows"
                            :key="`${row.compliance_agreement}-${row.compliance_sub_category}-${row.expected_start_date}`"
                        >
                            <button
                                type="button"
                                class="att-row"
                                @click="openForm('Compliance Agreement', row.compliance_agreement)"
                            >
                                <span class="att-main">
                                    <span class="att-name">{{ row.customer }}</span>
                                    <span class="att-meta">{{ row.compliance_sub_category }}</span>
                                </span>
                                <span class="att-date">{{ formatDate(row.expected_start_date) }}</span>
                            </button>
                        </li>
                    </ul>
                </AttentionPanel>

                <!-- 5. ON HOLD & STALLED: work that isn't moving -->
                <AttentionPanel
                    v-if="attention.paused"
                    title="On Hold & Stalled"
                    :subtitle="pausedSubtitle"
                    icon="lucide-circle-pause"
                    tone="warning"
                    :count="attention.paused.total"
                    empty-text="Nothing is on hold or stuck."
                    :view-all-label="pausedPart ? 'View all' : ''"
                    @view-all="openList(pausedPart.doctype, pausedPart.route_options)"
                >
                    <div class="kind-filter att-toggle" role="group" aria-label="Show">
                        <button
                            v-for="part in attention.paused.parts"
                            :key="part.key"
                            type="button"
                            class="kind-option"
                            :class="{ active: pausedPart?.key === part.key }"
                            :aria-pressed="pausedPart?.key === part.key"
                            @click="pausedKind = part.key"
                        >
                            {{ part.label }}
                            <span class="kind-count">{{ formatNumber(part.count) }}</span>
                        </button>
                    </div>
                    <div v-if="pausedPart && !pausedPart.count" class="att-empty">
                        {{ pausedEmptyText }}
                    </div>
                    <ul v-else-if="pausedPart" class="att-list">
                        <li v-for="row in pausedPart.rows" :key="row.name">
                            <button
                                type="button"
                                class="att-row"
                                :title="row.reason ? `Reason: ${row.reason}` : undefined"
                                @click="openForm(pausedPart.doctype, row.name)"
                            >
                                <span class="att-main">
                                    <span class="att-name">
                                        {{ row.project_name || row.subject || row.name }}
                                    </span>
                                    <span class="att-meta">
                                        <template v-if="pausedPart.key === 'stalled'">
                                            {{ row.customer || '—' }} · {{ Math.round(row.percent_complete || 0) }}%
                                        </template>
                                        <template v-else-if="row.reason">“{{ row.reason }}”</template>
                                        <template v-else>
                                            {{ row.customer || row.project || 'No reason recorded' }}
                                        </template>
                                    </span>
                                </span>
                                <Badge v-if="pausedPart.key === 'stalled'" theme="orange">
                                    Idle {{ row.idle_days }}d
                                </Badge>
                                <Badge
                                    v-else
                                    theme="gray"
                                    :title="row.held_since_exact
                                        ? `On hold since ${formatDate(row.held_since)}`
                                        : `Approximate: no hold comment, based on last change (${formatDate(row.held_since)})`"
                                >
                                    On hold {{ row.held_since_exact ? '' : '~' }}{{ row.held_days }}d
                                </Badge>
                            </button>
                        </li>
                    </ul>
                </AttentionPanel>

                <!-- 6. COMPLIANCE RISK -->
                <AttentionPanel
                    v-if="attention.risk"
                    title="Compliance Risk"
                    :subtitle="`DSC and DIN KYC expired or expiring (±${attention.risk.window_days} days)`"
                    icon="lucide-shield-alert"
                    tone="danger"
                    :count="attention.risk.total"
                    empty-text="No client signatures or KYC at risk."
                    :view-all-label="riskPart ? `View all ${riskPart.label}` : ''"
                    @view-all="openList(riskPart.doctype, riskPart.route_options)"
                >
                    <div class="kind-filter att-toggle" role="group" aria-label="Show">
                        <button
                            type="button"
                            class="kind-option"
                            :class="{ active: riskKind === 'all' }"
                            :aria-pressed="riskKind === 'all'"
                            @click="riskKind = 'all'"
                        >
                            All
                            <span class="kind-count">{{ formatNumber(attention.risk.total) }}</span>
                        </button>
                        <button
                            v-for="part in attention.risk.parts"
                            :key="part.doctype"
                            type="button"
                            class="kind-option"
                            :class="{ active: riskKind === part.doctype }"
                            :aria-pressed="riskKind === part.doctype"
                            @click="riskKind = part.doctype"
                        >
                            {{ part.label }}
                            <span class="kind-count">{{ formatNumber(part.count) }}</span>
                        </button>
                    </div>
                    <div v-if="!riskRows.length" class="att-empty">
                        Nothing expiring here.
                    </div>
                    <ul v-else class="att-list">
                        <li v-for="row in riskRows" :key="`${row.doctype}-${row.name}`">
                            <button type="button" class="att-row" @click="openForm(row.doctype, row.name)">
                                <span class="att-main">
                                    <span class="att-name">{{ row.title }}</span>
                                    <span class="att-meta">{{ row.doctype }}</span>
                                </span>
                                <Badge :theme="row.days_left < 0 ? 'red' : 'orange'">
                                    {{ expiryLabel(row.days_left) }}
                                </Badge>
                            </button>
                        </li>
                    </ul>
                </AttentionPanel>
            </div>
        </section>

        <!-- OVERDUE BY CATEGORY: one full-width strip, as tall as its content -->
        <section v-if="!search && hasData" class="panel overdue-strip">
            <div class="panel-heading">
                <span class="chip-icon danger">
                    <Icon name="lucide-alarm-clock" />
                </span>
                <span>Overdue Projects by Category</span>
                <span v-if="overdueTotal" class="overdue-total">
                    {{ formatNumber(overdueTotal) }} overdue
                </span>
            </div>
            <div v-if="!overdueByCategory.length" class="panel-empty compact">
                <Icon name="lucide-circle-check-big" />
                No overdue projects. Nice work.
            </div>
            <template v-else>
                <div class="stack-bar" role="img" :aria-label="overdueSummary">
                    <button
                        v-for="(row, index) in overdueByCategory"
                        :key="row.category_type || 'none'"
                        type="button"
                        class="stack-segment"
                        :style="{
                            flexGrow: row.count,
                            background: categoryColor(index),
                        }"
                        :title="`${row.category_type || 'Uncategorised'}: ${row.count}`"
                        @click="openOverdueCategory(row.category_type)"
                    ></button>
                </div>
                <div class="stack-legend">
                    <button
                        v-for="(row, index) in overdueByCategory"
                        :key="row.category_type || 'none'"
                        type="button"
                        class="legend-item"
                        @click="openOverdueCategory(row.category_type)"
                    >
                        <span class="legend-dot" :style="{ background: categoryColor(index) }"></span>
                        <span class="legend-label">{{ row.category_type || 'Uncategorised' }}</span>
                        <strong>{{ formatNumber(row.count) }}</strong>
                    </button>
                </div>
            </template>
        </section>

        <!-- UPCOMING DEADLINES: full-width table -->
        <section v-if="!search && hasData" class="panel deadlines-panel">
            <div class="panel-heading deadlines-heading">
                <span class="chip-icon">
                    <Icon name="lucide-calendar-clock" />
                </span>
                <span>Upcoming Deadlines</span>
                <div class="deadlines-tools">
                    <div class="kind-filter" role="group" aria-label="Show projects">
                        <button
                            v-for="kind in projectKinds"
                            :key="kind.value"
                            type="button"
                            class="kind-option"
                            :class="{ active: projectKind === kind.value }"
                            :aria-pressed="projectKind === kind.value"
                            @click="setProjectKind(kind.value)"
                        >
                            {{ kind.label }}
                            <span
                                v-if="deadlineCounts[kind.value] !== undefined"
                                class="kind-count"
                            >
                                {{ formatNumber(deadlineCounts[kind.value]) }}
                            </span>
                        </button>
                    </div>
                    <button
                        type="button"
                        class="panel-link"
                        @click="openList('Project', deadlinesListFilters())"
                    >
                        View all
                    </button>
                    <div class="sort-control">
                        <button
                            type="button"
                            class="sort-order"
                            :title="sortOrder === 'asc' ? 'Ascending' : 'Descending'"
                            :aria-label="sortOrder === 'asc' ? 'Sorted ascending, switch to descending' : 'Sorted descending, switch to ascending'"
                            @click="toggleSortOrder"
                        >
                            <Icon
                                :name="sortOrder === 'asc'
                                    ? 'lucide-arrow-up-narrow-wide'
                                    : 'lucide-arrow-down-wide-narrow'"
                            />
                        </button>
                        <select
                            v-model="sortBy"
                            class="sort-select"
                            aria-label="Sort by"
                            @change="loadDeadlines"
                        >
                            <option
                                v-for="option in sortOptions"
                                :key="option.value"
                                :value="option.value"
                            >
                                {{ option.label }}
                            </option>
                        </select>
                    </div>
                </div>
            </div>

            <div v-if="deadlinesLoading && !upcomingDue.length" class="panel-empty">
                Loading…
            </div>
            <div v-else-if="!upcomingDue.length" class="panel-empty">
                <Icon name="lucide-calendar-check" />
                {{ emptyDeadlinesMessage }}
            </div>
            <div
                v-else
                class="deadline-table"
                role="table"
                aria-label="Upcoming deadlines"
                :class="{ 'is-loading': deadlinesLoading }"
            >
                <div class="deadline-head" role="row">
                    <span role="columnheader">Project</span>
                    <span role="columnheader" class="col-customer">Customer</span>
                    <span role="columnheader" class="col-category">Category</span>
                    <span role="columnheader">End Date</span>
                    <span role="columnheader">Progress</span>
                </div>
                <button
                    v-for="project in upcomingDue"
                    :key="project.name"
                    type="button"
                    class="deadline-row"
                    role="row"
                    @click="openForm('Project', project.name)"
                >
                    <span class="deadline-project" role="cell">
                        <span class="deadline-name" :title="project.project_name">
                            {{ project.project_name || project.name }}
                        </span>
                        <span v-if="project.custom_is_internal" class="kind-badge">Internal</span>
                        <!-- Shown only on narrow screens, where the columns are hidden -->
                        <span class="deadline-meta-mobile">
                            {{ project.custom_is_internal ? 'Internal' : (project.customer || '—') }}
                            <template v-if="project.category_type">· {{ project.category_type }}</template>
                        </span>
                    </span>
                    <span class="col-customer cell-muted" role="cell" :title="project.customer">
                        {{ project.custom_is_internal ? '—' : (project.customer || '—') }}
                    </span>
                    <span class="col-category cell-muted" role="cell">
                        {{ project.category_type || '—' }}
                    </span>
                    <span class="deadline-due" role="cell">
                        <span class="due-date">{{ formatDate(project.expected_end_date) }}</span>
                        <Badge :theme="dueTheme(project.days_left)">
                            {{ dueLabel(project.days_left) }}
                        </Badge>
                    </span>
                    <span class="deadline-progress" role="cell">
                        <span class="progress-track">
                            <span
                                class="progress-fill"
                                :class="{ 'is-done': (project.percent_complete || 0) >= 100 }"
                                :style="{ width: `${Math.min(100, Math.round(project.percent_complete || 0))}%` }"
                            ></span>
                        </span>
                        <span class="progress-value">{{ Math.round(project.percent_complete || 0) }}%</span>
                    </span>
                </button>
            </div>
        </section>

        <!-- WORKSPACE SECTIONS -->
        <section
            v-for="section in filteredSections"
            :key="section.key"
            class="panel shortcut-section"
        >
            <div class="panel-heading">
                <span class="chip-icon">
                    <Icon :name="iconFor(section.key)" />
                </span>
                <span class="section-title">
                    <span>{{ section.label }}</span>
                    <span v-if="section.description" class="section-description">
                        {{ section.description }}
                    </span>
                </span>
            </div>
            <div class="shortcut-grid">
                <div
                    v-for="item in section.items"
                    :key="item.label"
                    class="shortcut-tile"
                    role="link"
                    tabindex="0"
                    @click="openShortcut(item)"
                    @keydown.enter="openShortcut(item)"
                >
                    <span class="chip-icon">
                        <Icon :name="iconFor(item.label)" />
                    </span>
                    <span class="shortcut-text">
                        <span class="shortcut-label">{{ item.label }}</span>
                        <span class="shortcut-meta">
                            <template v-if="item.breakdown">
                                <template
                                    v-for="(part, index) in item.breakdown"
                                    :key="part.label"
                                >
                                    <span v-if="index" class="meta-sep">·</span>
                                    <button
                                        type="button"
                                        class="meta-part"
                                        :title="`${part.label} ${item.label}`"
                                        @click.stop="openList(item.link_to, part.route_options)"
                                        @keydown.enter.stop
                                    >
                                        <strong>{{ formatNumber(part.count) }}</strong>
                                        {{ part.label }}
                                    </button>
                                </template>
                            </template>
                            <template v-else-if="item.count !== undefined && item.count !== null">
                                <strong>{{ formatNumber(item.count) }}</strong>
                                {{ item.count_label }}
                            </template>
                            <template v-else>{{ shortcutHint(item) }}</template>
                        </span>
                    </span>
                    <button
                        v-if="item.type === 'DocType' && !item.is_single && item.count !== undefined"
                        type="button"
                        class="tile-add"
                        :title="`New ${item.label}`"
                        :aria-label="`New ${item.label}`"
                        @click.stop="newDoc(item.link_to)"
                    >
                        <Icon name="lucide-plus" />
                    </button>
                </div>
            </div>
        </section>

        <!-- REPORTS -->
        <section v-if="filteredReports.length" class="panel shortcut-section">
            <div class="panel-heading">
                <span class="chip-icon">
                    <Icon name="lucide-chart-column" />
                </span>
                <span>Reports</span>
            </div>
            <div class="report-grid">
                <button
                    v-for="report in filteredReports"
                    :key="report.name"
                    type="button"
                    class="report-link"
                    @click="openReport(report)"
                >
                    <Icon name="lucide-file-chart-column" />
                    <span>{{ report.name }}</span>
                </button>
            </div>
        </section>

        <div
            v-if="search && !filteredSections.length && !filteredReports.length"
            class="panel panel-empty"
        >
            Nothing matches “{{ search }}”.
        </div>
    </div>
</template>

<script setup>
import { computed, reactive, ref, watch } from 'vue'
import { Badge, Button, Icon, call } from 'frappe-ui'
import AttentionPanel from '../components/compliance_desk/AttentionPanel.vue'
import { openSalesOrderQuickEntry } from '../utils/salesOrderQuickEntry'

const frappe = window.frappe
const API = 'one_compliance.one_compliance.api.compliance_desk'
// Served by Frappe, not bundled: a bound :src keeps Vite from trying to import it.
const DESK_ICON = '/assets/one_compliance/images/desk-icons/compliance-desk.svg'

// frappe-ui's `call` always POSTs and only adds the CSRF header when
// `window.csrf_token` exists. Desk keeps the token in `frappe.csrf_token`, so
// without this Frappe rejects the request with CSRFTokenError.
function deskCall(method, args = {}) {
    return call(method, args, {
        headers: { 'X-Frappe-CSRF-Token': frappe?.csrf_token || window.csrf_token || '' },
    })
}

/**
 * Calls a method and keeps only the newest answer.
 *
 * frappe-ui's createResource lets whichever response lands last win, even an
 * older one, and its abort() is not wired to the request. With quick filter
 * changes that showed stale numbers and snapped the dropdowns back. Here each
 * run gets a number and any answer that isn't from the latest run is dropped.
 */
function useLatestCall(method) {
    const state = reactive({ data: null, loading: false, error: null })
    let latest = 0

    async function run(args = {}) {
        const id = ++latest
        state.loading = true
        try {
            const result = await deskCall(method, args)
            if (id !== latest) return
            state.data = result
            state.error = null
        } catch (error) {
            if (id === latest) state.error = error
        } finally {
            if (id === latest) state.loading = false
        }
    }

    // Forget current data and ignore any answer still on its way.
    function reset() {
        latest++
        state.data = null
        state.loading = false
    }

    return { state, run, reset }
}

const desk = useLatestCall(`${API}.get_compliance_desk_data`)
const deadlines = useLatestCall(`${API}.get_upcoming_due_projects`)

// ---- Company / department filter (remembered per viewer in this browser) ----
const COMPANY_KEY = 'compliance_desk:company'
const DEPARTMENT_KEY = 'compliance_desk:department'

function readStored(key) {
    try {
        return window.localStorage.getItem(key) || null
    } catch {
        return null
    }
}

function store(key, value) {
    try {
        if (value) window.localStorage.setItem(key, value)
        else window.localStorage.removeItem(key)
    } catch {
        // Storage blocked (private window etc.): the filter just isn't remembered.
    }
}

const company = ref(readStored(COMPANY_KEY))
const department = ref(readStored(DEPARTMENT_KEY))

function scopeParams() {
    return { company: company.value, department: department.value }
}

function changeCompany() {
    // Departments belong to a company; the server sends the new company's
    // list and drops a department that isn't in it.
    changeScope()
}

function changeScope() {
    store(COMPANY_KEY, company.value)
    store(DEPARTMENT_KEY, department.value)
    loadDesk()
}

// Whole page in one request: scope plus the deadlines sort/kind, so every
// section updates together. Any separate deadlines answer is dropped.
function loadDesk() {
    deadlines.reset()
    clearInsights()
    desk.run({
        ...scopeParams(),
        sort_by: sortBy.value,
        sort_order: sortOrder.value,
        project_kind: projectKind.value,
    })
}

function scopeFilters() {
    const filters = {}
    if (company.value) filters.company = company.value
    if (department.value) filters.department = department.value
    return filters
}

const search = ref('')

// Icons live here, not in the API: Tailwind only generates the icon classes
// it can see written out in frontend source.
const ICONS = {
    // KPI cards
    customers: 'lucide-building-2',
    agreements: 'lucide-file-signature',
    projects: 'lucide-folder-kanban',
    internal_projects: 'lucide-building',
    overdue_projects: 'lucide-alarm-clock',
    open_tasks: 'lucide-circle-dot',
    working_tasks: 'lucide-loader',
    overdue_tasks: 'lucide-triangle-alert',
    completed_tasks: 'lucide-circle-check-big',
    // Sections
    sales: 'lucide-handshake',
    operations: 'lucide-briefcase',
    vault: 'lucide-shield-check',
    setup: 'lucide-layers',
    tools: 'lucide-zap',
    // Shortcuts
    'Lead': 'lucide-user-plus',
    'Opportunity': 'lucide-target',
    'Customer': 'lucide-building-2',
    'Compliance Agreement': 'lucide-file-signature',
    'Sales Order': 'lucide-shopping-cart',
    'Project': 'lucide-folder-kanban',
    'Inward Register': 'lucide-inbox',
    'Outward Register': 'lucide-send',
    'Digital Signature': 'lucide-pen-tool',
    'Task Bulk Assignment': 'lucide-list-checks',
    'Customer Document': 'lucide-folder-open',
    'Customer Credentials': 'lucide-key-round',
    'DIN KYC': 'lucide-id-card',
    'Credential Type': 'lucide-tags',
    'Category Type': 'lucide-shapes',
    'Compliance Category': 'lucide-folder-tree',
    'Compliance Sub Category': 'lucide-list-tree',
    'Project Template': 'lucide-layout-template',
    'Task Checklist Template': 'lucide-list-todo',
    'Purpose': 'lucide-crosshair',
    'Compliance Settings': 'lucide-settings',
    'Project Management Tool': 'lucide-kanban',
    'Customer Document Tool': 'lucide-file-stack',
    'Internal Project Management': 'lucide-building',
}

function iconFor(key) {
    return ICONS[key] || 'lucide-file-text'
}

const data = computed(() => desk.state.data)
const hasData = computed(() => data.value !== null && data.value !== undefined)
const loading = computed(() => desk.state.loading)
const errorMessage = computed(() => {
    const error = desk.state.error
    if (!error) return ''
    return error.message || 'Unable to load the Compliance Desk.'
})

const kpis = computed(() => data.value?.kpis ?? [])
const attention = computed(() => data.value?.attention ?? null)
// ---- Number card hover overview ----
// Opens after a short pause (so sweeping the mouse across doesn't fire nine
// requests), stays open while the pointer is over the card or the popover,
// and caches per card + company + department.
const openKpi = ref(null)
const insightCache = reactive({})
let openTimer = null
let closeTimer = null

function insightCacheKey(key) {
    return `${key}|${company.value || ''}|${department.value || ''}`
}

function insightFor(key) {
    return insightCache[insightCacheKey(key)]
}

async function loadInsight(key) {
    const cacheKey = insightCacheKey(key)
    if (insightCache[cacheKey]) return
    insightCache[cacheKey] = { data: null, error: null }
    try {
        insightCache[cacheKey].data = await deskCall(`${API}.get_kpi_insight`, { key, ...scopeParams() })
    } catch (error) {
        insightCache[cacheKey].error = error
    }
}

function hoverKpi(key, delay = 250) {
    clearTimeout(closeTimer)
    clearTimeout(openTimer)
    if (openKpi.value === key) return
    openTimer = setTimeout(() => {
        openKpi.value = key
        loadInsight(key)
    }, openKpi.value ? 0 : delay)
}

function leaveKpi() {
    clearTimeout(openTimer)
    closeTimer = setTimeout(() => {
        openKpi.value = null
    }, 150)
}

function clearInsights() {
    for (const key of Object.keys(insightCache)) delete insightCache[key]
}

function isStatClickable(stat) {
    return Boolean(stat.doc || stat.route_options)
}

// A stat opens one record (e.g. the oldest overdue) or a filtered list.
function openStat(doctype, stat) {
    if (stat.doc) openForm(doctype, stat.doc)
    else if (stat.route_options) openList(doctype, stat.route_options)
}

function formatStat(value) {
    return typeof value === 'number' ? formatNumber(value) : value
}

function popBarWidth(value, rows) {
    const max = Math.max(1, ...rows.map(r => r.value))
    return `${Math.max(6, (value / max) * 100)}%`
}

// In-panel toggles (switch the list in place instead of leaving the page)
const unassignedKind = ref('Task')
const unassignedPart = computed(() => {
    const parts = attention.value?.unassigned?.parts ?? []
    return parts.find(p => p.doctype === unassignedKind.value) ?? parts[0] ?? null
})

const pausedKind = ref('stalled')
const pausedPart = computed(() => {
    const parts = attention.value?.paused?.parts ?? []
    return parts.find(p => p.key === pausedKind.value) ?? parts[0] ?? null
})
const pausedSubtitle = computed(() => ({
    stalled: `Active, no activity in ${attention.value?.paused?.stalled_days ?? 14}+ days`,
    held_projects: 'Longest on hold first · hover for reason',
    held_tasks: 'On hold by themselves, not via their project',
})[pausedPart.value?.key] ?? '')
const pausedEmptyText = computed(() => ({
    stalled: 'All active projects are moving.',
    held_projects: 'No projects on hold.',
    held_tasks: 'No tasks on hold by themselves.',
})[pausedPart.value?.key] ?? '')

const riskKind = ref('all')
const riskPart = computed(() =>
    (attention.value?.risk?.parts ?? []).find(p => p.doctype === riskKind.value) ?? null
)
const riskRows = computed(() =>
    riskPart.value ? riskPart.value.rows : (attention.value?.risk?.rows ?? [])
)

const companies = computed(() => data.value?.companies ?? [])
const departments = computed(() => data.value?.departments ?? [])

const scopeNote = computed(() => {
    if (company.value && department.value) {
        return `${company.value} · ${department.value} (department applies to projects and tasks)`
    }
    if (company.value) return `Filtered to ${company.value}`
    if (department.value) return `Projects and tasks filtered to ${department.value}`
    return ''
})

// The server drops a company or department that doesn't exist, or a
// department outside the chosen company; follow what it actually applied.
watch(data, value => {
    if (!value) return
    if ((value.company ?? null) !== company.value) {
        company.value = value.company ?? null
        store(COMPANY_KEY, company.value)
    }
    if ((value.department ?? null) !== department.value) {
        department.value = value.department ?? null
        store(DEPARTMENT_KEY, department.value)
    }
})
const overdueByCategory = computed(() => data.value?.overdue_by_category ?? [])
// Upcoming Deadlines arrive with the main payload. Changing the sort or the
// All/Client/Internal toggle refetches just this list.
const sortOptions = [
    { value: 'expected_end_date', label: 'End Date' },
    { value: 'percent_complete', label: 'Progress' },
    { value: 'project_name', label: 'Project Name' },
    { value: 'customer', label: 'Customer' },
    { value: 'modified', label: 'Last Updated' },
    { value: 'creation', label: 'Created On' },
]
const sortBy = ref('expected_end_date')
const sortOrder = ref('asc')

const projectKinds = [
    { value: 'all', label: 'All' },
    { value: 'client', label: 'Client' },
    { value: 'internal', label: 'Internal' },
]
const projectKind = ref('all')

const emptyDeadlinesMessage = computed(() => ({
    all: 'No active projects with an end date.',
    client: 'No active client projects with an end date.',
    internal: 'No active internal projects with an end date.',
})[projectKind.value])

function setProjectKind(kind) {
    if (projectKind.value === kind) return
    projectKind.value = kind
    loadDeadlines()
}

function deadlinesListFilters() {
    const filters = { status: ['in', ['Open', 'Overdue']], ...scopeFilters() }
    if (projectKind.value !== 'all') {
        filters.custom_is_internal = projectKind.value === 'internal' ? 1 : 0
    }
    return filters
}

const deadlinesData = computed(() => deadlines.state.data ?? data.value?.upcoming_due ?? null)
const deadlinesLoading = computed(() => deadlines.state.loading)
const upcomingDue = computed(() => deadlinesData.value?.projects ?? [])
const deadlineCounts = computed(() => deadlinesData.value?.counts ?? {})

function loadDeadlines() {
    deadlines.run({
        sort_by: sortBy.value,
        sort_order: sortOrder.value,
        project_kind: projectKind.value,
        ...scopeParams(),
    })
}

function toggleSortOrder() {
    sortOrder.value = sortOrder.value === 'asc' ? 'desc' : 'asc'
    loadDeadlines()
}
const sections = computed(() => data.value?.sections ?? [])
const reports = computed(() => data.value?.reports ?? [])
const userName = computed(() => data.value?.user?.full_name ?? '')

const quickCreate = [
    { label: 'Lead', doctype: 'Lead' },
    { label: 'Agreement', doctype: 'Compliance Agreement' },
    { label: 'Sales Order', doctype: 'Sales Order' },
]

const greeting = computed(() => {
    const hour = new Date().getHours()
    if (hour < 12) return 'Good morning'
    if (hour < 17) return 'Good afternoon'
    return 'Good evening'
})

const todayLabel = new Date().toLocaleDateString(undefined, {
    weekday: 'long',
    day: 'numeric',
    month: 'long',
    year: 'numeric',
})

const searchTerm = computed(() => search.value.trim().toLowerCase())

const filteredSections = computed(() => {
    if (!searchTerm.value) return sections.value
    return sections.value
        .map(section => ({
            ...section,
            items: section.items.filter(item =>
                item.label.toLowerCase().includes(searchTerm.value)
            ),
        }))
        .filter(section => section.items.length)
})

const filteredReports = computed(() => {
    if (!searchTerm.value) return reports.value
    return reports.value.filter(report =>
        report.name.toLowerCase().includes(searchTerm.value)
    )
})

const overdueTotal = computed(() =>
    overdueByCategory.value.reduce((sum, row) => sum + row.count, 0)
)

const overdueSummary = computed(() =>
    overdueByCategory.value
        .map(row => `${row.category_type || 'Uncategorised'} ${row.count}`)
        .join(', ')
)

// Warm, ordered palette: biggest category darkest. Neighbours stay distinct.
const CATEGORY_COLORS = [
    '#b91c1c', '#ea580c', '#d97706', '#be185d',
    '#dc2626', '#f97316', '#ca8a04', '#9f1239',
]

function categoryColor(index) {
    return CATEGORY_COLORS[index % CATEGORY_COLORS.length]
}

function formatNumber(value) {
    if (value === null || value === undefined) return '—'
    return Number(value).toLocaleString()
}

function dueLabel(days) {
    if (days < 0) return `${Math.abs(days)}d overdue`
    if (days === 0) return 'Due today'
    if (days === 1) return 'Due tomorrow'
    return `In ${days} days`
}

function dueTheme(days) {
    if (days < 0) return 'red'
    if (days <= 3) return 'orange'
    return 'gray'
}

function shortcutHint(item) {
    if (item.hint) return item.hint
    if (item.type === 'Page') return 'Open tool'
    if (item.is_single) return 'Settings'
    return 'Open list'
}

function reload() {
    loadDesk()
}

function daysFromToday(date) {
    const target = new Date(`${date}T00:00:00`)
    const now = new Date()
    now.setHours(0, 0, 0, 0)
    return Math.round((target - now) / 86400000)
}

function ageLabel(days) {
    if (!days) return 'today'
    if (days === 1) return '1 day'
    return `${days} days`
}

function endsLabel(days) {
    if (days === 0) return 'Ends today'
    if (days === 1) return 'Ends tomorrow'
    return `Ends in ${days}d`
}

function expiryLabel(days) {
    if (days < 0) return `Expired ${Math.abs(days)}d ago`
    if (days === 0) return 'Expires today'
    return `Expires in ${days}d`
}

function formatDate(value) {
    if (!value) return ''
    return new Date(`${String(value).slice(0, 10)}T00:00:00`).toLocaleDateString(undefined, {
        day: 'numeric',
        month: 'short',
    })
}

// ---- Navigation (Desk router) ----

function openList(doctype, filters = {}) {
    frappe.route_options = { ...filters }
    frappe.set_route('List', doctype)
}

function openForm(doctype, name) {
    frappe.set_route('Form', doctype, name)
}

function newDoc(doctype) {
    // Sales Order opens a quick entry popup; it can hand over to the full form.
    if (doctype === 'Sales Order') {
        openSalesOrderQuickEntry({
            company: company.value,
            onSaved: () => loadDesk(),
        })
        return
    }
    frappe.new_doc(doctype)
}

function openReportWith(reportName, filters = {}) {
    frappe.route_options = { ...filters }
    frappe.set_route('query-report', reportName)
}

function openOverdueCategory(categoryType) {
    const filters = { status: 'Overdue', ...scopeFilters() }
    filters.category_type = categoryType ? categoryType : ['is', 'not set']
    openList('Project', filters)
}

function openShortcut(item) {
    if (item.type === 'Page') {
        frappe.set_route(item.link_to)
    } else if (item.is_single) {
        frappe.set_route('Form', item.link_to)
    } else {
        openList(item.link_to, item.route_options || {})
    }
}

function openReport(report) {
    if (report.report_type === 'Report Builder') {
        frappe.set_route('List', report.ref_doctype, 'Report', report.name)
    } else {
        frappe.set_route('query-report', report.name)
    }
}

// First load, after every ref it reads has been defined.
loadDesk()
</script>

<style scoped>
.compliance-desk {
    width: 100%;
    padding: 20px 16px 28px;
    box-sizing: border-box;
    display: flex;
    flex-direction: column;
    gap: 16px;
    color: var(--text-color);
}

/* ---------- HEADER ---------- */
.desk-header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    flex-wrap: wrap;
    gap: 14px;
}

.desk-title {
    display: flex;
    align-items: center;
    gap: 12px;
}

.desk-title h2 {
    margin: 0;
    font-size: 20px;
    font-weight: 600;
    letter-spacing: -0.02em;
    color: #1e293b;
}

.desk-title p {
    margin: 2px 0 0;
    font-size: 13px;
    color: #64748b;
}

.title-date {
    margin-left: 4px;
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

.desk-actions {
    display: flex;
    align-items: center;
    flex-wrap: wrap;
    gap: 8px;
}

.search-box {
    position: relative;
    display: flex;
    align-items: center;
}

.search-box input {
    width: 230px;
    height: 28px;
    padding: 0 10px 0 30px;
    font-size: 13px;
    border: 1px solid var(--border-color);
    border-radius: 6px;
    background: var(--surface-card);
    color: var(--text-color);
    outline: none;
}

.search-box input:focus {
    border-color: #93c5fd;
    box-shadow: 0 0 0 2px rgba(59, 130, 246, 0.12);
}

.search-icon {
    position: absolute;
    left: 9px;
    width: 14px;
    height: 14px;
    color: #94a3b8;
    pointer-events: none;
}

.scope-select {
    height: 28px;
    width: 170px;
    flex: 0 0 170px;
    text-overflow: ellipsis;
    padding: 0 8px;
    font-family: inherit;
    font-size: 13px;
    color: #334155;
    background: var(--surface-card);
    border: 1px solid var(--border-color);
    border-radius: 6px;
    outline: none;
    cursor: pointer;
}

.scope-select:disabled {
    color: #94a3b8;
    cursor: default;
}

.scope-select:focus {
    border-color: #93c5fd;
    box-shadow: 0 0 0 2px rgba(59, 130, 246, 0.12);
}

/* ---------- NEEDS ATTENTION ---------- */
.attention-section-heading {
    display: flex;
    align-items: baseline;
    gap: 12px;
    margin: 4px 0 10px;
}

.attention-section-heading h3 {
    margin: 0;
    font-size: 15px;
    font-weight: 600;
    color: #1e293b;
}

.scope-note {
    font-size: 12px;
    color: #64748b;
}

.attention-grid {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 16px;
}

.att-list {
    list-style: none;
    margin: 0;
    padding: 0;
}

.att-row {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
    width: 100%;
    padding: 7px 4px;
    font-family: inherit;
    text-align: left;
    background: none;
    border: none;
    border-bottom: 1px solid #f1f5f9;
    border-radius: 0;
    cursor: pointer;
}

.att-list li:last-child .att-row {
    border-bottom: none;
}

.att-row:hover {
    background: #f8fafc;
}

.att-row.is-info .att-name {
    color: #64748b;
}

.att-main {
    display: flex;
    flex-direction: column;
    min-width: 0;
}

.att-name {
    font-size: 13px;
    font-weight: 500;
    color: #1e293b;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
}

.att-meta {
    font-size: 12px;
    color: #64748b;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
}

.att-number {
    flex-shrink: 0;
    font-size: 15px;
    font-weight: 600;
    color: #334155;
    font-variant-numeric: tabular-nums;
}

.att-date {
    flex-shrink: 0;
    font-size: 12px;
    color: #475569;
    font-variant-numeric: tabular-nums;
}

.att-toggle {
    display: flex;
    margin-bottom: 6px;
}

.att-toggle .kind-option {
    flex: 1;
    padding: 3px 8px;
    white-space: nowrap;
}

.att-empty {
    padding: 10px 2px;
    font-size: 13px;
    color: #64748b;
}

.desk-error {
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

/* ---------- SHARED ---------- */
.panel,
.kpi-card {
    background: var(--surface-card);
    border: 1px solid var(--border-color);
    border-radius: 4px;
    box-shadow:
        0 1px 2px rgba(15, 23, 42, 0.035),
        0 4px 10px rgba(15, 23, 42, 0.045);
    box-sizing: border-box;
}

.panel {
    padding: 16px 18px;
    min-width: 0;
}

.panel-heading {
    display: flex;
    align-items: center;
    gap: 10px;
    margin-bottom: 14px;
    font-size: 14px;
    font-weight: 500;
    color: #1e293b;
}

.panel-link {
    margin-left: auto;
    font-size: 12px;
    color: #2563eb;
    background: none;
    border: none;
    cursor: pointer;
}

.panel-link:hover {
    text-decoration: underline;
}

.panel-empty {
    display: flex;
    align-items: center;
    gap: 8px;
    padding: 18px 4px;
    font-size: 13px;
    color: #64748b;
}

.chip-icon {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
    width: 29px;
    height: 29px;
    color: #334155;
    background: #eff6ff;
    border: 1px solid #dbeafe;
    border-radius: 4px;
}

.chip-icon :deep(span),
.chip-icon :deep(svg) {
    width: 16px;
    height: 16px;
}

.chip-icon.danger {
    color: #b91c1c;
    background: #fef2f2;
    border-color: #fecaca;
}

/* ---------- KPI CARDS ---------- */
.kpi-grid {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 16px;
}

.kpi-card {
    min-height: 104px;
    padding: 16px 18px;
    display: flex;
    flex-direction: column;
    align-items: flex-start;
    text-align: left;
    cursor: pointer;
    font-family: inherit;
    transition:
        box-shadow 0.2s ease,
        transform 0.2s ease,
        border-color 0.2s ease;
}

.kpi-wrap {
    position: relative;
    min-width: 0;
}

.kpi-wrap.is-open {
    z-index: 40;
}

.kpi-wrap .kpi-card {
    width: 100%;
    height: 100%;
}

.kpi-pop {
    position: absolute;
    top: calc(100% + 6px);
    left: 0;
    z-index: 50;
    width: 340px;
    max-width: calc(100vw - 32px);
    padding: 14px 16px 12px;
    background: var(--surface-card, #ffffff);
    border: 1px solid #e5eaf0;
    border-radius: 6px;
    box-shadow:
        0 4px 10px rgba(15, 23, 42, 0.06),
        0 12px 28px rgba(15, 23, 42, 0.12);
    box-sizing: border-box;
    animation: pop-in 0.14s ease-out;
}

/* Hover bridge: the 6px gap must not close the popover */
.kpi-pop::before {
    content: "";
    position: absolute;
    top: -7px;
    left: 0;
    right: 0;
    height: 7px;
}

.kpi-pop.align-right {
    left: auto;
    right: 0;
}

@keyframes pop-in {
    from { opacity: 0; transform: translateY(-4px); }
    to { opacity: 1; transform: translateY(0); }
}

.pop-stats {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 8px;
}

.pop-stat {
    display: flex;
    flex-direction: column;
    gap: 2px;
    min-width: 0;
    padding: 8px 8px 7px;
    font-family: inherit;
    text-align: left;
    background: #f8fafc;
    border: 1px solid #eef2f6;
    border-radius: 4px;
}

.pop-stat.clickable {
    cursor: pointer;
}

.pop-stat.clickable:hover {
    border-color: #cbd5e1;
    background: #ffffff;
}

.pop-stat-value {
    font-size: 18px;
    font-weight: 700;
    line-height: 1.15;
    color: #1e293b;
    font-variant-numeric: tabular-nums;
}

.pop-stat.tone-danger .pop-stat-value { color: #b91c1c; }
.pop-stat.tone-warning .pop-stat-value { color: #b45309; }
.pop-stat.tone-success .pop-stat-value { color: #15803d; }

.pop-stat-label {
    font-size: 11px;
    color: #64748b;
    line-height: 1.25;
}

.pop-breakdown {
    margin-top: 12px;
}

.pop-title {
    margin-bottom: 4px;
    font-size: 11px;
    font-weight: 600;
    letter-spacing: 0.04em;
    text-transform: uppercase;
    color: #94a3b8;
}

.pop-bar-row,
.pop-list-row {
    display: grid;
    align-items: center;
    gap: 10px;
    width: 100%;
    padding: 5px 4px;
    font-family: inherit;
    font-size: 12px;
    text-align: left;
    background: none;
    border: none;
    border-radius: 4px;
    cursor: pointer;
}

.pop-bar-row {
    grid-template-columns: minmax(0, 1.2fr) minmax(0, 1fr) 32px;
}

.pop-list-row {
    grid-template-columns: minmax(0, 1fr) auto;
}

.pop-bar-row:hover,
.pop-list-row:hover {
    background: #f8fafc;
}

.pop-row-label {
    color: #334155;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
}

.pop-row-value {
    text-align: right;
    font-weight: 600;
    color: #1e293b;
    font-variant-numeric: tabular-nums;
}

.pop-bar-track {
    height: 6px;
    background: #f1f5f9;
    border-radius: 10px;
    overflow: hidden;
}

.pop-bar-fill {
    display: block;
    height: 100%;
    background: #3b82f6;
    border-radius: 10px;
}

.pop-hint {
    margin-top: 10px;
    padding-top: 8px;
    font-size: 11px;
    color: #94a3b8;
    border-top: 1px solid #f1f5f9;
}

.pop-message {
    font-size: 13px;
    color: #64748b;
}

.pop-loading {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 8px;
}

.pop-skeleton-stat {
    height: 52px;
    border-radius: 4px;
}

.pop-skeleton-line {
    grid-column: 1 / -1;
    height: 14px;
    border-radius: 4px;
}

.pop-skeleton-line.short {
    width: 60%;
}

.kpi-card:hover {
    border-color: #cbd5e1;
    transform: translateY(-1px);
}

.kpi-card:focus-visible,
.shortcut-tile:focus-visible,
.report-link:focus-visible {
    outline: 2px solid #3b82f6;
    outline-offset: 2px;
}

.kpi-heading {
    display: flex;
    align-items: center;
    gap: 11px;
}

.kpi-label {
    font-size: 14px;
    font-weight: 500;
    color: #1e293b;
}

.kpi-value {
    margin-top: 14px;
    font-size: 28px;
    line-height: 1.2;
    font-weight: 700;
    font-variant-numeric: tabular-nums;
    color: var(--text-color);
}

.tone-danger .chip-icon {
    color: #b91c1c;
    background: #fef2f2;
    border-color: #fecaca;
}

.tone-danger .kpi-value {
    color: #b91c1c;
}

.tone-warning .chip-icon {
    color: #b45309;
    background: #fffbeb;
    border-color: #fde68a;
}

.tone-success .chip-icon {
    color: #15803d;
    background: #f0fdf4;
    border-color: #bbf7d0;
}

.placeholder-block {
    margin-top: 34px;
}

.placeholder-panel {
    height: 210px;
    border-radius: 4px;
}

.placeholder-strip {
    height: 92px;
    border-radius: 4px;
}

.placeholder-table {
    height: 380px;
    border-radius: 4px;
}

.skeleton {
    cursor: default;
    background: linear-gradient(90deg, #f1f5f9 0%, #f8fafc 50%, #f1f5f9 100%);
    background-size: 200% 100%;
    animation: shimmer 1.2s infinite linear;
}

@keyframes shimmer {
    from { background-position: 200% 0; }
    to { background-position: -200% 0; }
}

/* ---------- OVERDUE STRIP ---------- */
.overdue-strip .panel-heading {
    margin-bottom: 12px;
}

.overdue-total {
    margin-left: auto;
    font-size: 13px;
    font-weight: 600;
    color: #b91c1c;
    font-variant-numeric: tabular-nums;
}

.panel-empty.compact {
    padding: 4px;
}

.stack-bar {
    display: flex;
    gap: 2px;
    height: 12px;
    border-radius: 6px;
    overflow: hidden;
    background: #f1f5f9;
}

.stack-segment {
    flex-basis: 0;
    min-width: 6px;
    padding: 0;
    border: none;
    cursor: pointer;
    transition: filter 0.15s ease;
}

.stack-segment:hover {
    filter: brightness(1.15);
}

.stack-legend {
    display: flex;
    flex-wrap: wrap;
    gap: 4px 18px;
    margin-top: 10px;
}

.legend-item {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 3px 2px;
    font-family: inherit;
    font-size: 13px;
    color: #475569;
    background: none;
    border: none;
    border-radius: 4px;
    cursor: pointer;
}

.legend-item strong {
    font-weight: 600;
    color: #1e293b;
    font-variant-numeric: tabular-nums;
}

.legend-item:hover .legend-label {
    color: #1e293b;
    text-decoration: underline;
}

.legend-dot {
    width: 9px;
    height: 9px;
    border-radius: 50%;
    flex-shrink: 0;
}

/* ---------- UPCOMING DEADLINES ---------- */
.deadlines-heading {
    flex-wrap: wrap;
    row-gap: 8px;
}

.deadlines-tools {
    display: flex;
    align-items: center;
    flex-wrap: wrap;
    gap: 10px;
    margin-left: auto;
}

.deadlines-tools .panel-link {
    margin-left: 0;
}

.kind-filter {
    display: inline-flex;
    gap: 2px;
    padding: 2px;
    background: #f1f5f9;
    border-radius: 6px;
}

.kind-option {
    padding: 3px 12px;
    font-family: inherit;
    font-size: 12px;
    color: #475569;
    background: none;
    border: none;
    border-radius: 4px;
    cursor: pointer;
}

.kind-option:hover {
    color: #1e293b;
}

.kind-option.active {
    color: #1e293b;
    font-weight: 500;
    background: var(--surface-card);
    box-shadow: 0 1px 2px rgba(15, 23, 42, 0.08);
}

.kind-count {
    margin-left: 4px;
    color: #94a3b8;
    font-variant-numeric: tabular-nums;
}

.kind-option.active .kind-count {
    color: #64748b;
}

.sort-control {
    display: inline-flex;
    align-items: stretch;
    height: 26px;
    border: 1px solid var(--border-color);
    border-radius: 6px;
    overflow: hidden;
    background: var(--surface-card);
}

.sort-order {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 28px;
    padding: 0;
    color: #475569;
    background: none;
    border: none;
    border-right: 1px solid var(--border-color);
    cursor: pointer;
}

.sort-order :deep(span) {
    width: 14px;
    height: 14px;
}

.sort-order:hover {
    background: #f8fafc;
    color: #2563eb;
}

.sort-select {
    padding: 0 8px;
    font-family: inherit;
    font-size: 12px;
    color: #334155;
    background: none;
    border: none;
    outline: none;
    cursor: pointer;
}

.sort-control:focus-within {
    border-color: #93c5fd;
    box-shadow: 0 0 0 2px rgba(59, 130, 246, 0.12);
}

/* Table: one grid template shared by the header and every row */
.deadline-head,
.deadline-row {
    display: grid;
    grid-template-columns:
        minmax(0, 2.4fr)
        minmax(0, 1.6fr)
        minmax(0, 1fr)
        minmax(170px, 1.1fr)
        minmax(120px, 0.9fr);
    align-items: center;
    gap: 16px;
    padding: 9px 8px;
}

.deadline-head {
    padding-top: 4px;
    padding-bottom: 8px;
    font-size: 11px;
    font-weight: 600;
    letter-spacing: 0.04em;
    text-transform: uppercase;
    color: #94a3b8;
    border-bottom: 1px solid #eef2f6;
}

.deadline-row {
    width: 100%;
    font-family: inherit;
    font-size: 13px;
    text-align: left;
    background: none;
    border: none;
    border-bottom: 1px solid #f1f5f9;
    border-radius: 0;
    cursor: pointer;
}

.deadline-row:last-child {
    border-bottom: none;
}

.deadline-row:hover {
    background: #f8fafc;
}

.deadline-table.is-loading {
    opacity: 0.55;
    transition: opacity 0.15s ease;
}

.deadline-project {
    display: flex;
    align-items: center;
    flex-wrap: wrap;
    gap: 2px 6px;
    min-width: 0;
}

.deadline-name {
    min-width: 0;
    font-weight: 500;
    color: #1e293b;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
}

.kind-badge {
    flex-shrink: 0;
    padding: 1px 7px;
    font-size: 11px;
    font-weight: 500;
    color: #6d28d9;
    background: #f5f3ff;
    border: 1px solid #ddd6fe;
    border-radius: 10px;
}

.deadline-meta-mobile {
    display: none;
    flex-basis: 100%;
    font-size: 12px;
    color: #64748b;
}

.cell-muted {
    color: #475569;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
}

.deadline-due {
    display: flex;
    align-items: center;
    gap: 8px;
}

.due-date {
    width: 48px;
    color: #475569;
    font-variant-numeric: tabular-nums;
}

.deadline-progress {
    display: flex;
    align-items: center;
    gap: 8px;
}

.progress-track {
    flex: 1;
    height: 6px;
    background: #eef0f3;
    border-radius: 10px;
    overflow: hidden;
}

.progress-fill {
    display: block;
    height: 100%;
    background: #3b82f6;
    border-radius: 10px;
}

.progress-fill.is-done {
    background: #16a34a;
}

.progress-value {
    width: 34px;
    text-align: right;
    font-size: 12px;
    color: #475569;
    font-variant-numeric: tabular-nums;
}

/* ---------- SHORTCUTS ---------- */
.shortcut-grid {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 10px;
}

.shortcut-tile {
    position: relative;
    display: flex;
    align-items: center;
    gap: 11px;
    min-width: 0;
    padding: 11px 12px;
    border: 1px solid #eef2f6;
    border-radius: 4px;
    cursor: pointer;
    transition:
        background 0.15s ease,
        border-color 0.15s ease;
}

.shortcut-tile:hover {
    background: #f8fafc;
    border-color: #dbe3ec;
}

.shortcut-text {
    display: flex;
    flex-direction: column;
    min-width: 0;
}

.shortcut-label {
    font-size: 13px;
    font-weight: 500;
    color: #1e293b;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
}

.shortcut-meta {
    font-size: 12px;
    color: #64748b;
}

.section-title {
    display: flex;
    flex-direction: column;
    min-width: 0;
}

.section-description {
    font-size: 12px;
    font-weight: 400;
    color: #64748b;
}

.meta-part {
    padding: 0;
    font: inherit;
    color: inherit;
    background: none;
    border: none;
    cursor: pointer;
}

.meta-part:hover {
    color: #2563eb;
}

.meta-part:hover strong {
    color: #2563eb;
}

.meta-sep {
    margin: 0 5px;
    color: #cbd5e1;
}

.shortcut-meta strong {
    font-weight: 600;
    color: #334155;
    font-variant-numeric: tabular-nums;
}

.tile-add {
    margin-left: auto;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
    width: 24px;
    height: 24px;
    padding: 0;
    color: #475569;
    background: transparent;
    border: 1px solid transparent;
    border-radius: 4px;
    cursor: pointer;
    opacity: 0;
    transition: opacity 0.15s ease;
}

.tile-add :deep(span),
.tile-add :deep(svg) {
    width: 14px;
    height: 14px;
}

.shortcut-tile:hover .tile-add,
.tile-add:focus-visible {
    opacity: 1;
}

.tile-add:hover {
    background: #eff6ff;
    border-color: #dbeafe;
    color: #2563eb;
}

/* ---------- REPORTS ---------- */
.report-grid {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 6px 14px;
}

.report-link {
    display: flex;
    align-items: center;
    gap: 8px;
    min-width: 0;
    padding: 7px 6px;
    font-family: inherit;
    font-size: 13px;
    color: #334155;
    background: none;
    border: none;
    border-radius: 4px;
    cursor: pointer;
    text-align: left;
}

.report-link span:last-child {
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
}

.report-link :deep(span:first-child) {
    flex-shrink: 0;
    width: 15px;
    height: 15px;
    color: #64748b;
}

.report-link:hover {
    background: #f8fafc;
    color: #2563eb;
}

/* ---------- RESPONSIVE ---------- */
@media (max-width: 1100px) {
    .attention-grid,
    .kpi-grid,
    .shortcut-grid {
        grid-template-columns: repeat(2, minmax(0, 1fr));
    }

    .report-grid {
        grid-template-columns: repeat(2, minmax(0, 1fr));
    }
}

@media (max-width: 760px) {
    /* Table collapses: customer/category move under the project name */
    .col-customer,
    .col-category {
        display: none;
    }

    .deadline-head,
    .deadline-row {
        grid-template-columns: minmax(0, 1fr) auto minmax(90px, 0.6fr);
        gap: 10px;
    }

    .deadline-meta-mobile {
        display: block;
    }

    .due-date {
        display: none;
    }

    .scope-select {
        flex: 1 1 140px;
        width: auto;
    }

    .attention-grid,
    .report-grid {
        grid-template-columns: minmax(0, 1fr);
    }

    .search-box input {
        width: 100%;
    }

    .desk-actions,
    .search-box {
        width: 100%;
    }
}

@media (max-width: 520px) {
    .kpi-grid,
    .shortcut-grid {
        grid-template-columns: minmax(0, 1fr);
    }
}
</style>