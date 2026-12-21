import { lazy, Suspense } from 'react'
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { Layout } from '@/components/Layout'
import { ApiStatusProvider } from '@/context/ApiStatusContext'
import { LanguageProvider, useLanguage } from '@/context/LanguageContext'
import { ThemeProvider } from '@/context/ThemeContext'
import { StudyPage } from '@/pages/StudyPage'

const CohortsPage = lazy(() =>
  import('@/pages/ExplorerPage').then((m) => ({ default: m.ExplorerPage })),
)
const ModelInsightsPage = lazy(() =>
  import('@/pages/ObservatoryPage').then((m) => ({ default: m.ObservatoryPage })),
)
const BehaviorExplorerPage = lazy(() =>
  import('@/pages/ScreeningLabPage').then((m) => ({ default: m.ScreeningLabPage })),
)

function RouteLoadingFallback() {
  const { t } = useLanguage()
  return (
    <div
      role="status"
      aria-live="polite"
      className="px-4 py-12 text-[14px] text-[var(--text-muted)] md:px-6 lg:px-8"
    >
      {t('Loading view...', 'Memuat halaman...')}
    </div>
  )
}

export function App() {
  return (
    <ThemeProvider>
      <LanguageProvider>
        <ApiStatusProvider>
          <BrowserRouter>
            <Layout>
              <Suspense fallback={<RouteLoadingFallback />}>
                <Routes>
                  <Route path="/" element={<StudyPage />} />
                  <Route path="/model" element={<ModelInsightsPage />} />
                  <Route path="/cohorts" element={<CohortsPage />} />
                  <Route path="/behavior" element={<BehaviorExplorerPage />} />

                  {/* Seamless redirects from previous routes */}
                  <Route path="/observatory" element={<Navigate to="/model" replace />} />
                  <Route path="/explorer" element={<Navigate to="/cohorts" replace />} />
                  <Route path="/explore" element={<Navigate to="/cohorts" replace />} />
                  <Route path="/lab" element={<Navigate to="/behavior" replace />} />
                  <Route path="/screening" element={<Navigate to="/behavior" replace />} />
                  <Route path="/playground" element={<Navigate to="/behavior" replace />} />
                  <Route path="/findings" element={<Navigate to="/" replace />} />
                  <Route path="/between-the-lines" element={<Navigate to="/" replace />} />
                  <Route path="/responsible-ai" element={<Navigate to="/model?tab=governance" replace />} />
                  <Route path="/methodology" element={<Navigate to="/model?tab=governance" replace />} />
                  <Route path="*" element={<Navigate to="/" replace />} />
                </Routes>
              </Suspense>
            </Layout>
          </BrowserRouter>
        </ApiStatusProvider>
      </LanguageProvider>
    </ThemeProvider>
  )
}

export default App
