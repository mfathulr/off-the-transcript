import { useState, type ReactNode } from 'react'
import { ChevronDown } from 'lucide-react'

export interface CollapsibleSectionProps {
  id: string
  title: string
  eyebrow?: string
  summary?: string
  badge?: string
  badgeVariant?: 'meta' | 'status'
  open?: boolean
  defaultOpen?: boolean
  onToggle?: (next: boolean) => void
  headingLevel?: 'h2' | 'h3'
  variant?: 'card' | 'editorial'
  tone?: 'default' | 'warn'
  children: ReactNode
}

export function CollapsibleSection({
  id,
  title,
  eyebrow,
  summary,
  badge,
  badgeVariant = 'meta',
  open,
  defaultOpen = true,
  onToggle,
  headingLevel = 'h2',
  variant = 'card',
  tone = 'default',
  children,
}: CollapsibleSectionProps) {
  const [internalOpen, setInternalOpen] = useState(defaultOpen)
  const isControlled = typeof open === 'boolean'
  const isOpen = isControlled ? open : internalOpen

  const handleToggle = () => {
    const next = !isOpen
    if (!isControlled) setInternalOpen(next)
    onToggle?.(next)
  }

  const HeadingTag = headingLevel
  const panelId = `${id}-panel`
  const headingId = `${id}-heading`

  if (variant === 'editorial') {
    return (
      <section aria-labelledby={headingId} className="border-b border-[var(--border)] py-4 md:py-5">
        <button
          type="button"
          onClick={handleToggle}
          aria-expanded={isOpen}
          aria-controls={panelId}
          className="group flex min-h-[44px] w-full items-start justify-between gap-4 rounded-[10px] px-2 py-2.5 text-left transition-colors duration-200 hover:bg-[var(--surface-hover)]"
        >
          <div className="min-w-0 flex-1">
            {eyebrow ? (
              <p className="text-[13px] font-semibold text-[var(--accent)]">{eyebrow}</p>
            ) : null}
            <HeadingTag
              id={headingId}
              className={
                headingLevel === 'h2'
                  ? 'mt-1 text-[22px] font-bold leading-[1.25] text-[var(--text)] md:text-[26px]'
                  : 'text-[17px] font-semibold leading-[1.35] text-[var(--text)]'
              }
            >
              {title}
            </HeadingTag>
            {summary && !isOpen ? (
              <p className="mt-1.5 max-w-[75ch] text-[14px] text-[var(--text-secondary)]">{summary}</p>
            ) : null}
          </div>

          <div className="mt-1 flex shrink-0 items-center gap-3">
            {badge ? (
              badgeVariant === 'status' ? (
                <span className="hidden rounded-[6px] border border-[var(--border)] bg-[var(--surface-subtle)] px-2.5 py-1 font-mono-num text-[12px] font-medium text-[var(--text-secondary)] sm:inline-block">
                  {badge}
                </span>
              ) : (
                <span className="hidden font-mono-num text-[12px] font-medium text-[var(--text-muted)] sm:inline-block">
                  {badge}
                </span>
              )
            ) : null}
            <span className="inline-flex h-11 w-11 items-center justify-center rounded-[8px] border border-[var(--border)] bg-[var(--surface-subtle)] text-[var(--text)] transition-colors duration-150 group-hover:border-[var(--border-strong)]">
              <ChevronDown
                className={`h-4 w-4 text-[var(--accent)] transition-transform duration-200 ${
                  isOpen ? 'rotate-180' : ''
                }`}
                aria-hidden="true"
              />
            </span>
          </div>
        </button>

        {isOpen ? (
          <div id={panelId} className="px-2 pt-5 pb-4">
            {children}
          </div>
        ) : null}
      </section>
    )
  }

  const wrapperClass =
    tone === 'warn'
      ? 'rounded-[12px] border border-[var(--warning)]/40 bg-[var(--warning-soft)]'
      : 'rounded-[12px] border border-[var(--border)] bg-[var(--surface)]'

  return (
    <section aria-labelledby={headingId} className={wrapperClass} style={{ boxShadow: 'var(--shadow-sm)' }}>
      <button
        type="button"
        onClick={handleToggle}
        aria-expanded={isOpen}
        aria-controls={panelId}
        className="group flex min-h-[44px] w-full items-start justify-between gap-4 rounded-[12px] p-4 text-left transition-colors duration-200 hover:bg-[var(--surface-hover)] md:px-6 md:py-5"
      >
        <div className="min-w-0 flex-1">
          {eyebrow ? (
            <p className="text-[12px] font-semibold text-[var(--accent)]">{eyebrow}</p>
          ) : null}
          <HeadingTag
            id={headingId}
            className={
              headingLevel === 'h2'
                ? 'text-[22px] font-bold leading-[1.25] text-[var(--text)] md:text-[24px]'
                : 'text-[18px] font-semibold leading-[1.35] text-[var(--text)]'
            }
          >
            {title}
          </HeadingTag>
          {summary ? (
            <p className="mt-1 max-w-[75ch] text-[14px] text-[var(--text-secondary)]">{summary}</p>
          ) : null}
        </div>

        <div className="mt-0.5 flex shrink-0 items-center gap-3">
          {badge ? (
            badgeVariant === 'status' ? (
              <span className="hidden rounded-[6px] border border-[var(--border)] bg-[var(--surface-subtle)] px-2.5 py-1 font-mono-num text-[12px] font-medium text-[var(--text-secondary)] sm:inline-block">
                {badge}
              </span>
            ) : (
              <span className="hidden font-mono-num text-[12px] font-medium text-[var(--text-muted)] sm:inline-block">
                {badge}
              </span>
            )
          ) : null}
          <span className="inline-flex h-11 w-11 items-center justify-center rounded-[8px] border border-[var(--border)] bg-[var(--surface-subtle)] text-[var(--text)] transition-colors duration-150 group-hover:border-[var(--border-strong)]">
            <ChevronDown
              className={`h-4 w-4 text-[var(--accent)] transition-transform duration-200 ${isOpen ? 'rotate-180' : ''}`}
              aria-hidden="true"
            />
          </span>
        </div>
      </button>

      {isOpen ? (
        <div id={panelId} className="border-t border-[var(--border)] px-4 pt-5 pb-5 md:px-6 md:pb-6">
          {children}
        </div>
      ) : null}
    </section>
  )
}
