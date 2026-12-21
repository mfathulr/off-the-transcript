import { lazy, Suspense } from 'react'
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { Layout } from '@/components/Layout'
import { LanguageProvider, useLanguage } from '@/context/LanguageContext'
import { ThemeProvider } from '@/context/ThemeContext'
import { StudyPage } from '@/pages/StudyPage'

const ExplorerPage = lazy(() =>
  import('@/pages/ExplorerPage').then((m) => ({ default: m.ExplorerPage })),
)
const ObservatoryPage = lazy(() =>
  import('@/pages/ObservatoryPage').then((m) => ({ default: m.ObservatoryPage })),
)
const BehaviorExamplesPage = lazy(() =>
  import('@/pages/ScreeningLabPage').then((m) => ({ default: m.ScreeningLabPage })),
)

function RouteLoadingFallback() {
  const { t } = useLanguage()
  return (
    <div
      role="status"
      aria-live="polite"
      className="py-12 text-[14px] text-[var(--text-muted)]"
    >
      {t('Loading view...', 'Memuat halaman...')}
    </div>
  )
}

export function App() {
  return (
    <ThemeProvider>
      <LanguageProvider>
        <BrowserRouter>
          <Layout>
            <Suspense fallback={<RouteLoadingFallback />}>
              <Routes>
                <Route path="/" element={<StudyPage />} />
                <Route path="/observatory" element={<ObservatoryPage />} />
                <Route path="/explorer" element={<ExplorerPage />} />
                <Route path="/lab" element={<BehaviorExamplesPage />} />

                <Route path="/screening" element={<Navigate to="/lab" replace />} />
                <Route path="/playground" element={<Navigate to="/lab" replace />} />
                <Route path="/explore" element={<Navigate to="/explorer" replace />} />
                <Route path="/findings" element={<Navigate to="/" replace />} />
                <Route path="/between-the-lines" element={<Navigate to="/" replace />} />
                <Route path="/responsible-ai" element={<Navigate to="/observatory?tab=limitations" replace />} />
                <Route path="/methodology" element={<Navigate to="/observatory?tab=limitations" replace />} />
                <Route path="/under-the-hood" element={<Navigate to="/observatory?tab=limitations" replace />} />
                <Route path="*" element={<Navigate to="/" replace />} />
              </Routes>
            </Suspense>
          </Layout>
        </BrowserRouter>
      </LanguageProvider>
    </ThemeProvider>
  )
}

export default App
