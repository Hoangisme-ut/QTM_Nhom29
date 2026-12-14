import {
  Bell,
  ChartNoAxesCombined,
  FileClock,
  HardDrive,
  LayoutDashboard,
  Network,
  Play,
  Settings,
  Shield,
  Users,
  Workflow,
} from "lucide-react"

import { SidebarAppearance } from "@/components/Common/Appearance"
import { Logo } from "@/components/Common/Logo"
import {
  Sidebar,
  SidebarContent,
  SidebarFooter,
  SidebarHeader,
} from "@/components/ui/sidebar"
import useAuth from "@/hooks/useAuth"
import { type Item, Main } from "./Main"
import { User } from "./User"

const baseItems: Item[] = [
  { icon: LayoutDashboard, title: "Overview Dashboard", path: "/" },
  { icon: Network, title: "Network Topology", path: "/#network-topology" },
  { icon: Play, title: "Simulation Center", path: "/#simulation-center" },
  { icon: Shield, title: "Incident Management", path: "/#incident-management" },
  { icon: HardDrive, title: "Backup & Recovery", path: "/#backup-recovery" },
  { icon: ChartNoAxesCombined, title: "Experiment Analytics", path: "/#experiment-analytics" },
  { icon: Workflow, title: "Device Management", path: "/#device-management" },
  { icon: Bell, title: "Security Policies", path: "/#security-policies" },
  { icon: FileClock, title: "Event Logs", path: "/#event-logs" },
  { icon: Users, title: "User Management", path: "/#user-management" },
  { icon: Settings, title: "Settings", path: "/#settings" },
]

export function AppSidebar() {
  const { user: currentUser } = useAuth()

  return (
    <Sidebar collapsible="icon">
      <SidebarHeader className="px-4 py-6 group-data-[collapsible=icon]:px-0 group-data-[collapsible=icon]:items-center">
        <Logo variant="responsive" />
      </SidebarHeader>
      <SidebarContent>
        <Main items={baseItems} />
      </SidebarContent>
      <SidebarFooter>
        <SidebarAppearance />
        <User user={currentUser} />
      </SidebarFooter>
    </Sidebar>
  )
}

export default AppSidebar
