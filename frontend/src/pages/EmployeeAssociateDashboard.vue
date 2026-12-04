<template>
    <div class="employee-dashboard">
        <!-- Employee toolbar -->
        <EmployeeToolbar
            @open-notifications="openActivityPopup('notifications')"
            @open-todo="openActivityPopup('todo')"
        />

        <ProjectStatusCards />

        <!-- Bottom workspace: Projects and Project Tasks only -->
        <div class="dashboard-workspace">
            <ProjectWorkspace />
        </div>

        <!-- Shared Notifications / To-Do popup -->
        <div
            v-if="showActivityPopup"
            class="activity-popup-backdrop"
            @click.self="closeActivityPopup"
        >
            <section
                class="activity-popup"
                role="dialog"
                aria-modal="true"
                :aria-label="activeActivityTab === 'notifications' ? 'Notifications' : 'My To-Do'"
            >
                <button
                    type="button"
                    class="activity-popup-close"
                    aria-label="Close"
                    title="Close"
                    @click="closeActivityPopup"
                >
                    ×
                </button>

                <NotificationsTodo :initial-tab="activeActivityTab" />
            </section>
        </div>
    </div>
</template>

<script setup>
import { ref } from 'vue'
import EmployeeToolbar from '../components/EmployeeToolbar.vue'
import ProjectStatusCards from '../components/associate/ProjectStatusCards.vue'
import ProjectWorkspace from '../components/associate/ProjectWorkspace.vue'
import NotificationsTodo from '../components/NotificationsTodo.vue'

const showActivityPopup = ref(false)
const activeActivityTab = ref('notifications')

function openActivityPopup(tab) {
    activeActivityTab.value = tab
    showActivityPopup.value = true
}

function closeActivityPopup() {
    showActivityPopup.value = false
}
</script>

<style scoped>
.employee-dashboard {
    width: 100%;
    min-height: 100%;
    margin: 0;
    padding: 0;
    box-sizing: border-box;
}

/* Employee Toolbar spacing */
.employee-dashboard > :first-child {
    margin-bottom: 30px;
}

/* Align sections consistently */
.employee-dashboard > :not(:first-child):not(.activity-popup-backdrop) {
    margin-left: 16px;
    width: calc(100% - 32px);
    box-sizing: border-box;
}

/* Projects and Project Tasks share the full available width. */
.dashboard-workspace {
    position: relative;
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 16px;
    padding-bottom: 20px;
    align-items: stretch;
    min-width: 0;
}

/* Expose the two panels inside ProjectWorkspace to this grid. */
.dashboard-workspace :deep(.workspace-grid) {
    display: contents;
}

.dashboard-workspace :deep(.workspace-panel) {
    width: 100%;
    min-width: 0;
    box-sizing: border-box;
}

/* Tablet */
@media (max-width: 900px) {
    .dashboard-workspace {
        grid-template-columns: minmax(0, 1fr);
    }
}

/* Mobile */
@media (max-width: 650px) {
    .dashboard-workspace {
        grid-template-columns: minmax(0, 1fr);
    }
}

/* Shared Notifications / To-Do popup.
   Kept inside this component tree so scoped styles apply consistently. */
.activity-popup-backdrop {
    position: fixed;
    inset: 0;
    z-index: 99999;
    display: flex;
    align-items: center;
    justify-content: center;
    width: 100vw;
    height: 100vh;
    padding: 24px;
    box-sizing: border-box;
    background: rgba(15, 23, 42, 0.58);
    backdrop-filter: blur(4px);
}

.activity-popup {
    position: relative;
    display: flex;
    flex-direction: column;
    width: min(760px, calc(100vw - 48px));
    max-width: 760px;
    max-height: calc(100vh - 48px);
    min-height: 0;
    margin: auto;
    overflow: hidden;
    border: 1px solid var(--border-color, #e5e7eb);
    border-radius: 8px;
    background: var(--surface-card, #ffffff);
    box-shadow: 0 18px 50px rgba(0, 0, 0, 0.25);
    box-sizing: border-box;
}

.activity-popup :deep(.activity-panel) {
    display: flex;
    flex-direction: column;
    width: 100%;
    height: min(70vh, 620px);
    max-height: calc(100vh - 48px);
    min-height: 0;
    margin: 0;
    overflow: hidden;
    border: 0;
    border-radius: 8px;
    box-shadow: none;
}

.activity-popup :deep(.activity-header) {
    flex: 0 0 auto;
    padding-right: 52px;
}

.activity-popup :deep(.activity-list) {
    flex: 1 1 auto;
    min-height: 0;
    overflow-y: auto;
    overflow-x: hidden;
}

.activity-popup-close {
    position: absolute;
    top: 12px;
    right: 12px;
    z-index: 30;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 30px;
    height: 30px;
    padding: 0;
    border: 0;
    border-radius: 5px;
    background: #f1f5f9;
    color: #475569;
    font-size: 22px;
    line-height: 1;
    cursor: pointer;
}

.activity-popup-close:hover {
    background: #e2e8f0;
    color: #1e293b;
}

@media (max-width: 650px) {
    .activity-popup-backdrop {
        padding: 12px;
    }

    .activity-popup {
        width: calc(100vw - 24px);
        max-height: calc(100vh - 24px);
    }

    .activity-popup :deep(.activity-panel) {
        height: calc(100vh - 24px);
        max-height: calc(100vh - 24px);
    }
}
</style>