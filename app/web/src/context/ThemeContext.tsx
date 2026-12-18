import { createContext, useCallback, useContext, useEffect, useState, type ReactNode } from 'react'

export type ThemeMode = 'light' | 'dark'

const THEME_STORAGE_KEY = 'ott-theme'

interface ThemeContextValue {
  theme: ThemeMode
  setTheme: (next: ThemeMode) => void
  toggleTheme: () => void
}

const ThemeContext = createContext<ThemeContextValue | null>(null)

function readInitialTheme(): ThemeMode {
  if (typeof document !== 'undefined') {
    const domTheme = document.documentElement.dataset.theme
    if (domTheme === 'light' || domTheme === 'dark') {
      return domTheme
    }
  }
  try {
    const saved = window.localStorage.getItem(THEME_STORAGE_KEY)
    if (saved === 'light' || saved === 'dark') {
      return saved
    }
  } catch {
    // Ignore storage read blocks and evaluate system preference next.
  }
  if (typeof window !== 'undefined' && window.matchMedia) {
    if (window.matchMedia('(prefers-color-scheme: dark)').matches) return 'dark'
    if (window.matchMedia('(prefers-color-scheme: light)').matches) return 'light'
  }
  return 'dark'
}

export function ThemeProvider({ children }: { children: ReactNode }) {
  const [theme, setThemeState] = useState<ThemeMode>(readInitialTheme)

  useEffect(() => {
    document.documentElement.dataset.theme = theme
    document.documentElement.style.colorScheme = theme
  }, [theme])

  useEffect(() => {
    if (!window.matchMedia) return
    const mq = window.matchMedia('(prefers-color-scheme: light)')
    const onSystemChange = (e: MediaQueryListEvent) => {
      try {
        const saved = window.localStorage.getItem(THEME_STORAGE_KEY)
        if (saved === 'light' || saved === 'dark') return
      } catch {
        // Ignore storage errors
      }
      setThemeState(e.matches ? 'light' : 'dark')
    }
    mq.addEventListener('change', onSystemChange)
    return () => mq.removeEventListener('change', onSystemChange)
  }, [])

  const setTheme = useCallback((next: ThemeMode) => {
    try {
      window.localStorage.setItem(THEME_STORAGE_KEY, next)
    } catch {
      // Theme still switches cleanly in memory when storage is blocked.
    }
    setThemeState(next)
  }, [])

  const toggleTheme = useCallback(() => {
    setTheme(theme === 'dark' ? 'light' : 'dark')
  }, [theme, setTheme])

  return (
    <ThemeContext.Provider value={{ theme, setTheme, toggleTheme }}>
      {children}
    </ThemeContext.Provider>
  )
}

export function useTheme(): ThemeContextValue {
  const ctx = useContext(ThemeContext)
  if (!ctx) {
    throw new Error('useTheme must be used inside ThemeProvider')
  }
  return ctx
}

export interface ChartPalette {
  primary: string
  secondary: string
  third: string
  fourth: string
  fifth: string
  neutral: string
  grid: string
  axis: string
  text: string
  mutedText: string
  surface: string
  cursorFill: string
  semantic: {
    lower: string
    gray: string
    elevated: string
  }
}

export function getChartPalette(theme: ThemeMode): ChartPalette {
  if (theme === 'dark') {
    return {
      primary: '#60A5FA',
      secondary: '#2DD4BF',
      third: '#A78BFA',
      fourth: '#FBBF24',
      fifth: '#F472B6',
      neutral: '#94A3B8',
      grid: '#26364A',
      axis: '#94A3B8',
      text: '#F8FAFC',
      mutedText: '#CBD5E1',
      surface: '#121E2E',
      cursorFill: 'rgba(147, 197, 253, 0.08)',
      semantic: {
        lower: '#2DD4BF',
        gray: '#FBBF24',
        elevated: '#F87171',
      },
    }
  }
  return {
    primary: '#2563EB',
    secondary: '#0D9488',
    third: '#7C3AED',
    fourth: '#B45309',
    fifth: '#BE185D',
    neutral: '#64748B',
    grid: '#E2E8F0',
    axis: '#59697F',
    text: '#0C1421',
    mutedText: '#475569',
    surface: '#FFFFFF',
    cursorFill: 'rgba(37, 99, 235, 0.05)',
    semantic: {
      lower: '#0D9488',
      gray: '#B45309',
      elevated: '#B91C1C',
    },
  }
}
