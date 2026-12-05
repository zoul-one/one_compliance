<template>
    <div class="attention-panel" :class="`tone-${tone}`">
        <div class="attention-heading">
            <span class="attention-icon">
                <Icon :name="icon" />
            </span>
            <span class="attention-title">
                <span>{{ title }}</span>
                <span v-if="subtitle" class="attention-subtitle">{{ subtitle }}</span>
            </span>
            <span class="attention-count" :class="{ 'is-clear': !count }">
                {{ count ? count.toLocaleString() : 'Clear' }}
            </span>
        </div>

        <div class="attention-body">
            <div v-if="!count" class="attention-empty">
                <Icon name="lucide-circle-check-big" />
                {{ emptyText }}
            </div>
            <slot v-else />
        </div>

        <button
            v-if="count && viewAllLabel"
            type="button"
            class="attention-view-all"
            @click="$emit('view-all')"
        >
            {{ viewAllLabel }}
            <Icon name="lucide-arrow-right" />
        </button>
    </div>
</template>

<script setup>
import { Icon } from 'frappe-ui'

defineProps({
    title: { type: String, required: true },
    subtitle: { type: String, default: '' },
    icon: { type: String, required: true },
    count: { type: Number, default: 0 },
    // neutral | warning | danger
    tone: { type: String, default: 'neutral' },
    emptyText: { type: String, default: 'Nothing needs attention.' },
    viewAllLabel: { type: String, default: 'View all' },
})

defineEmits(['view-all'])
</script>

<style scoped>
.attention-panel {
    display: flex;
    flex-direction: column;
    min-width: 0;
    padding: 14px 16px;
    background: var(--surface-card);
    border: 1px solid var(--border-color);
    border-radius: 4px;
    box-shadow:
        0 1px 2px rgba(15, 23, 42, 0.035),
        0 4px 10px rgba(15, 23, 42, 0.045);
    box-sizing: border-box;
}

.attention-heading {
    display: flex;
    align-items: flex-start;
    gap: 10px;
    margin-bottom: 10px;
}

.attention-icon {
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

.attention-icon :deep(span) {
    width: 16px;
    height: 16px;
}

.tone-warning .attention-icon {
    color: #b45309;
    background: #fffbeb;
    border-color: #fde68a;
}

.tone-danger .attention-icon {
    color: #b91c1c;
    background: #fef2f2;
    border-color: #fecaca;
}

.attention-title {
    display: flex;
    flex-direction: column;
    min-width: 0;
    font-size: 14px;
    font-weight: 500;
    color: #1e293b;
}

.attention-subtitle {
    font-size: 12px;
    font-weight: 400;
    color: #64748b;
}

.attention-count {
    margin-left: auto;
    flex-shrink: 0;
    font-size: 22px;
    font-weight: 700;
    line-height: 1.1;
    color: #1e293b;
    font-variant-numeric: tabular-nums;
}

.tone-warning .attention-count {
    color: #b45309;
}

.tone-danger .attention-count {
    color: #b91c1c;
}

.attention-count.is-clear {
    margin-top: 4px;
    font-size: 12px;
    font-weight: 500;
    color: #15803d;
}

.attention-body {
    flex: 1;
    min-width: 0;
}

.attention-empty {
    display: flex;
    align-items: center;
    gap: 8px;
    padding: 10px 2px;
    font-size: 13px;
    color: #64748b;
}

.attention-empty :deep(span) {
    width: 15px;
    height: 15px;
    color: #16a34a;
}

.attention-view-all {
    display: inline-flex;
    align-items: center;
    gap: 4px;
    align-self: flex-start;
    margin-top: 10px;
    padding: 0;
    font-family: inherit;
    font-size: 12px;
    color: #2563eb;
    background: none;
    border: none;
    cursor: pointer;
}

.attention-view-all :deep(span) {
    width: 12px;
    height: 12px;
}

.attention-view-all:hover {
    text-decoration: underline;
}
</style>
