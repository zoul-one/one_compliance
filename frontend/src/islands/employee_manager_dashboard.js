
import { mountVueIsland } from "@framework/ui/island";
import EmployeeManagerDashboard from "../pages/EmployeeManagerDashboard.vue";

export const mount = (el, context) =>
    mountVueIsland(el, {
        ...context,
        component: EmployeeManagerDashboard
    });
