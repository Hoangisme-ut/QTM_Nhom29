# Frontend wireframe

## Khởi tạo mới bằng Vite

Repository hiện tại đã có frontend React + TypeScript + Vite và Tailwind CSS v4. Nếu cần dựng một frontend độc lập mới, dùng:

```bash
npm create vite@latest ransomshield-frontend -- --template react-ts
cd ransomshield-frontend
npm install
npm install tailwindcss @tailwindcss/vite lucide-react
npm run dev
```

Ở Tailwind v4, plugin Vite và `@import "tailwindcss"` là cấu hình chính. File `frontend/tailwind.config.js` khai báo `darkMode: "class"` để tương thích với cấu hình yêu cầu; CSS nạp cấu hình bằng `@config`. Ứng dụng dùng class `dark` trên root và theme provider hiện tại khởi động với dark mode.

## Cấu hình/build của repository này

Chạy `pnpm install` từ thư mục gốc repository rồi `pnpm --dir frontend build` (hoặc dùng Bun nếu đã cài). Component dashboard là `frontend/src/components/RansomShield/OverviewDashboard.tsx`, route trang chủ là `frontend/src/routes/_layout/index.tsx`; layout xác thực có sẵn ở `frontend/src/routes/_layout.tsx`, sidebar theo shadcn ở `frontend/src/components/Sidebar/AppSidebar.tsx`. Đây là điểm tích hợp phù hợp với TanStack Router đang dùng thay cho việc thay entrypoint `main.tsx` của ứng dụng full-stack.

## Mẫu layout tối giản cho dự án Vite thuần

Trong một dự án Vite độc lập, có thể dùng `App.tsx` và `Sidebar.tsx` như dưới đây. Bản ứng dụng trong repository tiếp tục dùng layout/router đã có.

```tsx
// src/Sidebar.tsx
const pages = [
  "Overview Dashboard", "Network Topology", "Simulation Center",
  "Incident Management", "Backup & Recovery", "Experiment Analytics",
  "Device Management", "Security Policies", "Event Logs", "User Management", "Settings",
]

export function Sidebar() {
  return (
    <aside className="min-h-screen w-64 border-r border-slate-800 bg-slate-950 p-5 text-slate-100">
      <div className="mb-8 text-lg font-semibold text-cyan-300">RansomShield <span className="text-xs">LAB</span></div>
      <nav className="space-y-1" aria-label="Điều hướng chính">
        {pages.map((page, index) => <a key={page} href={index === 0 ? "#overview" : `#page-${index}`} className={`block rounded-lg px-3 py-2 text-sm ${index === 0 ? "bg-cyan-400/10 text-cyan-300" : "text-slate-400 hover:bg-slate-800 hover:text-white"}`}>{page}</a>)}
      </nav>
    </aside>
  )
}
```

```tsx
// src/App.tsx
import { Sidebar } from "./Sidebar"
import { OverviewDashboard } from "./components/OverviewDashboard"

export default function App() {
  return (
    <div className="dark min-h-screen bg-slate-950 text-slate-100 md:flex">
      <Sidebar />
      <main id="overview" className="min-w-0 flex-1 p-6 md:p-10">
        <OverviewDashboard />
      </main>
    </div>
  )
}
```

`OverviewDashboard.tsx` trong repository cung cấp các thẻ chỉ số và mẫu trạng thái dịch vụ/phiên. Giá trị hiện tại là số liệu wireframe, cần nối API trước khi dùng như dữ liệu vận hành.
