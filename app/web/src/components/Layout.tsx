import { useEffect, useRef, useState, type ReactNode } from 'react'
import { Link, NavLink, useLocation } from 'react-router-dom'
import { ArrowUpRight, Menu, Moon, RefreshCw, Sun, X } from 'lucide-react'
import { useApiStatus } from '@/context/ApiStatusContext'
import { useLanguage } from '@/context/LanguageContext'
import { useTheme } from '@/context/ThemeContext'
import { PORTFOLIO_URL, REPO_URL } from '@/lib/api'

export function Layout({ children }: { children: ReactNode }) {
  const [mobileOpen, setMobileOpen] = useState(false)
  const mobileMenuBtnRef = useRef<HTMLButtonElement | null>(null)
  const { theme, toggleTheme } = useTheme()
  const { lang, setLang, t } = useLanguage()
  const { state: apiState, elapsedSec, wakeApi, checkNow } = useApiStatus()
  const location = useLocation()

  const navItems = [
    { to: '/', label: t('Overview', 'Ringkasan'), end: true },
    { to: '/model', label: t('Model Insights', 'Analisis Model'), end: false },
    { to: '/cohorts', label: t('Cohorts & Audits', 'Kohort & Audit'), end: false },
    { to: '/behavior', label: t('Behavior Explorer', 'Eksplorasi Model'), end: false },
  ]

  useEffect(() => {
    setMobileOpen(false)
    window.scrollTo({ top: 0 })
  }, [location.pathname])

  useEffect(() => {
    if (!mobileOpen) return
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        setMobileOpen(false)
        mobileMenuBtnRef.current?.focus()
      }
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [mobileOpen])

  const themeToggleLabel =
    theme === 'dark'
      ? t('Switch to light theme', 'Ganti ke tema terang')
      : t('Switch to dark theme', 'Ganti ke tema gelap')

  const apiDot =
    apiState === 'online'
      ? 'bg-[var(--success)]'
      : apiState === 'waking' || apiState === 'checking'
        ? 'bg-[var(--warning)] animate-pulse'
        : apiState === 'degraded'
          ? 'bg-[var(--warning)]'
          : 'bg-[var(--text-muted)]'

  const apiLabel =
    apiState === 'online'
      ? t('API Online', 'API Aktif')
      : apiState === 'waking'
        ? t(`Waking API (${elapsedSec}s)`, `Mengaktifkan API (${elapsedSec}s)`)
        : apiState === 'checking'
          ? t('Checking API...', 'Mengecek API...')
          : apiState === 'degraded'
            ? t('API Awake (Syncing)', 'API Aktif (Sinkronisasi)')
            : t('API Idle · Wake', 'API Siaga · Aktifkan')

  const handleApiClick = () => {
    if (apiState === 'online' || apiState === 'degraded') {
      void checkNow()
    } else if (apiState === 'idle') {
      void wakeApi()
    }
  }

  return (
    <div className="min-h-screen flex flex-col bg-[var(--bg)] text-[var(--text)] transition-colors duration-150">
      <a href="#main-content" className="skip-link">
        {t('Skip to main content', 'Langsung ke konten utama')}
      </a>

      <header className="sticky top-0 z-40 h-14 md:h-16 border-b border-[var(--border)] bg-[var(--surface)]">
        <div className="flex h-full w-full items-center justify-between gap-2 sm:gap-4 px-4 md:px-6 lg:px-8">
          <div className="flex items-center gap-3 sm:gap-4 min-w-0">
            <Link
              to="/"
              className="flex items-center gap-1.5 sm:gap-2 whitespace-nowrap font-display text-[17px] sm:text-[19px] md:text-[20px] font-bold tracking-[-0.02em] leading-none text-[var(--text)] no-underline hover:text-[var(--accent)] transition-colors duration-150"
            >
              <span
                className="inline-block h-2 w-2 sm:h-2.5 sm:w-2.5 rounded-full bg-[var(--brand-primary)] shrink-0"
                aria-hidden="true"
              />
              <span>off the transcript.</span>
            </Link>

            {PORTFOLIO_URL ? (
              <a
                href={PORTFOLIO_URL}
                target="_blank"
                rel="noreferrer"
                className="hidden lg:inline-flex items-center gap-1 text-[13px] font-medium text-[var(--text-secondary)] hover:text-[var(--accent)] no-underline border-l border-[var(--border)] pl-4 transition-colors duration-150"
              >
                {t('Portfolio', 'Portofolio')}
                <ArrowUpRight className="h-3.5 w-3.5" aria-hidden="true" />
              </a>
            ) : null}
          </div>

          <nav aria-label="Primary navigation" className="hidden lg:flex items-center gap-1">
            {navItems.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.end}
                className={({ isActive }) =>
                  [
                    'relative inline-flex items-center px-3.5 py-2 text-[14px] font-medium no-underline transition-colors duration-150',
                    isActive
                      ? 'text-[var(--accent)] font-semibold after:absolute after:bottom-[-12px] after:left-3.5 after:right-3.5 after:h-[2px] after:bg-[var(--accent)]'
                      : 'text-[var(--text-secondary)] hover:text-[var(--text)]',
                  ].join(' ')
                }
              >
                {item.label}
              </NavLink>
            ))}
          </nav>

          <div className="hidden lg:flex items-center gap-2.5">
            <button
              type="button"
              onClick={handleApiClick}
              disabled={apiState === 'waking' || apiState === 'checking'}
              title={
                apiState === 'idle'
                  ? t(
                      'Render Free API sleeps when idle. Click to wake it up (~30-60s).',
                      'API Render Free tidur saat tidak dipakai. Klik untuk mengaktifkan (~30-60 dtk).',
                    )
                  : t('Click to re-check Render API status', 'Klik untuk cek ulang status API Render')
              }
              className="inline-flex min-h-10 items-center gap-2 rounded-full border border-[var(--border)] bg-[var(--surface-subtle)] px-3 py-1 text-[12px] font-medium text-[var(--text)] hover:border-[var(--border-strong)] disabled:opacity-75 transition-colors duration-150 cursor-pointer"
            >
              <span className={`h-2 w-2 rounded-full ${apiDot}`} aria-hidden="true" />
              <span>{apiLabel}</span>
              {apiState === 'idle' ? (
                <RefreshCw className="h-3 w-3 text-[var(--accent)]" aria-hidden="true" />
              ) : null}
            </button>

            <div
              role="group"
              aria-label={t('Language selector', 'Pilihan bahasa')}
              className="inline-flex items-center rounded-[8px] border border-[var(--border)] bg-[var(--surface-subtle)] p-0.5"
            >
              {(['en', 'id'] as const).map((code) => {
                const active = lang === code
                return (
                  <button
                    key={code}
                    type="button"
                    aria-pressed={active}
                    onClick={() => setLang(code)}
                    className={[
                      'min-h-9 min-w-10 rounded-[6px] px-2.5 text-[12px] font-semibold uppercase transition-colors duration-150',
                      active
                        ? 'bg-[var(--brand-primary)] text-[var(--on-primary)]'
                        : 'text-[var(--text-secondary)] hover:text-[var(--text)]',
                    ].join(' ')}
                  >
                    {code}
                  </button>
                )
              })}
            </div>

            <button
              type="button"
              onClick={toggleTheme}
              aria-label={themeToggleLabel}
              title={themeToggleLabel}
              className="inline-flex h-11 w-11 items-center justify-center rounded-[8px] border border-[var(--border)] bg-[var(--surface)] text-[var(--text-secondary)] hover:border-[var(--border-strong)] hover:text-[var(--text)] transition-colors duration-150"
            >
              {theme === 'dark' ? (
                <Sun className="h-[18px] w-[18px]" aria-hidden="true" />
              ) : (
                <Moon className="h-[18px] w-[18px]" aria-hidden="true" />
              )}
            </button>

            <a
              href={REPO_URL}
              target="_blank"
              rel="noreferrer"
              className="inline-flex min-h-[44px] items-center gap-1 px-2 text-[13px] font-medium text-[var(--text-secondary)] hover:text-[var(--accent)] no-underline transition-colors duration-150"
            >
              GitHub
              <ArrowUpRight className="h-3.5 w-3.5" aria-hidden="true" />
            </a>
          </div>

          <div className="flex lg:hidden items-center gap-1.5 shrink-0">
            <div
              role="group"
              aria-label={t('Language selector', 'Pilihan bahasa')}
              className="inline-flex items-center rounded-[8px] border border-[var(--border)] bg-[var(--surface-subtle)] p-0.5"
            >
              {(['en', 'id'] as const).map((code) => {
                const active = lang === code
                return (
                  <button
                    key={code}
                    type="button"
                    aria-pressed={active}
                    onClick={() => setLang(code)}
                    className={[
                      'min-h-10 min-w-10 rounded-[6px] px-2 text-[12px] font-semibold uppercase transition-colors duration-150',
                      active
                        ? 'bg-[var(--brand-primary)] text-[var(--on-primary)]'
                        : 'text-[var(--text-secondary)] hover:text-[var(--text)]',
                    ].join(' ')}
                  >
                    {code}
                  </button>
                )
              })}
            </div>
            <button
              type="button"
              onClick={toggleTheme}
              aria-label={themeToggleLabel}
              className="inline-flex h-11 w-11 items-center justify-center rounded-[8px] border border-[var(--border)] bg-[var(--surface)] text-[var(--text)]"
            >
              {theme === 'dark' ? <Sun className="h-5 w-5" /> : <Moon className="h-5 w-5" />}
            </button>
            <button
              ref={mobileMenuBtnRef}
              type="button"
              onClick={() => setMobileOpen((prev) => !prev)}
              aria-label={
                mobileOpen
                  ? t('Close navigation menu', 'Tutup menu navigasi')
                  : t('Open navigation menu', 'Buka menu navigasi')
              }
              aria-expanded={mobileOpen}
              className="inline-flex h-11 w-11 items-center justify-center rounded-[8px] border border-[var(--border)] bg-[var(--surface)] text-[var(--text)]"
            >
              {mobileOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
            </button>
          </div>
        </div>

        {mobileOpen ? (
          <div
            className="lg:hidden border-b border-[var(--border)] bg-[var(--surface)] px-4 py-4"
            style={{ boxShadow: 'var(--shadow-md)' }}
          >
            <nav aria-label="Mobile navigation" className="flex flex-col gap-1">
              {navItems.map((item) => (
                <NavLink
                  key={item.to}
                  to={item.to}
                  end={item.end}
                  className={({ isActive }) =>
                    [
                      'rounded-[8px] px-3 py-3 text-[15px] font-medium no-underline min-h-[44px] flex items-center',
                      isActive
                        ? 'bg-[var(--accent-soft)] text-[var(--accent-on-soft)] font-semibold'
                        : 'text-[var(--text)] hover:bg-[var(--surface-hover)]',
                    ].join(' ')
                  }
                >
                  {item.label}
                </NavLink>
              ))}
              <div className="mt-3 pt-3 border-t border-[var(--border)] flex flex-wrap items-center justify-between gap-3 text-[13px]">
                <button
                  type="button"
                  onClick={handleApiClick}
                  disabled={apiState === 'waking' || apiState === 'checking'}
                  className="inline-flex min-h-10 items-center gap-2 rounded-full border border-[var(--border)] bg-[var(--surface-subtle)] px-3 py-1 text-[12px] font-medium text-[var(--text)]"
                >
                  <span className={`h-2 w-2 rounded-full ${apiDot}`} aria-hidden="true" />
                  <span>{apiLabel}</span>
                </button>
                <div className="flex items-center gap-4">
                  {PORTFOLIO_URL ? (
                    <a
                      href={PORTFOLIO_URL}
                      target="_blank"
                      rel="noreferrer"
                      className="inline-flex items-center gap-1 font-medium text-[var(--accent)] no-underline"
                    >
                      {t('Portfolio', 'Portofolio')} <ArrowUpRight className="h-3.5 w-3.5" />
                    </a>
                  ) : null}
                  <a
                    href={REPO_URL}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center gap-1 font-medium text-[var(--accent)] no-underline"
                  >
                    GitHub <ArrowUpRight className="h-3.5 w-3.5" />
                  </a>
                </div>
              </div>
            </nav>
          </div>
        ) : null}
      </header>

      <main id="main-content" tabIndex={-1} className="flex-1 outline-none">
        {children}
      </main>

      <footer className="mt-16 border-t border-[var(--border)] bg-[var(--surface)]">
        <div className="flex w-full flex-col gap-3 px-4 py-7 text-[13px] text-[var(--text-secondary)] md:flex-row md:items-center md:justify-between md:px-6 lg:px-8">
          <div className="flex flex-col gap-1">
            <span className="font-display text-[17px] font-bold text-[var(--text)]">off the transcript.</span>
            <span className="text-[12px] text-[var(--text-muted)]">
              {t(
                'Independent data science study of university student mental health. Educational research resource, not a clinical or diagnostic tool.',
                'Studi sains data independen mengenai kesehatan mental mahasiswa. Sumber riset edukatif, bukan alat klinis atau diagnostik.',
              )}
            </span>
          </div>
          <div className="flex flex-wrap items-center gap-4 md:gap-6">
            <Link
              to="/model?tab=governance"
              className="inline-flex min-h-[44px] items-center text-[var(--text-secondary)] hover:text-[var(--accent)] no-underline font-medium transition-colors duration-150"
            >
              {t('Limitations & Governance', 'Batasan & Tata Kelola')}
            </Link>
            <a
              href={REPO_URL}
              target="_blank"
              rel="noreferrer"
              className="inline-flex min-h-[44px] items-center gap-1 text-[var(--text-secondary)] hover:text-[var(--accent)] no-underline font-medium transition-colors duration-150"
            >
              {t('Source repository', 'Repositori kode')}
              <ArrowUpRight className="h-3.5 w-3.5" aria-hidden="true" />
            </a>
          </div>
        </div>
      </footer>
    </div>
  )
}
