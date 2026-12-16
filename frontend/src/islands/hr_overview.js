import { mountVueIsland } from "@framework/ui/island";
import HrOverviewDashboard from "../pages/HrOverviewDashboard.vue";

export const mount = (el, context) =>
    mountVueIsland(el, {
        ...context,
        component: HrOverviewDashboard
    });
