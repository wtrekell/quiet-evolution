// Shell: top chrome + sidebar
// Consumes:
//   theme, density, viewName, setViewName, sessionName
// Emits:
//   new project action

const {useState} = React;

function IconDot({d, size = 16, stroke = 1.6}) {
  return (
    <svg
      width={size}
      height={size}
      viewBox='0 0 24 24'
      fill='none'
      stroke='currentColor'
      strokeWidth={stroke}
      strokeLinecap='round'
      strokeLinejoin='round'
    >
      {d}
    </svg>
  );
}
const Icons = {
  upload: (
    <>
      <path d='M21 15v4a2 2 0 01-2 2H5a2 2 0 01-2-2v-4' />
      <polyline points='17 8 12 3 7 8' />
      <line x1='12' y1='3' x2='12' y2='15' />
    </>
  ),
  sparkle: (
    <>
      <path d='M12 3l1.9 4.7L18.5 9.5l-4.6 1.9L12 16l-1.9-4.6L5.5 9.5l4.6-1.8L12 3z' />
      <path d='M19 14l.9 2L22 17l-2.1 1L19 20l-.9-2L16 17l2.1-1L19 14z' />
    </>
  ),
  grid: (
    <>
      <rect x='3' y='3' width='7' height='7' rx='1' />
      <rect x='14' y='3' width='7' height='7' rx='1' />
      <rect x='3' y='14' width='7' height='7' rx='1' />
      <rect x='14' y='14' width='7' height='7' rx='1' />
    </>
  ),
  wand: (
    <>
      <path d='M15 4V2' />
      <path d='M15 10V8' />
      <path d='M12.5 6h-2' />
      <path d='M19.5 6h-2' />
      <path d='M18 12.5l-1.5-1.5' />
      <path d='M14 7L3 18l3 3 11-11' />
    </>
  ),
  history: (
    <>
      <path d='M3 12a9 9 0 1 0 3-6.7' />
      <polyline points='3 4 3 10 9 10' />
      <polyline points='12 7 12 12 15 14' />
    </>
  ),
  settings: (
    <>
      <circle cx='12' cy='12' r='3' />
      <path d='M19.4 15a1.7 1.7 0 00.3 1.9l.1.1a2 2 0 11-2.8 2.8l-.1-.1a1.7 1.7 0 00-1.9-.3 1.7 1.7 0 00-1 1.5V21a2 2 0 11-4 0v-.1a1.7 1.7 0 00-1-1.5 1.7 1.7 0 00-1.9.3l-.1.1a2 2 0 11-2.8-2.8l.1-.1a1.7 1.7 0 00.3-1.9 1.7 1.7 0 00-1.5-1H3a2 2 0 110-4h.1a1.7 1.7 0 001.5-1 1.7 1.7 0 00-.3-1.9l-.1-.1a2 2 0 112.8-2.8l.1.1a1.7 1.7 0 001.9.3H9a1.7 1.7 0 001-1.5V3a2 2 0 114 0v.1a1.7 1.7 0 001 1.5 1.7 1.7 0 001.9-.3l.1-.1a2 2 0 112.8 2.8l-.1.1a1.7 1.7 0 00-.3 1.9V9a1.7 1.7 0 001.5 1H21a2 2 0 110 4h-.1a1.7 1.7 0 00-1.5 1z' />
    </>
  ),
  plus: (
    <>
      <line x1='12' y1='5' x2='12' y2='19' />
      <line x1='5' y1='12' x2='19' y2='12' />
    </>
  ),
  sun: (
    <>
      <circle cx='12' cy='12' r='4' />
      <path d='M12 2v2' />
      <path d='M12 20v2' />
      <path d='M4.93 4.93l1.41 1.41' />
      <path d='M17.66 17.66l1.41 1.41' />
      <path d='M2 12h2' />
      <path d='M20 12h2' />
      <path d='M6.34 17.66l-1.41 1.41' />
      <path d='M19.07 4.93l-1.41 1.41' />
    </>
  ),
  moon: (
    <>
      <path d='M21 12.79A9 9 0 1111.21 3 7 7 0 0021 12.79z' />
    </>
  ),
  chevR: (
    <>
      <polyline points='9 18 15 12 9 6' />
    </>
  ),
  chevL: (
    <>
      <polyline points='15 18 9 12 15 6' />
    </>
  ),
  zap: (
    <>
      <polygon points='13 2 3 14 12 14 11 22 21 10 12 10 13 2' />
    </>
  ),
  eye: (
    <>
      <path d='M1 12s4-8 11-8 11 8 11 8-4 8-11 8S1 12 1 12z' />
      <circle cx='12' cy='12' r='3' />
    </>
  ),
  layers: (
    <>
      <polygon points='12 2 2 7 12 12 22 7 12 2' />
      <polyline points='2 17 12 22 22 17' />
      <polyline points='2 12 12 17 22 12' />
    </>
  ),
  cog: (
    <>
      <circle cx='12' cy='12' r='3' />
      <path d='M12 1v4M12 19v4M4.2 4.2l2.9 2.9M16.9 16.9l2.9 2.9M1 12h4M19 12h4M4.2 19.8l2.9-2.9M16.9 7.1l2.9-2.9' />
    </>
  ),
  refresh: (
    <>
      <polyline points='23 4 23 10 17 10' />
      <polyline points='1 20 1 14 7 14' />
      <path d='M3.5 9a9 9 0 0114.8-3.4L23 10M1 14l4.7 4.4A9 9 0 0020.5 15' />
    </>
  ),
  close: (
    <>
      <line x1='18' y1='6' x2='6' y2='18' />
      <line x1='6' y1='6' x2='18' y2='18' />
    </>
  ),
  download: (
    <>
      <path d='M21 15v4a2 2 0 01-2 2H5a2 2 0 01-2-2v-4' />
      <polyline points='7 10 12 15 17 10' />
      <line x1='12' y1='15' x2='12' y2='3' />
    </>
  ),
  check: (
    <>
      <polyline points='20 6 9 17 4 12' />
    </>
  ),
  file: (
    <>
      <path d='M14 2H6a2 2 0 00-2 2v16a2 2 0 002 2h12a2 2 0 002-2V8z' />
      <polyline points='14 2 14 8 20 8' />
    </>
  ),
  move: (
    <>
      <polyline points='5 9 2 12 5 15' />
      <polyline points='9 5 12 2 15 5' />
      <polyline points='15 19 12 22 9 19' />
      <polyline points='19 9 22 12 19 15' />
      <line x1='2' y1='12' x2='22' y2='12' />
      <line x1='12' y1='2' x2='12' y2='22' />
    </>
  ),
  compare: (
    <>
      <rect x='3' y='4' width='8' height='16' rx='1' />
      <rect x='13' y='4' width='8' height='16' rx='1' fill='currentColor' fillOpacity='0.15' />
    </>
  ),
  image: (
    <>
      <rect x='3' y='3' width='18' height='18' rx='2' />
      <circle cx='8.5' cy='8.5' r='1.5' />
      <polyline points='21 15 16 10 5 21' />
    </>
  ),
  code: (
    <>
      <polyline points='16 18 22 12 16 6' />
      <polyline points='8 6 2 12 8 18' />
    </>
  ),
  sliders: (
    <>
      <line x1='4' y1='21' x2='4' y2='14' />
      <line x1='4' y1='10' x2='4' y2='3' />
      <line x1='12' y1='21' x2='12' y2='12' />
      <line x1='12' y1='8' x2='12' y2='3' />
      <line x1='20' y1='21' x2='20' y2='16' />
      <line x1='20' y1='12' x2='20' y2='3' />
      <line x1='1' y1='14' x2='7' y2='14' />
      <line x1='9' y1='8' x2='15' y2='8' />
      <line x1='17' y1='16' x2='23' y2='16' />
    </>
  ),
  book: (
    <>
      <path d='M4 19.5A2.5 2.5 0 016.5 17H20' />
      <path d='M6.5 2H20v20H6.5A2.5 2.5 0 014 19.5v-15A2.5 2.5 0 016.5 2z' />
    </>
  ),
  folder: (
    <>
      <path d='M22 19a2 2 0 01-2 2H4a2 2 0 01-2-2V5a2 2 0 012-2h5l2 3h9a2 2 0 012 2z' />
    </>
  ),
};

function Icon({name, size = 16, stroke = 1.6}) {
  return <IconDot d={Icons[name]} size={size} stroke={stroke} />;
}

function Chrome({viewName, setViewName, theme, setTheme, density, setDensity, sessionName}) {
  return (
    <div className='chrome'>
      <div className='brand'>
        <Brandmark size={24} primary='var(--qe-sage)' secondary='var(--qe-cream-warm)' includeE={true} />
        <div className='brand-name'>
          SketchSpark <span className='dim'>· studio</span>
        </div>
      </div>

      <div className='crumbs'>
        <span>Acme Analytics v2</span>
        <span className='sep'>/</span>
        <span>Dashboards</span>
        <span className='sep'>/</span>
        <span className='cur'>{sessionName}</span>
      </div>

      <div className='spacer' />

      <div className='ctl'>
        <button className='ghost-btn' title='Design tokens'>
          <Icon name='sliders' size={14} />
          <span>tokens</span>
        </button>
        <button className='ghost-btn' title='History'>
          <Icon name='history' size={14} />
          <span>history</span>
        </button>
        <div style={{width: 1, height: 22, background: 'rgba(255,251,242,0.12)', margin: '0 4px'}} />
        <button
          className={'ghost-btn' + (density === 'compact' ? ' active' : '')}
          onClick={() => setDensity(density === 'compact' ? 'comfortable' : 'compact')}
          title='Toggle density'
        >
          <span style={{fontFamily: 'var(--qe-font-mono)', fontSize: 12}}>
            {density === 'compact' ? 'compact' : 'cozy'}
          </span>
        </button>
        <button
          className='ghost-btn'
          onClick={() => setTheme(theme === 'dark' ? 'light' : 'dark')}
          title='Toggle theme'
        >
          <Icon name={theme === 'dark' ? 'sun' : 'moon'} size={14} />
        </button>
        <div style={{width: 1, height: 22, background: 'rgba(255,251,242,0.12)', margin: '0 4px'}} />
        <div className='avatar'>MC</div>
      </div>
    </div>
  );
}

function Sidebar({viewName, setViewName}) {
  const steps = [
    {id: 'upload', label: 'Input', icon: 'upload', note: 'step 1'},
    {id: 'generate', label: 'Generate', icon: 'sparkle', note: 'step 2'},
    {id: 'results', label: 'Results', icon: 'grid', note: 'step 3'},
    {id: 'refine', label: 'Refine', icon: 'wand', note: 'step 4'},
  ];
  const sessions = [
    {id: 's1', name: 'overview.png', note: 'today · 4 options', dot: 'cedar'},
    {id: 's2', name: 'billing-flow.png', note: 'yesterday', dot: 'sage'},
    {id: 's3', name: 'settings.svg', note: '2d ago', dot: 'pac'},
    {id: 's4', name: 'empty-state.png', note: '2d ago', dot: 'thi'},
    {id: 's5', name: 'onboarding.png', note: 'last week', dot: 'sage'},
  ];
  return (
    <aside className='sidebar'>
      <div className='section-label'>Current session</div>
      {steps.map((s, i) => {
        const active = viewName === s.id;
        const done = steps.findIndex((x) => x.id === viewName) > i;
        return (
          <button key={s.id} className={'side-item' + (active ? ' active' : '')} onClick={() => setViewName(s.id)}>
            <span
              style={{
                width: 20,
                height: 20,
                borderRadius: 4,
                display: 'grid',
                placeItems: 'center',
                background: active ? 'var(--qe-sage)' : done ? 'rgba(125,161,149,0.35)' : 'rgba(255,251,242,0.08)',
                color: active ? 'var(--qe-teal-ink)' : done ? 'var(--qe-cream-warm)' : 'rgba(255,251,242,0.6)',
                fontSize: 11,
                fontWeight: 600,
                fontFamily: 'var(--qe-font-mono)',
                flexShrink: 0,
              }}
            >
              {done ? '✓' : i + 1}
            </span>
            <span>{s.label}</span>
            <span className='count'>{s.note}</span>
          </button>
        );
      })}

      <div className='side-divider' />

      <div className='section-label'>Recent inputs</div>
      {sessions.map((s) => (
        <button key={s.id} className='side-item mini'>
          <span className={'dot ' + s.dot} />
          <span style={{flex: 1, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap'}}>{s.name}</span>
          <span style={{fontSize: 10, color: 'rgba(255,251,242,0.35)'}}>{s.note}</span>
        </button>
      ))}

      <div className='side-divider' />

      <button className='side-item'>
        <Icon name='plus' size={14} />
        <span>New session</span>
      </button>
      <button className='side-item'>
        <Icon name='folder' size={14} />
        <span>All projects</span>
        <span className='count'>14</span>
      </button>
      <button className='side-item'>
        <Icon name='book' size={14} />
        <span>Prompt templates</span>
      </button>

      <div className='sidebar-footer'>
        <span
          style={{
            display: 'inline-block',
            width: 6,
            height: 6,
            borderRadius: '50%',
            background: 'var(--qe-sage)',
          }}
        />
        <span>sketchspark-v3.2 · online</span>
      </div>
    </aside>
  );
}

Object.assign(window, {Chrome, Sidebar, Icon, Icons});
