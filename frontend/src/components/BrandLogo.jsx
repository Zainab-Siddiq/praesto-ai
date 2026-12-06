import { Link } from 'react-router-dom';

export default function BrandLogo({
  to = '/',
  size = 'md',
  dark = false,
  subtitle = '',
  className = '',
}) {
  const sizes = {
    sm: { img: 'h-8 w-8 rounded-lg', text: 'text-lg', sub: 'text-[11px]' },
    md: { img: 'h-10 w-10 rounded-xl', text: 'text-xl', sub: 'text-xs' },
    lg: { img: 'h-12 w-12 rounded-2xl', text: 'text-2xl', sub: 'text-xs' },
  }[size] || { img: 'h-10 w-10 rounded-xl', text: 'text-xl', sub: 'text-xs' };

  const content = (
    <span className={`inline-flex items-center gap-3 ${className}`}>
      <img
        src="/praesto-logo.jpg"
        alt="Praesto AI logo"
        className={`${sizes.img} object-cover shadow-md shadow-navy/15 ring-1 ring-white/40 transition-transform duration-300 group-hover:scale-105`}
      />
      <span className="flex flex-col leading-none">
        <span className={`font-display font-extrabold tracking-tight ${sizes.text} ${dark ? 'text-cream' : 'text-navy'}`}>
          Praesto <span className="text-orange">AI</span>
        </span>
        {subtitle && (
          <span className={`mt-1 font-medium ${sizes.sub} ${dark ? 'text-cream/70' : 'text-navy/60'}`}>
            {subtitle}
          </span>
        )}
      </span>
    </span>
  );

  if (!to) return content;
  return (
    <Link to={to} className="group inline-flex items-center focus-visible:rounded-xl">
      {content}
    </Link>
  );
}
