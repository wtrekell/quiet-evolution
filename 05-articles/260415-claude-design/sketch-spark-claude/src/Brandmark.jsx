// QuietEvolution Brandmark — global-scope version (no ESM)
function Brandmark({
  size = 132,
  primary = 'var(--qe-teal)',
  secondary = 'var(--qe-sage)',
  bg = 'transparent',
  includeE = true,
}) {
  const w = includeE ? 132 : 84;
  const h = 84;
  return (
    <svg
      viewBox={`0 0 ${w} ${h}`}
      width={size * (w / h)}
      height={size}
      style={{display: 'block', background: bg}}
      xmlns='http://www.w3.org/2000/svg'
    >
      <g fill={primary}>
        <path d='M 66 0 C 75.941 0 84 8.059 84 18 L 84 54 C 84 61.837 78.991 68.503 72 70.975 L 72 18 C 72 14.686 69.314 12 66 12 L 18 12 C 14.686 12 12 14.686 12 18 L 12 54 C 12 57.314 14.686 60 18 60 L 36 60 L 36 72 L 18 72 C 8.059 72 0 63.941 0 54 L 0 18 C 0 8.059 8.059 0 18 0 L 66 0 Z' />
        <path d='M 48 48 L 60 48 L 60 60 L 48 60 L 48 48 Z M 48 36 C 41.373 36 36 41.373 36 48 L 36 60 C 36 66.627 41.373 72 48 72 L 60 72 C 66.627 72 72 66.627 72 60 L 72 48 C 72 41.373 66.627 36 60 36 L 48 36 Z' />
        <circle cx='30' cy='30' r='6' />
        <circle cx='54' cy='30' r='6' />
      </g>
      {includeE && (
        <g fill={secondary} transform='translate(96 6)'>
          <path d='M 0 0 H 36 V 12 H 0 Z' />
          <rect x='0' y='24' width='24' height='12' rx='0' />
          <path d='M 0 48 H 36 V 60 H 0 Z' />
        </g>
      )}
    </svg>
  );
}
window.Brandmark = Brandmark;
