import { useEffect, useRef, useState, type ReactNode } from 'react'
import { Link, NavLink, useLocation } from 'react-router-dom'
import { ArrowUpRight, Menu, Moon, Sun, X } from 'lucide-react'
import { useEngine } from '@/context/EngineContext'
import { useLanguage } from '@/context/LanguageContext'
import { useTheme } from '@/context/ThemeContext'
import { PORTFOLIO_URL, REPO_URL } from '@/lib/api'

export function Layout({ children }: { children: ReactNode }) {
  const [mobileOpen, setMobileOpen] = useState(false)
  const mobileMenuBtnRef = useRef<HTMLButtonElement | null>(null)
  const { status, elapsedSec } = useEngine()
  const { theme, toggleTheme } = useTheme()
  const { lang, setLang, t } = useLanguage()
  const location = useLocation()

  const navItems = [
    { to: '/', label: t('Overview', 'Ringkasan'), end: true },
    { to: '/lab', label: t('Screening Lab', 'Lab Simulasi'), end: false },
    { to: '/explorer', label: t('Data Atlas', 'Atlas Data'), end: false },
    { to: '/observatory', label: t('Observatory', 'Observatorium'), end: false },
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

  const statusDot =
    status === 'connected'
      ? 'bg-[var(--success)]'
      : status === 'waking'
        ? 'bg-[var(--warning)]'
        : status === 'error'
          ? 'bg-[var(--danger)]'
          : 'bg-[var(--text-muted)]'

  const statusText =
    status === 'connected'
      ? t('ML Engine Ready', 'Mesin ML Siap')
      : status === 'waking'
        ? t(`Waking API (${elapsedSec}s)`, `Menyalakan API (${elapsedSec}s)`)
        : t('ML Engine Standby', 'Mesin ML Siaga')

  const themeToggleLabel =
    theme === 'dark'
      ? t('Switch to light theme', 'Ganti ke tema terang')
      : t('Switch to dark theme', 'Ganti ke tema gelap')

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
                      ? 'text-[var(--accent)] font-semibold after:absolute after:bottom-[-13px] after:left-3.5 after:right-3.5 after:h-[2px] after:bg-[var(--accent)]'
                      : 'text-[var(--text-secondary)] hover:text-[var(--text)]',
                  ].join(' ')
                }
              >
                {item.label}
              </NavLink>
            ))}
          </nav>

          <div className="hidden lg:flex items-center gap-2.5">
            <Link
              to="/lab"
              className="inline-flex min-h-[40px] items-center gap-2 rounded-full border border-[var(--border)] bg-[var(--surface-subtle)] px-3 py-1.5 text-[12px] font-medium text-[var(--text)] no-underline hover:border-[var(--border-strong)] transition-colors duration-150"
              title={t(
                'Open Screening Lab to connect or run the frozen Random Forest API',
                'Buka Lab Simulasi untuk menyambungkan atau menjalankan API Random Forest',
              )}
            >
              <span className={`h-2 w-2 rounded-full ${statusDot}`} aria-hidden="true" />
              <span>{statusText}</span>
            </Link>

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
                      'min-h-[38px] min-w-[40px] rounded-[6px] px-2.5 text-[12px] font-semibold uppercase transition-colors duration-150',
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
                      'min-h-[40px] min-w-[38px] rounded-[6px] px-2 text-[12px] font-semibold uppercase transition-colors duration-150',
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
                <span className="inline-flex items-center gap-2 text-[var(--text-secondary)]">
                  <span className={`h-2 w-2 rounded-full ${statusDot}`} aria-hidden="true" />
                  {statusText}
                </span>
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
            <span className="text-[12.5px] text-[var(--text-muted)]">
              {t(
                'Independent student mental health data science study. Uncalibrated research model; not a clinical diagnosis tool.',
                'Studi sains data independen mengenai kesehatan mental mahasiswa. Model riset belum terkalibrasi; bukan alat diagnosis klinis.',
              )}
            </span>
          </div>
          <div className="flex flex-wrap items-center gap-4 md:gap-6">
            <Link
              to="/observatory?tab=responsible-ai"
              className="inline-flex min-h-[44px] items-center text-[var(--text-secondary)] hover:text-[var(--accent)] no-underline font-medium transition-colors duration-150"
            >
              {t('Responsible AI', 'Etika AI')}
            </Link>
            <Link
              to="/observatory?tab=architecture"
              className="inline-flex min-h-[44px] items-center text-[var(--text-secondary)] hover:text-[var(--accent)] no-underline font-medium transition-colors duration-150"
            >
              {t('Architecture', 'Arsitektur')}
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
