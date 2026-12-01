import React, { useState } from 'react';
import { AnimatePresence, motion } from 'framer-motion';
import { ChevronDown, X } from 'lucide-react';

export function GlassPanel({
  children,
  className = '',
  elevated = false,
}: {
  children: React.ReactNode;
  className?: string;
  elevated?: boolean;
}) {
  return (
    <div
      className={`${elevated ? 'liquid-glass-elevated' : 'liquid-glass'} rounded-2xl ${className}`}
    >
      {children}
    </div>
  );
}

export function GlassCard({
  children,
  className = '',
  onClick,
  hover = true,
}: {
  children: React.ReactNode;
  className?: string;
  onClick?: () => void;
  hover?: boolean;
}) {
  return (
    <motion.div
      onClick={onClick}
      whileHover={hover ? { y: -2, transition: { duration: 0.2 } } : undefined}
      className={`liquid-glass rounded-2xl transition-colors duration-200 ${
        hover ? 'hover:border-[rgba(255,255,255,0.20)] hover:bg-[rgba(255,255,255,0.065)]' : ''
      } ${onClick ? 'cursor-pointer' : ''} ${className}`}
    >
      {children}
    </motion.div>
  );
}

export function GlassButton({
  children,
  onClick,
  disabled = false,
  variant = 'default',
  size = 'md',
  className = '',
  title,
  type = 'button',
}: {
  children: React.ReactNode;
  onClick?: (e: React.MouseEvent<HTMLButtonElement>) => void;
  disabled?: boolean;
  variant?: 'default' | 'primary' | 'ghost' | 'danger';
  size?: 'sm' | 'md' | 'lg';
  className?: string;
  title?: string;
  type?: 'button' | 'submit' | 'reset';
}) {
  const sizeCls =
    size === 'sm'
      ? 'px-3 py-1.5 text-xs rounded-xl'
      : size === 'lg'
      ? 'px-5 py-2.5 text-sm rounded-2xl'
      : 'px-4 py-2 text-xs font-medium rounded-xl';

  const variantCls =
    variant === 'primary'
      ? 'bg-gradient-to-b from-[#9EB2FF]/90 to-[#7A91F8]/90 text-[#08090D] font-semibold border border-white/25 shadow-[0_6px_24px_-6px_rgba(142,165,255,0.55),inset_0_1px_0_rgba(255,255,255,0.5)] hover:brightness-110'
      : variant === 'danger'
      ? 'bg-red-500/15 text-red-300 border border-red-400/25 hover:bg-red-500/25'
      : variant === 'ghost'
      ? 'bg-transparent text-[var(--text-secondary)] border border-transparent hover:bg-[var(--glass-surface)] hover:text-[var(--text-primary)]'
      : 'liquid-glass text-[var(--text-primary)] hover:bg-[var(--glass-elevated)] hover:border-[var(--glass-highlight)]';

  return (
    <motion.button
      type={type}
      title={title}
      disabled={disabled}
      onClick={onClick}
      whileTap={disabled ? undefined : { scale: 0.97 }}
      className={`inline-flex items-center justify-center gap-2 transition-all duration-150 cursor-pointer disabled:opacity-40 disabled:cursor-not-allowed ${sizeCls} ${variantCls} ${className}`}
    >
      {children}
    </motion.button>
  );
}

export function GlassInput({
  value,
  onChange,
  placeholder,
  icon,
  className = '',
  type = 'text',
}: {
  value: string;
  onChange: (val: string) => void;
  placeholder?: string;
  icon?: React.ReactNode;
  className?: string;
  type?: string;
}) {
  return (
    <div className={`liquid-glass-input rounded-xl flex items-center gap-2.5 px-3.5 py-2 ${className}`}>
      {icon && <span className="text-[var(--text-muted)] shrink-0">{icon}</span>}
      <input
        type={type}
        value={value}
        onChange={(e) => onChange(e.target.value)}
        placeholder={placeholder}
        className="w-full bg-transparent text-xs sm:text-sm text-[var(--text-primary)] placeholder:text-[var(--text-muted)] outline-none"
      />
    </div>
  );
}

export function GlassDropdown({
  value,
  onChange,
  options,
  label,
  className = '',
}: {
  value: string;
  onChange: (val: string) => void;
  options: { value: string; label: string }[];
  label?: string;
  className?: string;
}) {
  return (
    <div className={`relative inline-flex items-center ${className}`}>
      <select
        aria-label={label}
        value={value}
        onChange={(e) => onChange(e.target.value)}
        className="liquid-select liquid-glass text-xs text-[var(--text-primary)] pl-3 pr-8 py-1.5 rounded-xl outline-none cursor-pointer hover:border-[var(--glass-highlight)] focus:border-[var(--accent-blue)] transition"
      >
        {options.map((o) => (
          <option key={o.value} value={o.value} className="bg-[#12141C] text-[#F5F6FA]">
            {o.label}
          </option>
        ))}
      </select>
      <ChevronDown className="w-3.5 h-3.5 text-[var(--text-muted)] pointer-events-none absolute right-2.5" />
    </div>
  );
}

export function GlassModal({
  open,
  onClose,
  title,
  subtitle,
  children,
  maxWidth = 'max-w-3xl',
}: {
  open: boolean;
  onClose: () => void;
  title: string;
  subtitle?: string;
  children: React.ReactNode;
  maxWidth?: string;
}) {
  return (
    <AnimatePresence>
      {open && (
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
          transition={{ duration: 0.2 }}
          className="fixed inset-0 z-50 bg-black/70 backdrop-blur-md flex items-center justify-center p-4"
          onClick={onClose}
        >
          <motion.div
            initial={{ opacity: 0, scale: 0.96, y: 8 }}
            animate={{ opacity: 1, scale: 1, y: 0 }}
            exit={{ opacity: 0, scale: 0.96, y: 8 }}
            transition={{ duration: 0.22, ease: [0.16, 1, 0.3, 1] }}
            onClick={(e) => e.stopPropagation()}
            className={`w-full ${maxWidth} max-h-[88vh] flex flex-col liquid-glass-elevated rounded-3xl overflow-hidden`}
          >
            <div className="flex items-center justify-between px-6 py-4 border-b border-[var(--glass-border)]">
              <div className="min-w-0">
                <h3 className="text-base font-medium tracking-tight truncate text-[var(--text-primary)]">
                  {title}
                </h3>
                {subtitle && (
                  <p className="text-xs text-[var(--text-secondary)] mt-0.5 truncate">{subtitle}</p>
                )}
              </div>
              <button
                onClick={onClose}
                aria-label="Close modal"
                className="p-2 rounded-xl hover:bg-[var(--glass-surface)] text-[var(--text-secondary)] hover:text-[var(--text-primary)] transition cursor-pointer"
              >
                <X className="w-4 h-4" />
              </button>
            </div>
            <div className="flex-1 overflow-y-auto">{children}</div>
          </motion.div>
        </motion.div>
      )}
    </AnimatePresence>
  );
}

export function GlassTooltip({
  label,
  children,
}: {
  label: string;
  children: React.ReactNode;
}) {
  const [show, setShow] = useState(false);
  return (
    <div
      className="relative inline-flex"
      onMouseEnter={() => setShow(true)}
      onMouseLeave={() => setShow(false)}
    >
      {children}
      <AnimatePresence>
        {show && (
          <motion.div
            initial={{ opacity: 0, y: 4 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: 4 }}
            transition={{ duration: 0.14 }}
            className="absolute bottom-full left-1/2 -translate-x-1/2 mb-1.5 px-2.5 py-1 rounded-lg liquid-glass-elevated text-[11px] text-[var(--text-primary)] whitespace-nowrap pointer-events-none z-40"
          >
            {label}
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}

export function GlassStatusIndicator({
  status,
  label,
}: {
  status: 'ok' | 'warn' | 'error' | 'neutral';
  label: string;
}) {
  const dotCls =
    status === 'ok'
      ? 'bg-emerald-400 shadow-[0_0_8px_rgba(52,211,153,0.7)]'
      : status === 'warn'
      ? 'bg-amber-400 shadow-[0_0_8px_rgba(251,191,36,0.65)]'
      : status === 'error'
      ? 'bg-red-400 shadow-[0_0_8px_rgba(248,113,113,0.65)]'
      : 'bg-[var(--accent-blue)] shadow-[0_0_8px_rgba(142,165,255,0.65)]';

  return (
    <span className="inline-flex items-center gap-2 text-xs text-[var(--text-secondary)]">
      <span className={`w-1.5 h-1.5 rounded-full shrink-0 ${dotCls}`} />
      <span>{label}</span>
    </span>
  );
}

export function GlassFloatingToolbar({
  children,
  className = '',
}: {
  children: React.ReactNode;
  className?: string;
}) {
  return (
    <div
      className={`liquid-glass rounded-2xl px-4 py-2.5 flex flex-wrap items-center justify-between gap-3 ${className}`}
    >
      {children}
    </div>
  );
}

export function PageTransition({
  children,
  pageKey,
}: {
  children: React.ReactNode;
  pageKey: string;
}) {
  return (
    <motion.div
      key={pageKey}
      initial={{ opacity: 0, y: 6, filter: 'blur(4px)' }}
      animate={{ opacity: 1, y: 0, filter: 'blur(0px)' }}
      transition={{ duration: 0.28, ease: [0.16, 1, 0.3, 1] }}
      className="h-full"
    >
      {children}
    </motion.div>
  );
}

export function SectionHeading({
  title,
  subtitle,
  action,
}: {
  title: string;
  subtitle?: string;
  action?: React.ReactNode;
}) {
  return (
    <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4">
      <div>
        <h1 className="text-2xl sm:text-3xl font-medium tracking-tight text-[var(--text-primary)]">
          {title}
        </h1>
        {subtitle && (
          <p className="text-sm text-[var(--text-secondary)] mt-1.5 leading-relaxed">
            {subtitle}
          </p>
        )}
      </div>
      {action && <div className="shrink-0">{action}</div>}
    </div>
  );
}

export function AnimatedIcon({
  children,
  className = '',
}: {
  children: React.ReactNode;
  className?: string;
}) {
  return (
    <motion.span
      whileHover={{ scale: 1.08 }}
      transition={{ duration: 0.16 }}
      className={`inline-flex items-center justify-center ${className}`}
    >
      {children}
    </motion.span>
  );
}
