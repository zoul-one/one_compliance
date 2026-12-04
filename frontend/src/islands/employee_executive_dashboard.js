
import { mountVueIsland } from "@framework/ui/island";
import EmployeeExecutiveDashboard from "../pages/EmployeeExecutiveDashboard.vue";

export const mount = (el, context) =>
    mountVueIsland(el, {
        ...context,
        component: EmployeeExecutiveDashboard
    });
