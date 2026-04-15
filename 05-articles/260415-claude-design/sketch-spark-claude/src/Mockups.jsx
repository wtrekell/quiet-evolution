// Analytics dashboard "generated" mockups — 4 strategies
// Each is a self-contained SVG at 1440x900 aspect, scales to container.
// Rendered inside a browser frame.

function MockFrame({children, style = {}, showChrome = true}) {
  return (
    <div
      style={{
        background: 'rgb(255,254,250)',
        borderRadius: 8,
        overflow: 'hidden',
        boxShadow: '0 1px 2px rgba(34,60,74,0.08)',
        border: '1px solid rgba(34,60,74,0.08)',
        ...style,
      }}
    >
      {showChrome && (
        <div
          style={{
            height: 22,
            background: 'rgb(244,240,232)',
            borderBottom: '1px solid rgba(34,60,74,0.08)',
            display: 'flex',
            alignItems: 'center',
            gap: 5,
            padding: '0 8px',
          }}
        >
          <span style={{width: 8, height: 8, borderRadius: '50%', background: '#E06F5A'}} />
          <span style={{width: 8, height: 8, borderRadius: '50%', background: '#E8C56A'}} />
          <span style={{width: 8, height: 8, borderRadius: '50%', background: '#7DA195'}} />
          <span style={{flex: 1}} />
          <span
            style={{
              fontSize: 9,
              fontFamily: 'var(--qe-font-mono)',
              color: 'rgb(99,99,99)',
            }}
          >
            acme-analytics.com
          </span>
          <span style={{flex: 1}} />
        </div>
      )}
      {children}
    </div>
  );
}

// Shared palette for mockups
const M = {
  bg: 'rgb(255,254,250)',
  ink: 'rgb(58,58,58)',
  inkSoft: 'rgb(130,130,130)',
  line: 'rgb(220,216,208)',
  teal: 'rgb(70,117,140)',
  tealSoft: 'rgb(205,221,228)',
  sage: 'rgb(125,161,149)',
  sageSoft: 'rgb(210,223,217)',
  cedar: 'rgb(178,83,52)',
  cedarSoft: 'rgb(229,196,182)',
  sun: 'rgb(249,226,175)',
  pac: 'rgb(110,159,170)',
};

// ── Strategy 1: Faithful ─────────────────────────────
// Literal interpretation of a "metrics + chart + table" sketch.
function DashFaithful() {
  return (
    <svg
      viewBox='0 0 1440 860'
      xmlns='http://www.w3.org/2000/svg'
      style={{display: 'block', width: '100%', height: 'auto'}}
    >
      {/* canvas */}
      <rect width='1440' height='860' fill={M.bg} />
      {/* top nav */}
      <rect x='0' y='0' width='1440' height='56' fill={M.bg} />
      <line x1='0' y1='56' x2='1440' y2='56' stroke={M.line} />
      <rect x='32' y='20' width='14' height='14' rx='3' fill={M.teal} />
      <rect x='54' y='22' width='80' height='10' rx='2' fill={M.ink} />
      <rect x='200' y='22' width='50' height='10' rx='2' fill={M.inkSoft} />
      <rect x='270' y='22' width='60' height='10' rx='2' fill={M.teal} />
      <rect x='350' y='22' width='44' height='10' rx='2' fill={M.inkSoft} />
      <rect x='1340' y='16' width='24' height='24' rx='12' fill={M.sage} />
      {/* page title */}
      <rect x='32' y='88' width='220' height='20' rx='3' fill={M.ink} />
      <rect x='32' y='116' width='360' height='8' rx='2' fill={M.inkSoft} />
      {/* period chips */}
      <rect x='1200' y='90' width='64' height='24' rx='4' fill='none' stroke={M.line} />
      <rect x='1210' y='99' width='44' height='6' rx='2' fill={M.inkSoft} />
      <rect x='1272' y='90' width='64' height='24' rx='4' fill={M.teal} />
      <rect x='1282' y='99' width='44' height='6' rx='2' fill={M.bg} />
      <rect x='1344' y='90' width='64' height='24' rx='4' fill='none' stroke={M.line} />
      <rect x='1354' y='99' width='44' height='6' rx='2' fill={M.inkSoft} />

      {/* 4 KPI cards */}
      {[0, 1, 2, 3].map((i) => (
        <g key={i} transform={`translate(${32 + i * 346}, 150)`}>
          <rect width='326' height='120' rx='6' fill={M.bg} stroke={M.line} />
          <rect x='20' y='22' width='90' height='8' rx='2' fill={M.inkSoft} />
          <rect x='20' y='44' width='140' height='22' rx='3' fill={M.ink} />
          <rect x='20' y='80' width='40' height='8' rx='2' fill={i === 2 ? M.cedar : M.sage} />
          <rect x='64' y='80' width='80' height='8' rx='2' fill={M.inkSoft} />
          {/* sparkline */}
          <polyline
            points='200,90 220,80 240,84 260,70 280,78 300,60 306,64'
            fill='none'
            stroke={i === 2 ? M.cedar : M.teal}
            strokeWidth='2'
          />
        </g>
      ))}

      {/* big chart */}
      <g transform='translate(32, 294)'>
        <rect width='900' height='324' rx='6' fill={M.bg} stroke={M.line} />
        <rect x='20' y='20' width='180' height='12' rx='2' fill={M.ink} />
        <rect x='20' y='40' width='220' height='8' rx='2' fill={M.inkSoft} />
        {/* legend */}
        <circle cx='760' cy='30' r='4' fill={M.teal} />
        <rect x='770' y='26' width='40' height='8' rx='2' fill={M.inkSoft} />
        <circle cx='820' cy='30' r='4' fill={M.cedar} />
        <rect x='830' y='26' width='40' height='8' rx='2' fill={M.inkSoft} />
        {/* grid */}
        {[0, 1, 2, 3, 4].map((i) => (
          <line key={i} x1='40' y1={90 + i * 42} x2='880' y2={90 + i * 42} stroke={M.line} strokeDasharray='2 3' />
        ))}
        {/* area series */}
        <path
          d='M 40 240 L 110 210 L 180 220 L 250 170 L 320 180 L 390 130 L 460 150 L 530 120 L 600 140 L 670 100 L 740 115 L 810 80 L 880 95 L 880 280 L 40 280 Z'
          fill={M.tealSoft}
          opacity='0.7'
        />
        <path
          d='M 40 240 L 110 210 L 180 220 L 250 170 L 320 180 L 390 130 L 460 150 L 530 120 L 600 140 L 670 100 L 740 115 L 810 80 L 880 95'
          fill='none'
          stroke={M.teal}
          strokeWidth='2.5'
        />
        <path
          d='M 40 260 L 110 250 L 180 240 L 250 230 L 320 235 L 390 215 L 460 225 L 530 200 L 600 210 L 670 180 L 740 190 L 810 160 L 880 170'
          fill='none'
          stroke={M.cedar}
          strokeWidth='2'
        />
        {/* x labels */}
        {['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'].map((d, i) => (
          <text key={i} x={40 + i * 140} y='312' fontSize='9' fill={M.inkSoft} fontFamily='Fira Sans'>
            {d}
          </text>
        ))}
      </g>

      {/* side chart */}
      <g transform='translate(952, 294)'>
        <rect width='456' height='324' rx='6' fill={M.bg} stroke={M.line} />
        <rect x='20' y='20' width='140' height='12' rx='2' fill={M.ink} />
        <rect x='20' y='40' width='200' height='8' rx='2' fill={M.inkSoft} />
        {/* donut */}
        <g transform='translate(228, 170)'>
          <circle r='72' fill='none' stroke={M.line} strokeWidth='20' />
          <circle
            r='72'
            fill='none'
            stroke={M.teal}
            strokeWidth='20'
            strokeDasharray='180 452'
            transform='rotate(-90)'
          />
          <circle
            r='72'
            fill='none'
            stroke={M.sage}
            strokeWidth='20'
            strokeDasharray='120 452'
            transform='rotate(60)'
          />
          <circle
            r='72'
            fill='none'
            stroke={M.cedar}
            strokeWidth='20'
            strokeDasharray='70 452'
            transform='rotate(185)'
          />
          <text textAnchor='middle' dy='-4' fontSize='20' fontWeight='600' fill={M.ink} fontFamily='Fira Sans'>
            48.2k
          </text>
          <text textAnchor='middle' dy='14' fontSize='9' fill={M.inkSoft} fontFamily='Fira Sans'>
            total events
          </text>
        </g>
        {/* legend */}
        {[
          {c: M.teal, l: 'Web'},
          {c: M.sage, l: 'Mobile'},
          {c: M.cedar, l: 'API'},
        ].map((row, i) => (
          <g key={i} transform={`translate(30, ${280 + i * 14})`}>
            <rect width='8' height='8' rx='2' fill={row.c} />
            <text x='14' y='7' fontSize='9' fill={M.inkSoft} fontFamily='Fira Sans'>
              {row.l}
            </text>
          </g>
        ))}
      </g>

      {/* table */}
      <g transform='translate(32, 642)'>
        <rect width='1376' height='190' rx='6' fill={M.bg} stroke={M.line} />
        <rect x='20' y='20' width='180' height='12' rx='2' fill={M.ink} />
        <line x1='20' y1='54' x2='1356' y2='54' stroke={M.line} />
        {['Source', 'Sessions', 'Conv.', 'Revenue', 'Change'].map((h, i) => (
          <rect key={i} x={20 + i * 268} y='38' width='60' height='8' rx='2' fill={M.inkSoft} />
        ))}
        {[0, 1, 2, 3, 4].map((r) => (
          <g key={r} transform={`translate(0, ${70 + r * 24})`}>
            <rect x='20' y='0' width='120' height='8' rx='2' fill={M.ink} />
            <rect x='288' y='0' width='60' height='8' rx='2' fill={M.inkSoft} />
            <rect x='556' y='0' width='40' height='8' rx='2' fill={M.inkSoft} />
            <rect x='824' y='0' width='80' height='8' rx='2' fill={M.inkSoft} />
            <rect x='1092' y='0' width='40' height='8' rx='2' fill={r === 2 ? M.cedar : M.sage} />
          </g>
        ))}
      </g>
    </svg>
  );
}

// ── Strategy 2: Grid ─────────────────────────────────
// Structured 12-column grid, everything snapped.
function DashGrid() {
  return (
    <svg
      viewBox='0 0 1440 860'
      xmlns='http://www.w3.org/2000/svg'
      style={{display: 'block', width: '100%', height: 'auto'}}
    >
      <rect width='1440' height='860' fill={M.bg} />
      {/* left rail */}
      <rect x='0' y='0' width='72' height='860' fill='rgb(244,240,232)' />
      <rect x='26' y='24' width='20' height='20' rx='4' fill={M.teal} />
      {[0, 1, 2, 3, 4, 5].map((i) => (
        <rect
          key={i}
          x='24'
          y={80 + i * 44}
          width='24'
          height='24'
          rx='4'
          fill={i === 1 ? M.teal : 'none'}
          stroke={i === 1 ? 'none' : M.inkSoft}
        />
      ))}
      {/* top bar */}
      <rect x='72' y='0' width='1368' height='52' fill={M.bg} />
      <line x1='72' y1='52' x2='1440' y2='52' stroke={M.line} />
      <rect x='100' y='20' width='220' height='10' rx='2' fill={M.ink} />
      <rect x='1208' y='16' width='140' height='22' rx='4' fill={M.tealSoft} />
      <rect x='1358' y='16' width='56' height='22' rx='11' fill={M.teal} />

      {/* grid of 8 equal cards */}
      {[0, 1, 2, 3].map((i) => (
        <g key={i} transform={`translate(${100 + i * 326}, 84)`}>
          <rect width='306' height='120' rx='4' fill={M.bg} stroke={M.line} />
          <rect x='18' y='20' width='88' height='8' rx='2' fill={M.inkSoft} />
          <rect x='18' y='38' width='140' height='24' rx='3' fill={M.ink} />
          <rect x='18' y='76' width='270' height='28' rx='3' fill={[M.tealSoft, M.sageSoft, M.cedarSoft, M.sun][i]} />
        </g>
      ))}

      {/* 2x2 big charts */}
      {[0, 1].map((col) =>
        [0, 1].map((row) => (
          <g key={col + '-' + row} transform={`translate(${100 + col * 676}, ${224 + row * 296})`}>
            <rect width='656' height='276' rx='4' fill={M.bg} stroke={M.line} />
            <rect x='20' y='20' width='160' height='10' rx='2' fill={M.ink} />
            <rect x='20' y='40' width='220' height='8' rx='2' fill={M.inkSoft} />
            {/* bars */}
            {col + row === 0 && (
              <g transform='translate(20,70)'>
                {[60, 100, 80, 140, 120, 170, 150, 190, 210, 180, 230, 250].map((h, i) => (
                  <rect
                    key={i}
                    x={i * 50}
                    y={190 - h}
                    width='34'
                    height={h}
                    rx='2'
                    fill={i % 3 === 1 ? M.cedar : M.teal}
                    opacity={0.88}
                  />
                ))}
              </g>
            )}
            {col + row === 1 && col === 1 && (
              <g transform='translate(20,70)'>
                <path
                  d='M 0 180 L 60 160 L 120 140 L 180 150 L 240 110 L 300 130 L 360 80 L 420 90 L 480 60 L 540 70 L 600 40'
                  fill='none'
                  stroke={M.teal}
                  strokeWidth='2.5'
                />
                <path
                  d='M 0 180 L 60 160 L 120 140 L 180 150 L 240 110 L 300 130 L 360 80 L 420 90 L 480 60 L 540 70 L 600 40 L 600 200 L 0 200 Z'
                  fill={M.tealSoft}
                  opacity='0.5'
                />
              </g>
            )}
            {col === 0 && row === 1 && (
              <g transform='translate(260, 160)'>
                <circle r='70' fill='none' stroke={M.line} strokeWidth='16' />
                <circle r='70' fill='none' stroke={M.sage} strokeWidth='16' strokeDasharray='200 440' />
                <circle
                  r='70'
                  fill='none'
                  stroke={M.cedar}
                  strokeWidth='16'
                  strokeDasharray='90 440'
                  transform='rotate(163)'
                />
              </g>
            )}
            {col === 1 && row === 0 && (
              <g transform='translate(20,70)'>
                {[0, 1, 2, 3, 4, 5].map((i) => (
                  <g key={i} transform={`translate(0, ${i * 28})`}>
                    <rect y='4' width='120' height='6' rx='2' fill={M.ink} />
                    <rect
                      x='140'
                      y='2'
                      width={120 + i * 40}
                      height='10'
                      rx='3'
                      fill={i === 2 ? M.cedar : M.teal}
                      opacity='0.85'
                    />
                    <rect x={280 + i * 40} y='4' width='40' height='6' rx='2' fill={M.inkSoft} />
                  </g>
                ))}
              </g>
            )}
          </g>
        )),
      )}

      {/* bottom row: 4 small */}
      {[0, 1, 2, 3].map((i) => (
        <g key={i} transform={`translate(${100 + i * 326}, 800)`}>
          <rect width='306' height='48' rx='4' fill={M.bg} stroke={M.line} />
          <rect x='16' y='16' width='10' height='16' rx='2' fill={[M.teal, M.sage, M.cedar, M.pac][i]} />
          <rect x='34' y='18' width='120' height='6' rx='2' fill={M.ink} />
          <rect x='34' y='28' width='80' height='6' rx='2' fill={M.inkSoft} />
        </g>
      ))}
    </svg>
  );
}

// ── Strategy 3: Editorial ───────────────────────────
// Asymmetric, magazine-style, big serif numbers.
function DashEditorial() {
  return (
    <svg
      viewBox='0 0 1440 860'
      xmlns='http://www.w3.org/2000/svg'
      style={{display: 'block', width: '100%', height: 'auto'}}
    >
      <rect width='1440' height='860' fill={M.bg} />
      {/* masthead */}
      <line x1='64' y1='52' x2='1376' y2='52' stroke={M.sage} strokeWidth='5' />
      <line x1='64' y1='62' x2='1376' y2='62' stroke={M.sage} strokeWidth='2' />
      <text x='64' y='106' fontFamily='Lora, serif' fontStyle='italic' fontWeight='600' fontSize='44' fill={M.ink}>
        This week
      </text>
      <text x='64' y='138' fontFamily='Fira Sans' fontSize='13' fill={M.inkSoft}>
        Acme Analytics · Mar 14 – Mar 20, 2026
      </text>
      <text
        x='1376'
        y='106'
        textAnchor='end'
        fontFamily='Fira Sans'
        fontSize='11'
        fill={M.inkSoft}
        letterSpacing='0.2em'
      >
        VOL.XII · ISSUE 12
      </text>

      {/* hero */}
      <text x='64' y='260' fontFamily='Lora, serif' fontWeight='700' fontSize='120' fill={M.ink}>
        48.2k
      </text>
      <rect x='380' y='230' width='2' height='44' fill={M.sage} />
      <text
        x='404'
        y='244'
        fontFamily='Fira Sans'
        fontSize='11'
        fill={M.inkSoft}
        letterSpacing='0.12em'
        textDecoration='none'
      >
        SESSIONS
      </text>
      <text x='404' y='270' fontFamily='Lora, serif' fontStyle='italic' fontSize='18' fontWeight='500' fill={M.sage}>
        ↑ 12.4% on week
      </text>

      {/* narrative column */}
      <rect x='64' y='300' width='4' height='64' fill={M.cedar} />
      <text x='80' y='324' fontFamily='Fira Sans' fontSize='13' fill={M.ink}>
        Mobile overtook web on Tuesday
      </text>
      <text x='80' y='344' fontFamily='Fira Sans' fontSize='11' fill={M.inkSoft}>
        for the first time since November.
      </text>
      <text x='80' y='358' fontFamily='Fira Sans' fontSize='11' fill={M.inkSoft}>
        Paid search is flat. Referrals up 3x.
      </text>

      {/* big chart column */}
      <g transform='translate(560, 180)'>
        <text fontFamily='Fira Sans' fontSize='11' fill={M.inkSoft} letterSpacing='0.12em'>
          SESSIONS · HOURLY
        </text>
        <line x1='0' y1='16' x2='816' y2='16' stroke={M.line} />
        <path
          d='M 0 170 L 60 150 L 120 155 L 180 130 L 240 140 L 300 100 L 360 115 L 420 80 L 480 90 L 540 70 L 600 55 L 660 62 L 720 40 L 780 50 L 816 36'
          fill='none'
          stroke={M.teal}
          strokeWidth='3'
        />
        <path
          d='M 0 180 L 60 170 L 120 175 L 180 160 L 240 165 L 300 140 L 360 150 L 420 125 L 480 130 L 540 115 L 600 105 L 660 110 L 720 95 L 780 100 L 816 88'
          fill='none'
          stroke={M.cedar}
          strokeWidth='2'
          strokeDasharray='4 3'
        />
        {/* annotation */}
        <circle cx='600' cy='55' r='5' fill='none' stroke={M.cedar} strokeWidth='2' />
        <line x1='606' y1='55' x2='680' y2='30' stroke={M.cedar} />
        <text x='686' y='34' fontFamily='Lora, serif' fontStyle='italic' fontSize='12' fill={M.cedar}>
          peak · 8:00 pm
        </text>
      </g>

      {/* pull-quote slab */}
      <rect x='64' y='420' width='420' height='160' rx='0' fill='none' stroke={M.sage} strokeWidth='2' />
      <text x='84' y='460' fontFamily='Fira Sans' fontSize='10' fill={M.inkSoft} letterSpacing='0.12em'>
        NOTE OF THE WEEK
      </text>
      <text x='84' y='496' fontFamily='Lora, serif' fontStyle='italic' fontWeight='500' fontSize='20' fill={M.ink}>
        "Retention is up —
      </text>
      <text x='84' y='520' fontFamily='Lora, serif' fontStyle='italic' fontWeight='500' fontSize='20' fill={M.ink}>
        but activation is slipping.
      </text>
      <text x='84' y='544' fontFamily='Lora, serif' fontStyle='italic' fontWeight='500' fontSize='20' fill={M.ink}>
        Worth a second look."
      </text>
      <text x='84' y='568' fontFamily='Fira Sans' fontSize='11' fill={M.inkSoft}>
        — auto-summary, Mon 09:14
      </text>

      {/* right column: three stats */}
      {[
        {k: 'Avg session', v: '4:12', d: '+0:38'},
        {k: 'Conversion', v: '3.8%', d: '−0.2%'},
        {k: 'Revenue', v: '$184k', d: '+$22k'},
      ].map((row, i) => (
        <g key={i} transform={`translate(560, ${420 + i * 54})`}>
          <text fontFamily='Fira Sans' fontSize='11' fill={M.inkSoft} letterSpacing='0.12em'>
            {row.k.toUpperCase()}
          </text>
          <text x='260' fontFamily='Lora, serif' fontWeight='700' fontSize='26' fill={M.ink}>
            {row.v}
          </text>
          <text
            x='400'
            fontFamily='Lora, serif'
            fontStyle='italic'
            fontSize='14'
            fill={row.d.startsWith('−') ? M.cedar : M.sage}
          >
            {row.d}
          </text>
          <line x1='0' y1='32' x2='540' y2='32' stroke={M.line} />
        </g>
      ))}

      {/* editorial full bleed image placeholder */}
      <g transform='translate(1120, 420)'>
        <rect width='256' height='160' rx='2' fill={M.tealSoft} />
        <circle cx='128' cy='80' r='36' fill={M.teal} opacity='0.4' />
        <rect x='0' y='170' width='256' height='8' rx='2' fill={M.ink} />
        <rect x='0' y='184' width='200' height='6' rx='2' fill={M.inkSoft} />
      </g>

      {/* footer table, slim */}
      <line x1='64' y1='720' x2='1376' y2='720' stroke={M.sage} strokeWidth='3' />
      <text x='64' y='744' fontFamily='Fira Sans' fontSize='10' fill={M.inkSoft} letterSpacing='0.12em'>
        TOP SOURCES
      </text>
      {[0, 1, 2, 3, 4].map((r) => (
        <g key={r} transform={`translate(64, ${760 + r * 18})`}>
          <text fontFamily='Fira Sans' fontSize='12' fill={M.ink}>
            {['google.com', 'direct', 'twitter.com', 'mail.google', 'newsletter'][r]}
          </text>
          <text x='480' textAnchor='end' fontFamily='Lora, serif' fontStyle='italic' fontSize='12' fill={M.ink}>
            {['18.4k', '9.2k', '4.1k', '2.8k', '1.6k'][r]}
          </text>
          <rect x='500' y='4' width={280 - r * 40} height='6' rx='3' fill={r < 2 ? M.teal : M.sage} opacity='0.8' />
        </g>
      ))}
    </svg>
  );
}

// ── Strategy 4: Minimal ─────────────────────────────
// Maximum whitespace, core content only.
function DashMinimal() {
  return (
    <svg
      viewBox='0 0 1440 860'
      xmlns='http://www.w3.org/2000/svg'
      style={{display: 'block', width: '100%', height: 'auto'}}
    >
      <rect width='1440' height='860' fill={M.bg} />
      {/* minimal top */}
      <text x='120' y='100' fontFamily='Fira Sans' fontSize='11' fill={M.inkSoft} letterSpacing='0.2em'>
        ACME · THIS WEEK
      </text>
      <text x='1320' y='100' textAnchor='end' fontFamily='Fira Sans' fontSize='11' fill={M.inkSoft}>
        Mar 14 – 20
      </text>

      {/* single hero number */}
      <text x='120' y='260' fontFamily='Fira Sans' fontWeight='500' fontSize='140' fill={M.ink} letterSpacing='-0.03em'>
        48,204
      </text>
      <text x='120' y='296' fontFamily='Fira Sans' fontSize='15' fill={M.inkSoft}>
        sessions — up 12.4% from last week
      </text>

      {/* single clean line chart */}
      <g transform='translate(120, 380)'>
        <line x1='0' y1='200' x2='1200' y2='200' stroke={M.line} />
        <path
          d='M 0 170 L 100 150 L 200 160 L 300 130 L 400 140 L 500 100 L 600 115 L 700 80 L 800 90 L 900 70 L 1000 55 L 1100 62 L 1200 40'
          fill='none'
          stroke={M.teal}
          strokeWidth='2.5'
        />
        {/* dots only at endpoints */}
        <circle cx='0' cy='170' r='3' fill={M.teal} />
        <circle cx='1200' cy='40' r='4' fill={M.teal} />
        <text x='0' y='224' fontFamily='Fira Sans' fontSize='11' fill={M.inkSoft}>
          Mon
        </text>
        <text x='1200' y='224' textAnchor='end' fontFamily='Fira Sans' fontSize='11' fill={M.inkSoft}>
          Sun
        </text>
      </g>

      {/* 3 secondary stats, wide spacing */}
      <line x1='120' y1='700' x2='1320' y2='700' stroke={M.sage} strokeWidth='2' />
      {[
        {k: 'Active users', v: '12.4k'},
        {k: 'Conversion', v: '3.8%'},
        {k: 'Revenue', v: '$184k'},
      ].map((row, i) => (
        <g key={i} transform={`translate(${120 + i * 400}, 740)`}>
          <text fontFamily='Fira Sans' fontSize='11' fill={M.inkSoft} letterSpacing='0.14em'>
            {row.k.toUpperCase()}
          </text>
          <text y='44' fontFamily='Fira Sans' fontWeight='500' fontSize='44' fill={M.ink}>
            {row.v}
          </text>
        </g>
      ))}
    </svg>
  );
}

// Mockup catalog
const MOCKS = {
  faithful: {label: 'Faithful', desc: 'Closest interpretation of your layout', render: DashFaithful},
  grid: {label: 'Grid', desc: 'Structured 12-column system', render: DashGrid},
  editorial: {label: 'Editorial', desc: 'Asymmetric, magazine-style hierarchy', render: DashEditorial},
  minimal: {label: 'Minimal', desc: 'Maximum whitespace, single focal point', render: DashMinimal},
};

Object.assign(window, {MockFrame, DashFaithful, DashGrid, DashEditorial, DashMinimal, MOCKS});
