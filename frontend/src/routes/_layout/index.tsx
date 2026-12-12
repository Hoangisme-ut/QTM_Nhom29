import { createFileRoute } from "@tanstack/react-router"

import { OverviewDashboard } from "@/components/RansomShield/OverviewDashboard"

export const Route = createFileRoute("/_layout/")({
  component: Dashboard,
  head: () => ({
    meta: [
      {
        title: "Dashboard - FastAPI Template",
      },
    ],
  }),
})

function Dashboard() { return <OverviewDashboard /> }
