import path from "node:path";
import { fileURLToPath } from "node:url";
import { buildIslands } from "@framework/ui/vite/island";

const root = path.dirname(fileURLToPath(import.meta.url));

await buildIslands({
    app: "one_compliance",
    root,
    entries: {
        "one_compliance.employee_dashboard":
            "src/islands/employee_executive_dashboard.js",

        "one_compliance.employee_associate_dashboard":
            "src/islands/employee_associate_dashboard.js",

        "one_compliance.manager_dashboard":
            "src/islands/employee_manager_dashboard.js",

        "one_compliance.compliance_desk":
            "src/islands/compliance_desk.js",

        "one_compliance.hr_overview":
            "src/islands/hr_overview.js"
    },
    production: process.argv.includes("--production"),
    watch: process.argv.includes("--watch")
});