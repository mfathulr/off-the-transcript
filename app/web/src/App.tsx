import { lazy, Suspense } from 'react'
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { Layout } from '@/components/Layout'
import { EngineProvider } from '@/context/EngineContext'
import { LanguageProvider, useLanguage } from '@/context/LanguageContext'
import { ThemeProvider } from '@/context/ThemeContext'
import { StudyPage } from '@/pages/StudyPage'

const ExplorerPage = lazy(() =>
  import('@/pages/ExplorerPage').then((m) => ({ default: m.ExplorerPage })),
)
const ObservatoryPage = lazy(() =>
  import('@/pages/ObservatoryPage').then((m) => ({ default: m.ObservatoryPage })),
)
const ScreeningLabPage = lazy(() =>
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
          <EngineProvider>
            <Layout>
              <Suspense fallback={<RouteLoadingFallback />}>
                <Routes>
                  <Route path="/" element={<StudyPage />} />
                  <Route path="/lab" element={<ScreeningLabPage />} />
                  <Route path="/explorer" element={<ExplorerPage />} />
                  <Route path="/observatory" element={<ObservatoryPage />} />

                  {/* Seamless redirects from legacy NiceGUI routes */}
                  <Route path="/screening" element={<Navigate to="/lab" replace />} />
                  <Route path="/playground" element={<Navigate to="/lab" replace />} />
                  <Route path="/explore" element={<Navigate to="/explorer" replace />} />
                  <Route path="/findings" element={<Navigate to="/" replace />} />
                  <Route path="/between-the-lines" element={<Navigate to="/" replace />} />
                  <Route path="/responsible-ai" element={<Navigate to="/observatory?tab=responsible-ai" replace />} />
                  <Route path="/methodology" element={<Navigate to="/observatory?tab=architecture" replace />} />
                  <Route path="/under-the-hood" element={<Navigate to="/observatory?tab=architecture" replace />} />
                  <Route path="*" element={<Navigate to="/" replace />} />
                </Routes>
              </Suspense>
            </Layout>
          </EngineProvider>
        </BrowserRouter>
      </LanguageProvider>
    </ThemeProvider>
  )
}

export default App
