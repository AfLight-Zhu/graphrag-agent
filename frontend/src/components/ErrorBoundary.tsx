import { Component, type ErrorInfo, type ReactNode } from 'react'
import { Button } from '../components/ui/Button'

interface Props {
  children: ReactNode
}

interface State {
  hasError: boolean
}

export class ErrorBoundary extends Component<Props, State> {
  state: State = { hasError: false }

  static getDerivedStateFromError(): State {
    return { hasError: true }
  }

  componentDidCatch(error: Error, info: ErrorInfo) {
    console.error('ErrorBoundary:', error, info)
  }

  render() {
    if (this.state.hasError) {
      return (
        <div className="flex min-h-screen flex-col items-center justify-center gap-4 bg-base p-8">
          <h1 className="text-xl font-semibold text-primary">页面渲染出错</h1>
          <p className="text-sm text-secondary">请刷新页面或返回文档库重试</p>
          <Button onClick={() => { this.setState({ hasError: false }); window.location.href = '/documents' }}>
            返回文档库
          </Button>
        </div>
      )
    }
    return this.props.children
  }
}
