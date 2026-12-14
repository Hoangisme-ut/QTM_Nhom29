import { Activity, Clock3, Monitor, ShieldAlert } from "lucide-react"

const metrics = [
  { label: "Mức độ đe dọa", value: "Thấp", detail: "Không có sự cố nghiêm trọng", icon: ShieldAlert, color: "text-emerald-400" },
  { label: "Thiết bị giám sát", value: "12", detail: "10 trực tuyến · 2 ngoại tuyến", icon: Monitor, color: "text-cyan-400" },
  { label: "Thời gian phát hiện", value: "1.8 giây", detail: "Trung bình trong phiên lab", icon: Clock3, color: "text-violet-400" },
]

export function OverviewDashboard() {
  return (
    <div className="space-y-8" id="overview-dashboard">
      <header className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="mb-2 flex items-center gap-2 text-sm font-medium text-cyan-400"><Activity size={16} /> SOC OVERVIEW</p>
          <h1 className="text-3xl font-semibold tracking-tight">Overview Dashboard</h1>
          <p className="mt-2 text-sm text-muted-foreground">Tổng quan trạng thái phòng thủ trong môi trường mô phỏng.</p>
        </div>
        <span className="rounded-full border border-emerald-500/20 bg-emerald-500/10 px-3 py-1.5 text-xs font-medium text-emerald-300">LAB · SAFE MODE</span>
      </header>
      <section aria-label="Chỉ số tổng quan" className="grid gap-4 md:grid-cols-3">
        {metrics.map(({ label, value, detail, icon: Icon, color }) => (
          <article key={label} className="rounded-xl border border-border/70 bg-card p-5 shadow-sm">
            <div className="flex items-center justify-between">
              <p className="text-sm text-muted-foreground">{label}</p><Icon size={18} className={color} />
            </div>
            <p className="mt-5 text-3xl font-semibold tracking-tight">{value}</p>
            <p className="mt-2 text-xs text-muted-foreground">{detail}</p>
          </article>
        ))}
      </section>
      <section className="grid gap-4 lg:grid-cols-5">
        <article className="rounded-xl border border-border/70 bg-card p-5 lg:col-span-3">
          <h2 className="font-medium">Trạng thái hệ thống</h2>
          <p className="mt-1 text-sm text-muted-foreground">Các thành phần lab và luồng sự kiện.</p>
          <div className="mt-6 grid grid-cols-2 gap-3 sm:grid-cols-4">
            {["Event Collector", "Detection Engine", "WebSocket", "Backup Lab"].map((service) => <div key={service} className="rounded-lg bg-muted/50 p-3"><span className="mb-2 block size-2 rounded-full bg-emerald-400" /><p className="text-xs">{service}</p><p className="mt-1 text-[11px] text-muted-foreground">Đang hoạt động</p></div>)}
          </div>
        </article>
        <article className="rounded-xl border border-border/70 bg-card p-5 lg:col-span-2">
          <h2 className="font-medium">Phiên mô phỏng gần đây</h2>
          <p className="mt-1 text-sm text-muted-foreground">Dữ liệu wireframe minh họa</p>
          <div className="mt-5 space-y-4 text-sm">
            <div className="flex justify-between gap-3"><span>SC01 · Hoạt động bình thường</span><span className="text-emerald-400">Hoàn tất</span></div>
            <div className="flex justify-between gap-3"><span>SC04 · Canary file</span><span className="text-amber-400">Đã cảnh báo</span></div>
            <div className="flex justify-between gap-3"><span>SC03 · Thay đổi file ảo</span><span className="text-muted-foreground">Chưa chạy</span></div>
          </div>
        </article>
      </section>
    </div>
  )
}
