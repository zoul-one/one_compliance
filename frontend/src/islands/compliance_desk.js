import { mountVueIsland } from "@framework/ui/island";
import ComplianceDeskDashboard from "../pages/ComplianceDeskDashboard.vue";

export const mount = (el, context) =>
    mountVueIsland(el, {
        ...context,
        component: ComplianceDeskDashboard
    });
