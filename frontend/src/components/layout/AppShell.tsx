import { Outlet } from 'react-router-dom'
import { TopBar } from './TopBar'
import { Sidebar } from './Sidebar'
import { ToastContainer } from './ToastContainer'

interface AppShellProps {
  showSidebar?: boolean
}

export function AppShell({ showSidebar = true }: AppShellProps) {
  return (
    <div className="flex h-screen flex-col overflow-hidden bg-base">
      <TopBar />
      <ToastContainer />
      <div className="flex min-h-0 flex-1 overflow-hidden">
        {showSidebar && <Sidebar />}
        <main className="min-h-0 flex-1 overflow-hidden">
          <Outlet />
        </main>
      </div>
    </div>
  )
}
