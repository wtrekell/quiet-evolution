// SketchSpark — Generation progress view
// A distinctive moment: 4 parallel generation streams with live "thinking" log

const {useState: useGenState, useEffect: useGenEffect} = React;

function GenerateView({onDone, goBack, sketch}) {
  const [elapsed, setElapsed] = useGenState(0);
  const [progress, setProgress] = useGenState([0, 0, 0, 0]);
  const strategies = ['Faithful', 'Grid', 'Editorial', 'Minimal'];
  const strategyDescs = [
    'reading spatial layout',
    'snapping to 12-col grid',
    'building hierarchy',
    'reducing elements',
  ];

  useGenEffect(() => {
    const t0 = Date.now();
    const ticker = setInterval(() => {
      const t = (Date.now() - t0) / 1000;
      setElapsed(t);
      // each strategy fills at slightly different speed
      setProgress([Math.min(1, t / 18), Math.min(1, t / 22), Math.min(1, t / 25), Math.min(1, t / 20)]);
      if (t > 26) {
        clearInterval(ticker);
        setTimeout(() => onDone(), 400);
      }
    }, 80);
    return () => clearInterval(ticker);
  }, []);

  const stages = [
    {at: 0.1, label: 'vision pass · identifying elements'},
    {at: 0.3, label: 'hierarchy · detected 4 KPI cards + chart + table'},
    {at: 0.55, label: 'applying design tokens from acme-analytics.json'},
    {at: 0.8, label: 'rendering layout · enforcing WCAG AA contrast'},
    {at: 0.95, label: 'finalizing · touch targets ≥ 44px'},
  ];
  const activeStage = Math.max(...progress.map((p, i) => p));

  return (
    <div style={{display: 'grid', gridTemplateColumns: '1fr 420px', gap: 0, height: '100%'}}>
      {/* LEFT: hero */}
      <div style={{padding: '28px 32px', position: 'relative', overflow: 'hidden'}}>
        <div className='eyebrow'>Step 2 · Generating</div>
        <div
          style={{
            fontFamily: 'var(--qe-font-serif)',
            fontWeight: 700,
            fontSize: 36,
            lineHeight: 1.1,
            letterSpacing: '-0.01em',
            marginTop: 4,
          }}
        >
          Four directions,
          <span style={{fontStyle: 'italic', fontWeight: 500, color: 'var(--qe-teal)'}}> in parallel</span>.
        </div>
        <div style={{color: 'var(--qe-fg-2)', fontSize: 14, marginTop: 8, maxWidth: 560}}>
          Each strategy is an independent model call. They don't talk to each other — the point is divergence, not
          consensus.
        </div>

        {/* quad preview */}
        <div
          style={{
            marginTop: 28,
            display: 'grid',
            gridTemplateColumns: '1fr 1fr',
            gap: 14,
            maxWidth: 640,
          }}
        >
          {strategies.map((s, i) => (
            <GenerationTile key={s} label={s} desc={strategyDescs[i]} progress={progress[i]} variant={i} />
          ))}
        </div>

        {/* elapsed */}
        <div
          style={{marginTop: 22, display: 'flex', alignItems: 'center', gap: 16, color: 'var(--qe-fg-2)', fontSize: 12}}
        >
          <span style={{fontFamily: 'var(--qe-font-mono)', color: 'var(--qe-teal)'}}>
            {elapsed.toFixed(1)}s elapsed
          </span>
          <span>·</span>
          <span>est. 27s total</span>
          <span style={{flex: 1}} />
          <button className='btn btn-ghost' onClick={goBack}>
            <Icon name='close' size={14} /> Cancel
          </button>
        </div>
      </div>

      {/* RIGHT: source + live log */}
      <div
        style={{
          background: 'var(--qe-bg-elev)',
          borderLeft: '1px solid var(--qe-border)',
          padding: 20,
          display: 'flex',
          flexDirection: 'column',
          overflow: 'hidden',
        }}
      >
        <div className='eyebrow' style={{marginBottom: 8}}>
          Your input
        </div>
        <div
          style={{
            background: 'var(--qe-cream-dim)',
            borderRadius: 8,
            border: '1px solid var(--qe-border)',
            aspectRatio: '400/260',
          }}
        >
          <SketchPreview idx={sketch} />
        </div>
        <div
          style={{display: 'flex', alignItems: 'center', gap: 8, marginTop: 10, fontSize: 12, color: 'var(--qe-fg-2)'}}
        >
          <Icon name='file' size={13} />
          <span style={{fontFamily: 'var(--qe-font-mono)'}}>overview.png</span>
          <span>·</span>
          <span>1440 × 900</span>
        </div>

        <div className='eyebrow' style={{marginTop: 22, marginBottom: 8}}>
          Live trace
        </div>
        <div
          style={{
            flex: 1,
            overflow: 'hidden',
            background: 'var(--qe-bg)',
            borderRadius: 8,
            border: '1px solid var(--qe-border)',
            padding: 12,
            fontSize: 11,
            fontFamily: 'var(--qe-font-mono)',
            color: 'var(--qe-fg-2)',
            lineHeight: 1.7,
          }}
        >
          {stages.map((s, i) => {
            const done = activeStage > s.at;
            const on = !done && activeStage > (stages[i - 1]?.at ?? 0);
            return (
              <div
                key={i}
                style={{
                  display: 'flex',
                  gap: 8,
                  opacity: done || on ? 1 : 0.3,
                  color: done ? 'var(--qe-sage-deep)' : on ? 'var(--qe-teal)' : undefined,
                }}
              >
                <span style={{width: 44, flexShrink: 0}}>{done ? '[ok]' : on ? '[...]' : '[  ]'}</span>
                <span>{s.label}</span>
              </div>
            );
          })}
          {activeStage > 0.2 && (
            <div
              style={{marginTop: 12, paddingTop: 10, borderTop: '1px dashed var(--qe-border)', color: 'var(--qe-fg-3)'}}
            >
              <div>&gt; detected: nav · 4 kpi cards · line chart · donut · table</div>
              <div>&gt; reading order: top-down, left-right</div>
              <div>&gt; primary action: inferred (analyze)</div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

function GenerationTile({label, desc, progress, variant}) {
  const done = progress >= 1;
  return (
    <div
      style={{
        borderRadius: 10,
        border: `1px solid ${done ? 'var(--qe-sage)' : 'var(--qe-border)'}`,
        background: 'var(--qe-bg-elev)',
        padding: 14,
        position: 'relative',
        overflow: 'hidden',
        transition: 'border-color 200ms ease',
      }}
    >
      {/* construction-lines decoration */}
      <svg
        width='100%'
        height='100%'
        viewBox='0 0 240 140'
        preserveAspectRatio='none'
        style={{position: 'absolute', inset: 0, opacity: 0.08}}
      >
        {variant === 0 && (
          <>
            <rect x='8' y='8' width='224' height='12' stroke='var(--qe-teal)' fill='none' />
            <rect x='8' y='28' width='50' height='30' stroke='var(--qe-teal)' fill='none' />
            <rect x='64' y='28' width='50' height='30' stroke='var(--qe-teal)' fill='none' />
            <rect x='8' y='64' width='160' height='60' stroke='var(--qe-teal)' fill='none' />
          </>
        )}
        {variant === 1 && (
          <>
            {[0, 1, 2].map((c) =>
              [0, 1].map((r) => (
                <rect
                  key={c + '-' + r}
                  x={8 + c * 76}
                  y={8 + r * 64}
                  width='70'
                  height='58'
                  stroke='var(--qe-teal)'
                  fill='none'
                />
              )),
            )}
          </>
        )}
        {variant === 2 && (
          <>
            <rect x='8' y='8' width='160' height='14' stroke='var(--qe-teal)' fill='none' />
            <rect x='8' y='30' width='100' height='80' stroke='var(--qe-teal)' fill='none' />
            <rect x='120' y='30' width='112' height='36' stroke='var(--qe-teal)' fill='none' />
            <rect x='120' y='74' width='112' height='36' stroke='var(--qe-teal)' fill='none' />
          </>
        )}
        {variant === 3 && (
          <>
            <line x1='20' y1='60' x2='220' y2='60' stroke='var(--qe-teal)' strokeWidth='2' />
            <circle cx='120' cy='60' r='30' stroke='var(--qe-teal)' fill='none' />
          </>
        )}
      </svg>

      <div style={{position: 'relative', zIndex: 1}}>
        <div style={{display: 'flex', alignItems: 'center', justifyContent: 'space-between'}}>
          <div style={{fontSize: 13, fontWeight: 600}}>{label}</div>
          <div
            style={{
              fontSize: 10,
              fontFamily: 'var(--qe-font-mono)',
              color: done ? 'var(--qe-sage-deep)' : 'var(--qe-teal)',
            }}
          >
            {done ? 'ready' : `${Math.round(progress * 100)}%`}
          </div>
        </div>
        <div style={{fontSize: 11, color: 'var(--qe-fg-2)', marginTop: 2}}>{desc}</div>

        {/* progress bar */}
        <div
          style={{
            marginTop: 14,
            height: 4,
            background: 'var(--qe-border)',
            borderRadius: 2,
            overflow: 'hidden',
          }}
        >
          <div
            style={{
              width: `${progress * 100}%`,
              height: '100%',
              background: done ? 'var(--qe-sage)' : 'var(--qe-teal)',
              transition: 'width 150ms linear, background 250ms ease',
            }}
          />
        </div>

        {/* shimmer-ish construction progress */}
        <div
          style={{
            marginTop: 14,
            height: 52,
            background: 'var(--qe-cream-dim)',
            borderRadius: 4,
            position: 'relative',
            overflow: 'hidden',
          }}
        >
          <div
            style={{
              position: 'absolute',
              inset: 0,
              width: `${progress * 100}%`,
              background: `linear-gradient(90deg, ${done ? 'var(--qe-sage-soft)' : 'var(--qe-teal-soft)'} 0%, transparent 100%)`,
              transition: 'width 200ms linear',
            }}
          />
          {/* tiny element placeholders */}
          <svg
            width='100%'
            height='100%'
            viewBox='0 0 220 52'
            preserveAspectRatio='none'
            style={{position: 'absolute', inset: 0}}
          >
            {progress > 0.3 && <rect x='6' y='6' width='60' height='8' fill='var(--qe-teal)' opacity={0.7} />}
            {progress > 0.45 && <rect x='6' y='20' width='100' height='6' fill='var(--qe-ink-soft)' opacity={0.4} />}
            {progress > 0.6 && (
              <rect x='6' y='32' width='80' height='14' fill={done ? 'var(--qe-sage)' : 'var(--qe-teal-soft)'} />
            )}
            {progress > 0.7 && (
              <rect x='90' y='32' width='60' height='14' fill={done ? 'var(--qe-cedar-soft)' : 'var(--qe-cream-dim)'} />
            )}
            {progress > 0.85 && (
              <rect x='156' y='32' width='58' height='14' fill={done ? 'var(--qe-sage-soft)' : 'var(--qe-cream-dim)'} />
            )}
          </svg>
        </div>
      </div>
    </div>
  );
}

Object.assign(window, {GenerateView});
