// SketchSpark — Upload + Generation views
const {useState, useEffect, useRef} = React;

// ── Input / Upload ──────────────────────────────
function InputView({onStart, sketch, setSketch}) {
  const [drag, setDrag] = useState(false);
  return (
    <div
      style={{display: 'grid', gridTemplateColumns: '1fr 360px', gap: 24, padding: '24px 28px 28px', height: '100%'}}
    >
      {/* LEFT: drop */}
      <div>
        <div className='eyebrow' style={{marginBottom: 8}}>
          Step 1 · Input
        </div>
        <div
          style={{
            fontFamily: 'var(--qe-font-serif)',
            fontWeight: 700,
            fontSize: 32,
            lineHeight: 1.1,
            color: 'var(--qe-fg-1)',
            letterSpacing: '-0.01em',
          }}
        >
          Drop an image of what you have{' '}
          <span style={{fontStyle: 'italic', fontWeight: 500, color: 'var(--qe-teal)'}}>in mind</span>.
        </div>
        <div style={{marginTop: 10, color: 'var(--qe-fg-2)', fontSize: 14, maxWidth: 620}}>
          A wireframe, a screenshot, a photo of a napkin sketch — anything rectangular counts. SketchSpark reads the
          spatial intent, not the fidelity.
        </div>

        <div
          onDragEnter={(e) => {
            e.preventDefault();
            setDrag(true);
          }}
          onDragOver={(e) => {
            e.preventDefault();
            setDrag(true);
          }}
          onDragLeave={() => setDrag(false)}
          onDrop={(e) => {
            e.preventDefault();
            setDrag(false);
          }}
          style={{
            marginTop: 20,
            height: 380,
            borderRadius: 14,
            border: `2px dashed ${drag ? 'var(--qe-cedar)' : 'var(--qe-sage)'}`,
            background: drag ? 'rgba(178,83,52,0.05)' : 'var(--qe-bg-elev)',
            display: 'grid',
            placeItems: 'center',
            transition: 'border-color 120ms ease, background 120ms ease',
            position: 'relative',
            overflow: 'hidden',
          }}
        >
          {/* decorative construction lines */}
          <svg
            width='100%'
            height='100%'
            viewBox='0 0 800 380'
            preserveAspectRatio='none'
            style={{position: 'absolute', inset: 0, opacity: 0.12, pointerEvents: 'none'}}
          >
            <circle cx='140' cy='190' r='100' stroke='var(--qe-teal)' strokeWidth='1.5' fill='none' />
            <circle cx='660' cy='190' r='100' stroke='var(--qe-sage)' strokeWidth='1.5' fill='none' />
            <line x1='0' y1='60' x2='800' y2='60' stroke='var(--qe-teal)' strokeWidth='1' />
            <line x1='0' y1='320' x2='800' y2='320' stroke='var(--qe-teal)' strokeWidth='1' />
          </svg>
          <div style={{textAlign: 'center', zIndex: 1}}>
            <div
              style={{
                width: 56,
                height: 56,
                borderRadius: 12,
                background: 'var(--qe-teal-soft)',
                display: 'grid',
                placeItems: 'center',
                margin: '0 auto',
                color: 'var(--qe-teal-dark)',
              }}
            >
              <Icon name='upload' size={26} />
            </div>
            <div style={{marginTop: 14, fontSize: 17, fontWeight: 500}}>Drop a PNG or SVG here</div>
            <div style={{color: 'var(--qe-fg-2)', fontSize: 13, marginTop: 4}}>
              or <span className='qe-link'>browse your files</span>· <span className='qe-link'>import from Figma</span>
            </div>
            <div style={{marginTop: 16, display: 'flex', gap: 8, justifyContent: 'center'}}>
              <span className='chip ghost'>PNG</span>
              <span className='chip ghost'>SVG</span>
              <span className='chip ghost'>≤ 10 MB</span>
            </div>
          </div>
        </div>

        {/* recent / example */}
        <div style={{marginTop: 22}}>
          <div className='eyebrow' style={{marginBottom: 10}}>
            Or pick up where you left off
          </div>
          <div style={{display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 12}}>
            {['overview.png', 'billing-flow.png', 'napkin-sketch.jpg'].map((n, i) => (
              <button
                key={n}
                onClick={() => {
                  setSketch(i);
                }}
                style={{
                  border: `1px solid ${sketch === i ? 'var(--qe-teal)' : 'var(--qe-border)'}`,
                  borderRadius: 8,
                  background: 'var(--qe-bg-elev)',
                  padding: 10,
                  textAlign: 'left',
                  cursor: 'pointer',
                  boxShadow: sketch === i ? '0 0 0 3px var(--qe-focus-ring)' : 'none',
                }}
              >
                <div
                  style={{
                    height: 88,
                    background: 'var(--qe-cream-dim)',
                    borderRadius: 4,
                    position: 'relative',
                    overflow: 'hidden',
                  }}
                >
                  <SketchPreview idx={i} tiny />
                </div>
                <div style={{marginTop: 8, fontSize: 12, fontFamily: 'var(--qe-font-mono)', color: 'var(--qe-fg-1)'}}>
                  {n}
                </div>
                <div style={{fontSize: 11, color: 'var(--qe-fg-3)'}}>
                  {['48 KB · 1440×900', '128 KB · 375×812', '1.1 MB · 3024×4032'][i]}
                </div>
              </button>
            ))}
          </div>
        </div>
      </div>

      {/* RIGHT: config */}
      <div
        style={{
          background: 'var(--qe-bg-elev)',
          border: '1px solid var(--qe-border)',
          borderRadius: 10,
          padding: 18,
          height: 'fit-content',
        }}
      >
        <div style={{display: 'flex', alignItems: 'center', gap: 8}}>
          <Icon name='sliders' size={14} />
          <div style={{fontSize: 13, fontWeight: 600}}>Generation settings</div>
        </div>
        <div style={{height: 1, background: 'var(--qe-border)', margin: '12px -18px'}} />

        <Field label='Platform'>
          <Segmented
            options={[
              {v: 'web', l: 'Web'},
              {v: 'ios', l: 'iOS'},
              {v: 'android', l: 'Android'},
            ]}
            value='web'
          />
        </Field>
        <Field label='Options'>
          <div style={{display: 'flex', gap: 6}}>
            {[1, 2, 3, 4].map((n) => (
              <button
                key={n}
                className='btn btn-outline'
                style={{
                  padding: '6px 0',
                  flex: 1,
                  fontSize: 12,
                  background: n === 4 ? 'var(--qe-teal)' : 'var(--qe-bg-elev)',
                  color: n === 4 ? 'var(--qe-cream-warm)' : 'var(--qe-fg-1)',
                  borderColor: n === 4 ? 'var(--qe-teal-dark)' : 'var(--qe-border)',
                }}
              >
                {n}
              </button>
            ))}
          </div>
        </Field>
        <Field label='Layout strategies'>
          <div style={{display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 6}}>
            {['Faithful', 'Grid', 'Editorial', 'Minimal'].map((s, i) => (
              <label
                key={s}
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: 8,
                  padding: '6px 8px',
                  fontSize: 12,
                  border: '1px solid var(--qe-border)',
                  borderRadius: 6,
                  background: 'var(--qe-bg)',
                }}
              >
                <span
                  style={{
                    width: 14,
                    height: 14,
                    borderRadius: 3,
                    background: 'var(--qe-teal)',
                    display: 'grid',
                    placeItems: 'center',
                    color: 'var(--qe-cream-warm)',
                    fontSize: 10,
                  }}
                >
                  ✓
                </span>
                {s}
              </label>
            ))}
          </div>
        </Field>
        <Field label='Design tokens'>
          <div
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: 8,
              padding: '8px 10px',
              background: 'var(--qe-bg)',
              border: '1px solid var(--qe-border)',
              borderRadius: 6,
              fontSize: 12,
              fontFamily: 'var(--qe-font-mono)',
            }}
          >
            <span style={{width: 10, height: 10, borderRadius: 2, background: 'var(--qe-teal)'}} />
            <span style={{width: 10, height: 10, borderRadius: 2, background: 'var(--qe-sage)'}} />
            <span style={{width: 10, height: 10, borderRadius: 2, background: 'var(--qe-cedar)'}} />
            <span style={{marginLeft: 6}}>acme-analytics.json</span>
            <span style={{marginLeft: 'auto', color: 'var(--qe-sage-deep)', fontSize: 10}}>linked</span>
          </div>
        </Field>
        <Field label='Accessibility'>
          <div style={{display: 'flex', gap: 6}}>
            {['AA', 'AAA'].map((l) => (
              <span
                key={l}
                className='chip'
                style={{
                  background: l === 'AA' ? 'var(--qe-sage-soft)' : 'transparent',
                  color: l === 'AA' ? 'var(--qe-sage-deep)' : 'var(--qe-fg-2)',
                  border: l === 'AAA' ? '1px solid var(--qe-border)' : 'none',
                }}
              >
                WCAG {l} {l === 'AA' && '✓'}
              </span>
            ))}
          </div>
        </Field>
        <Field
          label='Creativity'
          sub={<span style={{fontFamily: 'var(--qe-font-mono)', fontSize: 11, color: 'var(--qe-teal)'}}>0.7</span>}
        >
          <div style={{height: 4, background: 'var(--qe-border)', borderRadius: 2, position: 'relative'}}>
            <div
              style={{
                position: 'absolute',
                left: 0,
                top: 0,
                bottom: 0,
                width: '70%',
                background: 'var(--qe-teal)',
                borderRadius: 2,
              }}
            />
            <div
              style={{
                position: 'absolute',
                left: '70%',
                top: -4,
                width: 12,
                height: 12,
                background: 'var(--qe-bg-elev)',
                border: '2px solid var(--qe-teal)',
                borderRadius: 6,
                transform: 'translateX(-6px)',
              }}
            />
          </div>
        </Field>

        <div style={{marginTop: 18, display: 'flex', gap: 8}}>
          <button className='btn btn-primary' style={{flex: 1, justifyContent: 'center'}} onClick={onStart}>
            <Icon name='sparkle' size={14} /> Generate 4 options <span className='kbd'>⌘⏎</span>
          </button>
        </div>
        <div style={{marginTop: 10, fontSize: 11, color: 'var(--qe-fg-3)', textAlign: 'center'}}>
          Typically takes 18–32s · runs on sketchspark-v3.2
        </div>
      </div>
    </div>
  );
}

function Field({label, sub, children}) {
  return (
    <div style={{marginTop: 14}}>
      <div
        style={{
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          marginBottom: 6,
        }}
      >
        <div style={{fontSize: 11, color: 'var(--qe-fg-2)', textTransform: 'uppercase', letterSpacing: '0.1em'}}>
          {label}
        </div>
        {sub}
      </div>
      {children}
    </div>
  );
}
function Segmented({options, value, onChange}) {
  return (
    <div className='toolbar-grp' style={{width: '100%', display: 'flex'}}>
      {options.map((o) => (
        <button
          key={o.v}
          className={'tb' + (o.v === value ? ' active' : '')}
          style={{flex: 1, justifyContent: 'center'}}
        >
          {o.l}
        </button>
      ))}
    </div>
  );
}

// ── Sketch preview (the user's input) ──────────────
// A crude wireframe of a dashboard — what a designer would upload
function SketchPreview({idx = 0, tiny = false}) {
  const stroke = tiny ? 1.2 : 2;
  return (
    <svg
      viewBox='0 0 400 260'
      xmlns='http://www.w3.org/2000/svg'
      style={{display: 'block', width: '100%', height: '100%'}}
    >
      <rect width='400' height='260' fill='rgb(255,254,250)' />
      <g stroke='rgb(58,58,58)' strokeWidth={stroke} fill='none'>
        {/* top bar */}
        <rect x='16' y='14' width='368' height='24' rx='3' />
        <circle cx='32' cy='26' r='5' />
        <line x1='64' y1='26' x2='120' y2='26' />
        <line x1='140' y1='26' x2='180' y2='26' />
        {/* 4 kpi cards */}
        {[0, 1, 2, 3].map((i) => (
          <g key={i}>
            <rect x={16 + i * 92} y='52' width='84' height='46' rx='3' />
            <line x1={26 + i * 92} y1='64' x2={60 + i * 92} y2='64' />
            <line x1={26 + i * 92} y1='78' x2={80 + i * 92} y2='78' strokeWidth={stroke * 1.4} />
          </g>
        ))}
        {/* big chart */}
        <rect x='16' y='110' width='248' height='110' rx='3' />
        <polyline points='28,200 60,180 92,185 124,160 156,170 188,140 220,150 252,120' />
        {/* side chart */}
        <rect x='272' y='110' width='112' height='110' rx='3' />
        <circle cx='328' cy='165' r='28' />
        {/* text lines */}
        <line x1='16' y1='232' x2='120' y2='232' />
        <line x1='16' y1='242' x2='280' y2='242' />
      </g>
      {idx === 2 && (
        <g fill='rgb(58,58,58)' opacity='0.5'>
          <text x='200' y='252' textAnchor='middle' fontFamily='Lora, serif' fontStyle='italic' fontSize='10'>
            (hand-sketched)
          </text>
        </g>
      )}
    </svg>
  );
}

Object.assign(window, {InputView, SketchPreview, Segmented, Field});
