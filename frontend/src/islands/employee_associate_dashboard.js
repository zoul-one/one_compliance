import { mountVueIsland } from "@framework/ui/island";
import EmployeeAssociateDashboard from "../pages/EmployeeAssociateDashboard.vue";

export const mount = (el, context) =>
    mountVueIsland(el, {
        ...context,
        component: EmployeeAssociateDashboard
    });