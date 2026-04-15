// SketchSpark — Results comparison view
// 2x2 grid (default) · featured · filmstrip via tweak

const {useState: useResState} = React;

function ResultsView({onSelect, goBack, sketch, layout = 'grid22', density}) {
  const [selected, setSelected] = useResState(0);
  const [compareMode, setCompareMode] = useResState(false);
  const [compareWith, setCompareWith] = useResState(1);
  const [expanded, setExpanded] = useResState(null);

  const strategies = ['faithful', 'grid', 'editorial', 'minimal'];
  const confidences = [0.92, 0.78, 0.71, 0.84];
  const labels = ['Faithful', 'Card Grid', 'Editorial Stack', 'Minimal Focus'];

  if (compareMode) {
    return (
      <CompareOverlay
        aIdx={selected}
        bIdx={compareWith}
        strategies={strategies}
        labels={labels}
        setA={setSelected}
        setB={setCompareWith}
        onClose={() => setCompareMode(false)}
      />
    );
  }

  return (
    <div style={{padding: '20px 28px 28px', display: 'flex', flexDirection: 'column', gap: 16, minHeight: '100%'}}>
      {/* header */}
      <div style={{display: 'flex', alignItems: 'flex-end', gap: 18}}>
        <div>
          <div className='eyebrow'>Step 3 · Results</div>
          <div
            style={{fontFamily: 'var(--qe-font-serif)', fontWeight: 700, fontSize: 30, lineHeight: 1.1, marginTop: 2}}
          >
            Four directions from{' '}
            <span style={{fontStyle: 'italic', fontWeight: 500, color: 'var(--qe-teal)'}}>one image</span>.
          </div>
          <div style={{color: 'var(--qe-fg-2)', fontSize: 13, marginTop: 4}}>
            Generated in 26.4s · 1440 × 900 web · acme-analytics.json applied · WCAG AA ✓
          </div>
        </div>
        <div style={{flex: 1}} />
        <button className='btn btn-outline' onClick={() => setCompareMode(true)}>
          <Icon name='compare' size={14} /> Compare overlay <span className='kbd'>C</span>
        </button>
        <button className='btn btn-primary' onClick={() => onSelect(selected)} disabled={selected === null}>
          Refine "{labels[selected]}" <Icon name='chevR' size={14} />
        </button>
      </div>

      {/* grid of options */}
      {layout === 'grid22' && (
        <div style={{display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 18}}>
          {strategies.map((s, i) => (
            <OptionCard
              key={s}
              idx={i}
              strategyKey={s}
              label={labels[i]}
              confidence={confidences[i]}
              selected={selected === i}
              onSelect={() => setSelected(i)}
              onExpand={() => setExpanded(i)}
              onRegenerate={() => {}}
            />
          ))}
        </div>
      )}

      {layout === 'featured' && (
        <div style={{display: 'grid', gridTemplateColumns: '1fr 280px', gap: 18}}>
          <OptionCard
            idx={selected}
            strategyKey={strategies[selected]}
            label={labels[selected]}
            confidence={confidences[selected]}
            selected={true}
            big
            onSelect={() => {}}
            onExpand={() => setExpanded(selected)}
            onRegenerate={() => {}}
          />
          <div style={{display: 'flex', flexDirection: 'column', gap: 12}}>
            {strategies.map(
              (s, i) =>
                i !== selected && (
                  <OptionCard
                    key={s}
                    idx={i}
                    strategyKey={s}
                    label={labels[i]}
                    confidence={confidences[i]}
                    selected={false}
                    compact
                    onSelect={() => setSelected(i)}
                    onExpand={() => {}}
                    onRegenerate={() => {}}
                  />
                ),
            )}
          </div>
        </div>
      )}

      {layout === 'filmstrip' && (
        <div style={{display: 'flex', gap: 16, overflowX: 'auto', paddingBottom: 12}}>
          {strategies.map((s, i) => (
            <div key={s} style={{flex: '0 0 620px'}}>
              <OptionCard
                idx={i}
                strategyKey={s}
                label={labels[i]}
                confidence={confidences[i]}
                selected={selected === i}
                onSelect={() => setSelected(i)}
                onExpand={() => setExpanded(i)}
                onRegenerate={() => {}}
              />
            </div>
          ))}
        </div>
      )}

      {/* footer hints */}
      <div
        style={{
          marginTop: 'auto',
          display: 'flex',
          gap: 20,
          fontSize: 12,
          color: 'var(--qe-fg-3)',
          padding: '12px 0',
          borderTop: '1px dashed var(--qe-border)',
        }}
      >
        <span>
          <span
            className='kbd'
            style={{padding: '1px 5px', border: '1px solid var(--qe-border)', borderRadius: 3, fontSize: 10}}
          >
            1–4
          </span>{' '}
          select
        </span>
        <span>
          <span
            className='kbd'
            style={{padding: '1px 5px', border: '1px solid var(--qe-border)', borderRadius: 3, fontSize: 10}}
          >
            C
          </span>{' '}
          compare
        </span>
        <span>
          <span
            className='kbd'
            style={{padding: '1px 5px', border: '1px solid var(--qe-border)', borderRadius: 3, fontSize: 10}}
          >
            R
          </span>{' '}
          regenerate selected
        </span>
        <span>
          <span
            className='kbd'
            style={{padding: '1px 5px', border: '1px solid var(--qe-border)', borderRadius: 3, fontSize: 10}}
          >
            ⏎
          </span>{' '}
          refine
        </span>
        <span style={{flex: 1}} />
        <span>
          sketchspark · v3.2 · <span style={{color: 'var(--qe-sage-deep)'}}>●</span> all 4 options within confidence
          floor
        </span>
      </div>

      {expanded !== null && (
        <ExpandedModal
          idx={expanded}
          strategyKey={strategies[expanded]}
          label={labels[expanded]}
          onClose={() => setExpanded(null)}
          onSelect={() => {
            setSelected(expanded);
            setExpanded(null);
          }}
        />
      )}
    </div>
  );
}

function OptionCard({idx, strategyKey, label, confidence, selected, onSelect, onExpand, onRegenerate, compact, big}) {
  const Mock = MOCKS[strategyKey].render;
  const desc = MOCKS[strategyKey].desc;

  if (compact) {
    return (
      <button
        onClick={onSelect}
        style={{
          padding: 10,
          background: 'var(--qe-bg-elev)',
          border: `1px solid ${selected ? 'var(--qe-teal)' : 'var(--qe-border)'}`,
          borderRadius: 8,
          cursor: 'pointer',
          textAlign: 'left',
          display: 'flex',
          flexDirection: 'column',
          gap: 8,
        }}
      >
        <div
          style={{
            aspectRatio: '1440/860',
            background: 'var(--qe-cream-dim)',
            borderRadius: 4,
            overflow: 'hidden',
          }}
        >
          <MockFrame showChrome={false}>
            <Mock />
          </MockFrame>
        </div>
        <div style={{display: 'flex', alignItems: 'center', justifyContent: 'space-between'}}>
          <span style={{fontSize: 12, fontWeight: 500}}>{label}</span>
          <span style={{fontSize: 11, fontFamily: 'var(--qe-font-mono)', color: 'var(--qe-teal)'}}>
            {Math.round(confidence * 100)}
          </span>
        </div>
      </button>
    );
  }

  return (
    <div
      style={{
        background: 'var(--qe-bg-elev)',
        borderRadius: 10,
        border: `1px solid ${selected ? 'var(--qe-teal)' : 'var(--qe-border)'}`,
        boxShadow: selected ? '0 0 0 3px var(--qe-focus-ring)' : 'none',
        overflow: 'hidden',
        position: 'relative',
        transition: 'border-color 120ms ease, box-shadow 120ms ease',
      }}
    >
      {/* number badge */}
      <div
        style={{
          position: 'absolute',
          top: 12,
          left: 12,
          zIndex: 2,
          width: 26,
          height: 26,
          borderRadius: 6,
          background: selected ? 'var(--qe-teal)' : 'var(--qe-bg-elev)',
          color: selected ? 'var(--qe-cream-warm)' : 'var(--qe-fg-1)',
          border: `1px solid ${selected ? 'var(--qe-teal-dark)' : 'var(--qe-border)'}`,
          display: 'grid',
          placeItems: 'center',
          fontFamily: 'var(--qe-font-mono)',
          fontSize: 12,
          fontWeight: 600,
        }}
      >
        {idx + 1}
      </div>

      {/* canvas */}
      <button
        onClick={onSelect}
        onDoubleClick={onExpand}
        style={{
          display: 'block',
          width: '100%',
          padding: 18,
          background: 'var(--qe-cream-dim)',
          border: 'none',
          cursor: 'pointer',
          aspectRatio: big ? undefined : '1440/900',
        }}
      >
        <MockFrame>
          <Mock />
        </MockFrame>
      </button>

      {/* metadata */}
      <div style={{padding: '14px 16px', borderTop: '1px solid var(--qe-border)'}}>
        <div style={{display: 'flex', alignItems: 'center', gap: 10}}>
          <div
            style={{
              fontFamily: 'var(--qe-font-serif)',
              fontWeight: 600,
              fontSize: 18,
              color: 'var(--qe-fg-1)',
              letterSpacing: '-0.005em',
            }}
          >
            {label}
          </div>
          <span className='chip' style={{textTransform: 'lowercase'}}>
            {strategyKey}
          </span>
          <div style={{flex: 1}} />
          <ConfidenceMeter value={confidence} />
          <button
            className='icon-btn'
            onClick={(e) => {
              e.stopPropagation();
              onRegenerate();
            }}
            title='Regenerate just this option'
          >
            <Icon name='refresh' size={14} />
          </button>
          <button
            className='icon-btn'
            onClick={(e) => {
              e.stopPropagation();
              onExpand();
            }}
            title='Expand'
          >
            <Icon name='eye' size={14} />
          </button>
        </div>
        <div style={{fontSize: 12, color: 'var(--qe-fg-2)', marginTop: 4}}>{desc}</div>

        {/* annotations */}
        <div style={{display: 'flex', gap: 6, marginTop: 10, flexWrap: 'wrap'}}>
          {OPTION_ANNOT[strategyKey].map((a, i) => (
            <span key={i} className='chip ghost' style={{fontSize: 10}}>
              {a}
            </span>
          ))}
        </div>
      </div>
    </div>
  );
}

const OPTION_ANNOT = {
  faithful: ['preserves 4-up KPI row', 'chart sized to input', 'table keeps 5-col order'],
  grid: ['snapped to 12 cols', '8 cards, equal weight', 'bar chart swap'],
  editorial: ['serif hero number', 'asymmetric hierarchy', 'pull-quote summary'],
  minimal: ['single focal metric', 'hides secondary', '1 chart, 3 stats'],
};

function ConfidenceMeter({value}) {
  const pct = Math.round(value * 100);
  const color = pct >= 85 ? 'var(--qe-sage)' : pct >= 70 ? 'var(--qe-teal)' : 'var(--qe-cedar)';
  return (
    <div title={`Confidence ${pct}%`} style={{display: 'flex', alignItems: 'center', gap: 8}}>
      <div
        style={{
          width: 48,
          height: 6,
          borderRadius: 3,
          background: 'var(--qe-border)',
          overflow: 'hidden',
        }}
      >
        <div style={{width: `${pct}%`, height: '100%', background: color}} />
      </div>
      <span
        style={{
          fontSize: 12,
          fontFamily: 'var(--qe-font-mono)',
          color,
          fontVariantNumeric: 'tabular-nums',
          minWidth: 26,
        }}
      >
        {pct}
      </span>
    </div>
  );
}

// ── Compare overlay ──────────────────────────────────
// Distinctive moment: slider-wipe + overlay-diff
function CompareOverlay({aIdx, bIdx, strategies, labels, setA, setB, onClose}) {
  const [split, setSplit] = useResState(50);
  const [mode, setMode] = useResState('wipe'); // wipe | overlay | sidebyside
  const MockA = MOCKS[strategies[aIdx]].render;
  const MockB = MOCKS[strategies[bIdx]].render;

  return (
    <div style={{padding: 20, display: 'flex', flexDirection: 'column', gap: 12, height: '100%'}}>
      <div style={{display: 'flex', alignItems: 'center', gap: 12}}>
        <div className='eyebrow'>Compare</div>
        <div style={{fontFamily: 'var(--qe-font-serif)', fontWeight: 700, fontStyle: 'italic', fontSize: 20}}>
          {labels[aIdx]} <span style={{color: 'var(--qe-fg-3)', fontStyle: 'normal'}}>vs</span> {labels[bIdx]}
        </div>
        <div style={{flex: 1}} />
        <div className='toolbar-grp'>
          {[
            ['wipe', 'Wipe'],
            ['overlay', 'Overlay'],
            ['sidebyside', 'Side-by-side'],
          ].map(([v, l]) => (
            <button key={v} className={'tb' + (mode === v ? ' active' : '')} onClick={() => setMode(v)}>
              {l}
            </button>
          ))}
        </div>
        <button className='btn btn-ghost' onClick={onClose}>
          <Icon name='close' size={14} /> Close
        </button>
      </div>

      <div style={{display: 'grid', gridTemplateColumns: '200px 1fr 200px', gap: 14, alignItems: 'stretch'}}>
        <PickSide label='A' idx={aIdx} strategies={strategies} labels={labels} setIdx={setA} tint='var(--qe-teal)' />
        <div
          style={{
            background: 'var(--qe-bg-elev)',
            border: '1px solid var(--qe-border)',
            borderRadius: 10,
            padding: 14,
          }}
        >
          {mode === 'wipe' && (
            <div
              style={{
                position: 'relative',
                aspectRatio: '1440/860',
                overflow: 'hidden',
                borderRadius: 4,
                border: '1px solid var(--qe-border)',
              }}
            >
              <div style={{position: 'absolute', inset: 0}}>
                <MockFrame showChrome={false}>
                  <MockA />
                </MockFrame>
              </div>
              <div style={{position: 'absolute', inset: 0, clipPath: `inset(0 0 0 ${split}%)`}}>
                <MockFrame showChrome={false}>
                  <MockB />
                </MockFrame>
              </div>
              {/* handle */}
              <div
                style={{
                  position: 'absolute',
                  top: 0,
                  bottom: 0,
                  left: `${split}%`,
                  width: 2,
                  background: 'var(--qe-cedar)',
                  pointerEvents: 'none',
                }}
              >
                <div
                  style={{
                    position: 'absolute',
                    top: '50%',
                    left: '50%',
                    transform: 'translate(-50%,-50%)',
                    width: 32,
                    height: 32,
                    borderRadius: '50%',
                    background: 'var(--qe-cedar)',
                    color: 'var(--qe-cream-warm)',
                    display: 'grid',
                    placeItems: 'center',
                    boxShadow: 'var(--qe-shadow-md)',
                  }}
                >
                  <Icon name='move' size={14} />
                </div>
              </div>
              {/* labels */}
              <div
                style={{
                  position: 'absolute',
                  top: 10,
                  left: 10,
                  background: 'var(--qe-teal)',
                  color: 'var(--qe-cream-warm)',
                  padding: '2px 8px',
                  borderRadius: 3,
                  fontSize: 10,
                  fontFamily: 'var(--qe-font-mono)',
                }}
              >
                A · {labels[aIdx]}
              </div>
              <div
                style={{
                  position: 'absolute',
                  top: 10,
                  right: 10,
                  background: 'var(--qe-cedar)',
                  color: 'var(--qe-cream-warm)',
                  padding: '2px 8px',
                  borderRadius: 3,
                  fontSize: 10,
                  fontFamily: 'var(--qe-font-mono)',
                }}
              >
                B · {labels[bIdx]}
              </div>
              {/* invisible drag */}
              <input
                type='range'
                min='0'
                max='100'
                value={split}
                onChange={(e) => setSplit(+e.target.value)}
                style={{position: 'absolute', inset: 0, width: '100%', height: '100%', opacity: 0, cursor: 'ew-resize'}}
              />
            </div>
          )}
          {mode === 'overlay' && (
            <div
              style={{
                position: 'relative',
                aspectRatio: '1440/860',
                overflow: 'hidden',
                borderRadius: 4,
                border: '1px solid var(--qe-border)',
              }}
            >
              <MockFrame showChrome={false}>
                <MockA />
              </MockFrame>
              <div style={{position: 'absolute', inset: 0, mixBlendMode: 'multiply', opacity: 0.5}}>
                <MockFrame showChrome={false}>
                  <MockB />
                </MockFrame>
              </div>
            </div>
          )}
          {mode === 'sidebyside' && (
            <div style={{display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 14}}>
              <div style={{aspectRatio: '1440/860'}}>
                <MockFrame>
                  <MockA />
                </MockFrame>
              </div>
              <div style={{aspectRatio: '1440/860'}}>
                <MockFrame>
                  <MockB />
                </MockFrame>
              </div>
            </div>
          )}
          {mode === 'wipe' && (
            <div
              style={{
                marginTop: 12,
                display: 'flex',
                alignItems: 'center',
                gap: 12,
                fontSize: 12,
                color: 'var(--qe-fg-2)',
              }}
            >
              <span>Drag the handle to reveal B</span>
              <span style={{flex: 1}} />
              <span style={{fontFamily: 'var(--qe-font-mono)'}}>{split}%</span>
            </div>
          )}
        </div>
        <PickSide label='B' idx={bIdx} strategies={strategies} labels={labels} setIdx={setB} tint='var(--qe-cedar)' />
      </div>

      {/* diff summary */}
      <div
        style={{
          marginTop: 4,
          display: 'grid',
          gridTemplateColumns: 'repeat(4, 1fr)',
          gap: 10,
        }}
      >
        <DiffCard label='KPI cards' a='4 (row)' b='8 (grid)' delta='+4' />
        <DiffCard label='Hero number' a='22px' b='120px' delta='5.5×' accent />
        <DiffCard label='Chart count' a='2' b='4' delta='+2' />
        <DiffCard label='Whitespace' a='32%' b='48%' delta='+16pp' accent />
      </div>
    </div>
  );
}

function PickSide({label, idx, strategies, labels, setIdx, tint}) {
  return (
    <div
      style={{
        background: 'var(--qe-bg-elev)',
        border: '1px solid var(--qe-border)',
        borderRadius: 10,
        padding: 12,
        display: 'flex',
        flexDirection: 'column',
        gap: 8,
      }}
    >
      <div style={{display: 'flex', alignItems: 'center', gap: 6}}>
        <span
          style={{
            width: 22,
            height: 22,
            borderRadius: 4,
            background: tint,
            color: 'var(--qe-cream-warm)',
            display: 'grid',
            placeItems: 'center',
            fontSize: 11,
            fontWeight: 700,
            fontFamily: 'var(--qe-font-mono)',
          }}
        >
          {label}
        </span>
        <span style={{fontSize: 12, color: 'var(--qe-fg-2)'}}>pick option</span>
      </div>
      {strategies.map((s, i) => (
        <button
          key={s}
          onClick={() => setIdx(i)}
          style={{
            padding: 6,
            background: idx === i ? 'var(--qe-teal-soft)' : 'var(--qe-bg)',
            border: `1px solid ${idx === i ? tint : 'var(--qe-border)'}`,
            borderRadius: 6,
            cursor: 'pointer',
            textAlign: 'left',
            display: 'flex',
            alignItems: 'center',
            gap: 8,
          }}
        >
          <span
            style={{
              width: 18,
              height: 18,
              borderRadius: 3,
              background: tint,
              color: 'var(--qe-cream-warm)',
              display: 'grid',
              placeItems: 'center',
              fontSize: 10,
              fontFamily: 'var(--qe-font-mono)',
              opacity: idx === i ? 1 : 0.2,
            }}
          >
            {i + 1}
          </span>
          <span style={{fontSize: 12, color: 'var(--qe-fg-1)'}}>{labels[i]}</span>
        </button>
      ))}
    </div>
  );
}

function DiffCard({label, a, b, delta, accent}) {
  return (
    <div
      style={{
        background: 'var(--qe-bg-elev)',
        border: '1px solid var(--qe-border)',
        borderRadius: 8,
        padding: '10px 12px',
      }}
    >
      <div style={{fontSize: 10, color: 'var(--qe-fg-2)', letterSpacing: '0.1em', textTransform: 'uppercase'}}>
        {label}
      </div>
      <div style={{display: 'flex', alignItems: 'baseline', gap: 6, marginTop: 4}}>
        <span style={{color: 'var(--qe-teal)', fontFamily: 'var(--qe-font-mono)', fontSize: 13}}>{a}</span>
        <span style={{color: 'var(--qe-fg-3)'}}>→</span>
        <span style={{color: 'var(--qe-cedar)', fontFamily: 'var(--qe-font-mono)', fontSize: 13}}>{b}</span>
        <span style={{flex: 1}} />
        <span className={'chip ' + (accent ? 'cedar' : 'sage')} style={{fontSize: 10}}>
          {delta}
        </span>
      </div>
    </div>
  );
}

function ExpandedModal({idx, strategyKey, label, onClose, onSelect}) {
  const Mock = MOCKS[strategyKey].render;
  return (
    <div
      style={{
        position: 'fixed',
        inset: 0,
        background: 'rgba(22,38,48,0.55)',
        zIndex: 100,
        display: 'grid',
        placeItems: 'center',
        padding: 28,
      }}
      onClick={onClose}
    >
      <div
        onClick={(e) => e.stopPropagation()}
        style={{
          width: 'min(1320px, 96vw)',
          maxHeight: '92vh',
          background: 'var(--qe-bg-elev)',
          borderRadius: 12,
          overflow: 'hidden',
          boxShadow: 'var(--qe-shadow-lg)',
          display: 'flex',
          flexDirection: 'column',
        }}
      >
        <div
          style={{
            padding: '12px 16px',
            display: 'flex',
            alignItems: 'center',
            gap: 12,
            borderBottom: '1px solid var(--qe-border)',
          }}
        >
          <span className='chip'>Option {idx + 1}</span>
          <div style={{fontFamily: 'var(--qe-font-serif)', fontWeight: 600, fontSize: 18}}>{label}</div>
          <span className='chip ghost'>{strategyKey}</span>
          <div style={{flex: 1}} />
          <button className='btn btn-outline'>
            <Icon name='download' size={14} /> Export
          </button>
          <button className='btn btn-primary' onClick={onSelect}>
            Refine this <Icon name='chevR' size={14} />
          </button>
          <button className='icon-btn' onClick={onClose}>
            <Icon name='close' size={14} />
          </button>
        </div>
        <div style={{padding: 20, overflow: 'auto', background: 'var(--qe-bg-sunken)'}}>
          <MockFrame>
            <Mock />
          </MockFrame>
        </div>
      </div>
    </div>
  );
}

Object.assign(window, {ResultsView, CompareOverlay, OptionCard});
